
import json
from config import BATCH_SIZE

from db import get_connection
from transform import transform_book
from logger_config import get_logger
from rejection_handler import save_rejection

logger = get_logger("target_loader")


def load_target_batch(batch, run_id=None, manage_run_status=True):
    """Transform and load one batch into target_books."""
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if run_id is None:
            source_files = sorted({source_file for source_file, _ in batch})
            source_file_label = ", ".join(source_files) or "unknown"

            cursor.execute(
                """
                INSERT INTO ingestion_runs (source_file, status)
                VALUES (%s, 'RUNNING')
                """,
                (source_file_label[:100],),
            )
            run_id = cursor.lastrowid
            connection.commit()

        values = []
        rejected = 0

        for source_file, raw_record in batch:
            try:
                if isinstance(raw_record, str):
                    raw_record = json.loads(raw_record)

                book = transform_book(raw_record)

                values.append((
                    book["book_id"],
                    book["title"],
                    book["author"],
                    book["rating"],
                    book["pages"],
                    book["language"],
                    book["publisher"],
                    book["publish_date_raw"],
                    book["first_publish_date_raw"],
                    book["bbe_votes"],
                    book["price"],
                    source_file,
                    json.dumps(book["quality_flags"]),
                ))

            except (ValueError, TypeError, json.JSONDecodeError) as error:
                rejected += 1
                save_rejection(
                    cursor,
                    run_id,
                    source_file,
                    raw_record if isinstance(raw_record, dict) else {},
                    str(error),
                )
                logger.error(
                    "Rejected source record in run %s: %s",
                    run_id,
                    error,
                )

        

        inserted_count = 0

        if values:
            # Count target rows before inserting this batch.
            cursor.execute("SELECT COUNT(*) FROM target_books")
            before_count = cursor.fetchone()[0]

            cursor.executemany(
                """
                INSERT INTO target_books (
                    book_id, title, author, rating, pages,
                    language, publisher, publish_date_raw,
                    first_publish_date_raw, bbe_votes, price,
                    source_file, quality_flags
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE book_id = book_id
                """,
                values,
            )

            # Commit target rows and any rejection records together.
            connection.commit()

            cursor.execute("SELECT COUNT(*) FROM target_books")
            after_count = cursor.fetchone()[0]
            inserted_count = after_count - before_count

        else:
            # Save rejection records even if every record was rejected.
            connection.commit()



        if manage_run_status:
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
            "Target run %s succeeded: read=%s, inserted=%s, prepared=%s, rejected=%s",
            run_id,
            len(batch),
            inserted_count,
            len(values),
            rejected,
        )

        return run_id, inserted_count, len(values), rejected

    except Exception as error:
        if connection is not None:
            connection.rollback()

            if run_id is not None and manage_run_status:
                try:
                    cursor.execute(
                        """
                        UPDATE ingestion_runs
                        SET status = 'FAILED',
                            finished_at = CURRENT_TIMESTAMP,
                            error_message = %s
                        WHERE run_id = %s
                        """,
                        (str(error)[:60000], run_id),
                    )
                    connection.commit()
                except Exception:
                    connection.rollback()

        logger.exception("Target batch load failed")
        raise

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT source_file, raw_record
            FROM source_books
            ORDER BY source_id
            LIMIT %s
            """,
            (BATCH_SIZE,),
        )
        batch = cursor.fetchall()
    finally:
        if cursor is not None:
            cursor.close()
        if connection.is_connected():
            connection.close()

    run_id, inserted_count, prepared, rejected = load_target_batch(batch)

    print(f"Ingestion run ID: {run_id}")
    print(f"Staged records selected: {len(batch)}")
    print(f"Records inserted: {inserted_count}")
    print(f"Records prepared: {prepared}")
    print(f"Records rejected: {rejected}")
