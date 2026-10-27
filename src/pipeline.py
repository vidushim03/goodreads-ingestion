from pathlib import Path

from checkpoint import (
    calculate_fingerprint,
    get_checkpoint,
    save_checkpoint,
)
from config import BATCH_SIZE
from extract_checkpointed import read_next_batch
from load_staging import stage_batch
from load_target import load_target_batch
from db import get_connection
from logger_config import get_logger

PROJECT_DIR = Path(__file__).resolve().parent.parent
SOURCE_FILE = PROJECT_DIR / "data" / "books_train.csv"

logger = get_logger("pipeline")


def create_run(source_file):
    """Create the overall pipeline run."""
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO ingestion_runs (source_file, status)
            VALUES (%s, 'RUNNING')
            """,
            (source_file,),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def finish_run(run_id, status, records_read=0,
               records_inserted=0, error_message=None):
    """Record the final outcome of a pipeline run."""
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            UPDATE ingestion_runs
            SET status = %s,
                finished_at = CURRENT_TIMESTAMP,
                records_read = %s,
                records_inserted = %s,
                error_message = %s
            WHERE run_id = %s
            """,
            (
                status,
                records_read,
                records_inserted,
                error_message,
                run_id,
            ),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def run_pipeline():
    source_name = SOURCE_FILE.name
    fingerprint = calculate_fingerprint(SOURCE_FILE)
    checkpoint = get_checkpoint(source_name, fingerprint)

    batch = next(read_next_batch(SOURCE_FILE, BATCH_SIZE), [])

    if not batch:
        logger.info("No records remain in %s", source_name)
        return

    run_id = create_run(source_name)
    inserted_count = 0
    checkpoint_advanced = False

    try:
        logger.info(
            "Run %s started: source=%s, checkpoint=%s, batch_size=%s",
            run_id,
            source_name,
            checkpoint,
            len(batch),
        )

        stage_batch(batch, source_name)

        _, inserted_count, prepared, rejected = load_target_batch(
            [(source_name, row) for row in batch],
            run_id=run_id,
            manage_run_status=False,
        )

        # Re-read the checkpoint before advancing it.
        current_checkpoint = get_checkpoint(source_name, fingerprint)

        if current_checkpoint != checkpoint:
            raise RuntimeError(
                f"Checkpoint changed during run {run_id}: "
                f"expected {checkpoint}, found {current_checkpoint}. "
                "Do not advance automatically."
            )

        new_checkpoint = checkpoint + len(batch)
        save_checkpoint(source_name, fingerprint, new_checkpoint)
        checkpoint_advanced = True

        finish_run(
            run_id,
            "SUCCESS",
            records_read=len(batch),
            records_inserted=inserted_count,
        )

        logger.info(
            "Run %s completed: read=%s, inserted=%s, "
            "prepared=%s, rejected=%s, checkpoint=%s",
            run_id,
            len(batch),
            inserted_count,
            prepared,
            rejected,
            new_checkpoint,
        )

    except Exception as error:
        logger.exception("Pipeline run %s encountered an error", run_id)

        if checkpoint_advanced:
            error_message = (
                "Checkpoint advanced before the later step failed. "
                "The batch may already be committed; inspect the database. "
                f"Original error: {error}"
            )
        else:
            error_message = str(error)

        try:
            finish_run(
                run_id,
                "FAILED",
                records_read=len(batch),
                records_inserted=inserted_count,
                error_message=error_message[:60000],
            )
        except Exception:
            logger.exception(
                "Could not update failure status for run %s",
                run_id,
            )

        raise


if __name__ == "__main__":
    run_pipeline()
