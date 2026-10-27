
from db import get_connection
from rejection_handler import save_rejection

connection = get_connection()
cursor = None

try:
    cursor = connection.cursor()

    # Create a temporary test run to associate with the rejection.
    cursor.execute(
        """
        INSERT INTO ingestion_runs (source_file, status)
        VALUES (%s, 'RUNNING')
        """,
        ("test_rejection.csv",),
    )
    run_id = cursor.lastrowid

    save_rejection(
        cursor=cursor,
        run_id=run_id,
        source_file="test_rejection.csv",
        raw_record={"id": "invalid-id", "title": "Test Book"},
        reason="Test rejection: invalid book ID",
    )

    cursor.execute(
        """
        UPDATE ingestion_runs
        SET status = 'SUCCESS',
            finished_at = CURRENT_TIMESTAMP,
            records_read = 1,
            records_inserted = 0
        WHERE run_id = %s
        """,
        (run_id,),
    )

    connection.commit()
    print(f"Test rejection saved for run ID: {run_id}")

    cursor.execute(
        """
        SELECT book_id, rejection_reason, raw_record
        FROM rejected_records
        WHERE run_id = %s
        """,
        (run_id,),
    )

    print("Saved rejection:", cursor.fetchone())

except Exception:
    connection.rollback()
    raise

finally:
    if cursor is not None:
        cursor.close()
    if connection.is_connected():
        connection.close()
