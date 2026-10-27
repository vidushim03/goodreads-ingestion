
import json

from db import get_connection
from transform import transform_book

connection = get_connection()
cursor = None

try:
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT book_id, raw_record
        FROM source_books
        ORDER BY source_id
        """
    )

    rows = cursor.fetchall()

    transformed_records = []
    failed_records = []

    for staged_book_id, raw_record in rows:
        try:
            if isinstance(raw_record, str):
                raw_record = json.loads(raw_record)

            transformed = transform_book(raw_record)

            # Verify that transformation preserves the source identifier.
            if transformed["book_id"] != staged_book_id:
                raise ValueError("Transformed ID does not match staging ID")

            transformed_records.append(transformed)

        except (ValueError, TypeError, json.JSONDecodeError) as error:
            failed_records.append((staged_book_id, str(error)))

    negative_vote_count = sum(
        "negative_bbe_votes" in record["quality_flags"]
        for record in transformed_records
    )

    missing_title_count = sum(
        record["title"] is None for record in transformed_records
    )

    missing_author_count = sum(
        record["author"] is None for record in transformed_records
    )

    print(f"Staged records read: {len(rows)}")
    print(f"Successfully transformed: {len(transformed_records)}")
    print(f"Failed transformations: {len(failed_records)}")
    print(f"Negative vote flags: {negative_vote_count}")
    print(f"Missing titles: {missing_title_count}")
    print(f"Missing authors: {missing_author_count}")

    if failed_records:
        print("\nFailed records:")
        for book_id, reason in failed_records:
            print(f"Book ID {book_id}: {reason}")

finally:
    if cursor is not None:
        cursor.close()
    if connection.is_connected():
        connection.close()
