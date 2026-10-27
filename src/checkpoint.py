
import hashlib
from pathlib import Path

from db import get_connection


def calculate_fingerprint(file_path: Path) -> str:
    """Calculate a SHA-256 fingerprint for a source file."""
    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def get_checkpoint(source_file: str, fingerprint: str) -> int:
    """
    Return the last processed row number.
    Return zero if no checkpoint exists.

    Raise an error if the file has changed since the last run.
    """
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT source_fingerprint, last_row_number
            FROM ingestion_checkpoints
            WHERE source_file = %s
            """,
            (source_file,),
        )
        result = cursor.fetchone()

        if result is None:
            return 0

        saved_fingerprint, last_row_number = result

        if saved_fingerprint != fingerprint:
            raise ValueError(
                f"Source file '{source_file}' has changed. "
                "The checkpoint must be reviewed before resuming."
            )

        return last_row_number

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()



def save_checkpoint(
    source_file: str,
    fingerprint: str,
    last_row_number: int,
) -> None:
    """Save a checkpoint without allowing accidental backward movement."""
    if last_row_number < 0:
        raise ValueError("last_row_number cannot be negative")

    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT source_fingerprint, last_row_number
            FROM ingestion_checkpoints
            WHERE source_file = %s
            FOR UPDATE
            """,
            (source_file,),
        )
        result = cursor.fetchone()

        if result is not None:
            saved_fingerprint, saved_row_number = result

            if saved_fingerprint != fingerprint:
                raise ValueError(
                    f"Source file '{source_file}' has changed. "
                    "Reset the checkpoint explicitly before using the new file."
                )

            if last_row_number < saved_row_number:
                raise ValueError(
                    f"Checkpoint cannot move backwards from "
                    f"{saved_row_number} to {last_row_number}."
                )

            if last_row_number == saved_row_number:
                connection.commit()
                return

            cursor.execute(
                """
                UPDATE ingestion_checkpoints
                SET last_row_number = %s
                WHERE source_file = %s
                """,
                (last_row_number, source_file),
            )

        else:
            cursor.execute(
                """
                INSERT INTO ingestion_checkpoints (
                    source_file,
                    source_fingerprint,
                    last_row_number
                )
                VALUES (%s, %s, %s)
                """,
                (source_file, fingerprint, last_row_number),
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()

