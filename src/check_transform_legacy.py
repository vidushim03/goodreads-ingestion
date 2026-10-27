
import json

from db import get_connection
from transform import transform_book

connection = get_connection()

try:
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT raw_record
        FROM source_books
        ORDER BY source_id
        LIMIT 1
        """
    )

    result = cursor.fetchone()

    if result is None:
        raise RuntimeError("No staged records found")

    raw_record = result[0]

    if isinstance(raw_record, str):
        raw_record = json.loads(raw_record)

    transformed = transform_book(raw_record)

    for field, value in transformed.items():
        print(f"{field}: {value}")

finally:
    if connection.is_connected():
        cursor.close()
        connection.close()
