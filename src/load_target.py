
import json

from db import get_connection
from logger_config import get_logger
from rejection_handler import save_rejection
from transform import transform_book

logger = get_logger("target_loader")


def load_target_batch(batch, run_id=None, manage_run_status=True):
    """Transform and load a batch into target_books."""
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if run_id is None:
            source_files = sorted({source for source, _ in batch})
            source_label = ", ".join(source_files) or "unknown"

            cursor.execute(
                """
                INSERT INTO ingestion_runs (source_file, status)
                VALUES (%s, 'RUNNING')
                """,
                (source_label[:100],),
            )
            run_id = cursor.lastrowid
            connection.commit()

        values = []
        rejected = 0

        for source_file, raw_record in batch:
            original_record = raw_record

            try:
                if isinstance(raw_record, str):
                    raw_record = json.loads(raw_record)

                if not isinstance(raw_record, dict):
                    raise ValueError("Source record must be a JSON object")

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

                rejection_record = (
                    raw_record if isinstance(raw_record, dict)
                    else original_record if isinstance(original_record, dict)
                    else {"raw_value": str(original_record)}
                )

                save_rejection(
                    cursor,
                    run_id,
                    source_file,
                    rejection_record,
                    str(error),
                )
                logger.warning(
                    "Rejected record in run %s from %s: %s",
                    run_id,
                    source_file,
                    error,
                )

        inserted_count = 0

        if values:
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

            # MySQL reports affected rows for this INSERT statement.
            # With the no-op duplicate clause, new inserts count as 1;
            # unchanged duplicate rows normally count as 0.
            inserted_count = cursor.rowcount

        # Persist target rows and rejection records together.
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
            "Run %s processed: read=%s, inserted=%s, rejected=%s",
            run_id,
            len(batch),
            inserted_count,
            rejected,
        )

        return run_id, inserted_count, len(values), rejected

    except Exception as error:
        if connection is not None:
            connection.rollback()

            if run_id is not None and manage_run_status:
                failure_cursor = None
                try:
                    failure_cursor = connection.cursor()
                    failure_cursor.execute(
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
                    logger.exception(
                        "Could not mark run %s as FAILED", run_id
                    )
                finally:
                    if failure_cursor is not None:
                        failure_cursor.close()

        logger.exception("Target batch load failed")
        raise

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()

