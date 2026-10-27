
import json

from db import get_connection
from logger_config import get_logger


logger = get_logger("staging_loader")


def stage_batch(batch, source_file):
    """Insert raw source records into staging without creating a run record."""
    if not batch:
        logger.info("Empty batch received for %s; nothing to stage.", source_file)
        return 0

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
            "Staging completed for %s: batch size=%s, "
            "total staged for file=%s",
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
