
import json

from db import get_connection
from extract import read_batches
from logger_config import get_logger

PROJECT_DIR = __import__("pathlib").Path(__file__).resolve().parent.parent
TRAIN_FILE = PROJECT_DIR / "data" / "books_train.csv"

logger = get_logger("staging_loader")


def create_run(connection, source_file):
    """Create a record for this ingestion run."""
    cursor = connection.cursor()
    try:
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
        cursor.close()


def stage_batch(batch, source_file):
    """Insert source records into staging without creating a run record."""
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        values = [
            (
                int(row["id"]),
                source_file,
                json.dumps(row, ensure_ascii=False),
            )
            for row in batch
        ]

        cursor.executemany(
            """
            INSERT INTO source_books (book_id, source_file, raw_record)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE source_id = source_id
            """,
            values,
        )

        connection.commit()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM source_books
            WHERE source_file = %s
            """,
            (source_file,),
        )
        staged_count = cursor.fetchone()[0]

        logger.info(
            "Staging completed for %s: batch size=%s, total staged for file=%s",
            source_file,
            len(batch),
            staged_count,
        )

        return staged_count

    except Exception:
        if connection is not None:
            connection.rollback()
        logger.exception("Staging batch failed for %s", source_file)
        raise

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


def load_batch(batch, source_file):
    """Insert a batch into staging and record its outcome."""
    connection = None
    cursor = None
    run_id = None

    try:
        connection = get_connection()
        run_id = create_run(connection, source_file)

        cursor = connection.cursor()
        values = [
            (
                int(row["id"]),
                source_file,
                json.dumps(row, ensure_ascii=False),
            )
            for row in batch
        ]

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM source_books
            WHERE source_file = %s
            """,
            (source_file,),
        )
        before_count = cursor.fetchone()[0]

        cursor.executemany(
            """
            INSERT INTO source_books (book_id, source_file, raw_record)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE source_id = source_id
            """,
            values,
        )

        connection.commit()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM source_books
            WHERE source_file = %s
            """,
            (source_file,),
        )
        after_count = cursor.fetchone()[0]

        inserted_count = after_count - before_count

        cursor.execute(
            """
            UPDATE ingestion_runs
            SET status = 'SUCCESS',
                finished_at = CURRENT_TIMESTAMP,
                records_read = %s,
                records_inserted = %s
            WHERE run_id = %s
            """,
            (len(batch), inserted_count, run_id),
        )
        connection.commit()

        logger.info(
            "Run %s succeeded: read %s records; database affected-row count %s",
            run_id,
            len(batch),
            inserted_count,
        )
        return run_id, inserted_count

    except Exception as error:
        if connection is not None:
            connection.rollback()

            if run_id is not None:
                try:
                    cursor_for_error = connection.cursor()
                    cursor_for_error.execute(
                        """
                        UPDATE ingestion_runs
                        SET status = 'FAILED',
                            finished_at = CURRENT_TIMESTAMP,
                            records_read = %s,
                            error_message = %s
                        WHERE run_id = %s
                        """,
                        (len(batch), str(error)[:60000], run_id),
                    )
                    connection.commit()
                    cursor_for_error.close()
                except Exception:
                    connection.rollback()

        logger.exception("Staging load failed: %s", error)
        raise

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    test_batch_size = 5
    batches = read_batches(TRAIN_FILE, test_batch_size)
    first_batch = next(batches)

    run_id, affected = load_batch(first_batch, TRAIN_FILE.name)

    print(f"Ingestion run ID: {run_id}")
    print(f"Records attempted: {len(first_batch)}")
    print(f"Database affected-row count: {affected}")
