
import json


def save_rejection(
    cursor,
    run_id,
    source_file,
    raw_record,
    reason,
):
    """Save a rejected source record for later investigation."""
    raw_record_json = json.dumps(raw_record, ensure_ascii=False)

    book_id = raw_record.get("id") if isinstance(raw_record, dict) else None

    try:
        book_id = int(book_id) if book_id not in (None, "") else None
    except (ValueError, TypeError):
        book_id = None

    cursor.execute(
        """
        INSERT INTO rejected_records (
            run_id,
            source_file,
            book_id,
            raw_record,
            rejection_reason
        )
        VALUES (%s, %s, %s, %s, %s)
        """,
        (
            run_id,
            source_file,
            book_id,
            raw_record_json,
            str(reason)[:60000],
        ),
    )
