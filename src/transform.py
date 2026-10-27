import re
from decimal import Decimal, InvalidOperation


def clean_text(value):
    """Trim text and convert blank values to None."""
    if value is None:
        return None

    cleaned = str(value).strip()
    return cleaned if cleaned else None


def parse_decimal(value):
    """Convert a value to Decimal, or None if missing or invalid."""
    value = clean_text(value)

    if value is None:
        return None

    try:
        return Decimal(value)
    except InvalidOperation:
        return None


def parse_integer(value):
    """Convert an integer-like value to int, or None if invalid."""
    value = clean_text(value)

    if value is None:
        return None

    try:
        return int(value)
    except ValueError:
        return None



def parse_pages(value):
    """Parse a page count without combining unrelated digits."""
    value = clean_text(value)

    if value is None:
        return None

    match = re.fullmatch(
        r"(\d+)\s*(?:pages?|pgs?)?",
        value,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    return int(match.group(1))



def transform_book(raw_record):
    """Transform one source record into the target-table structure."""
    book_id = parse_integer(raw_record.get("id"))

    if book_id is None:
        raise ValueError("Book record has a missing or invalid ID")

    bbe_votes = parse_integer(raw_record.get("bbeVotes"))

    return {
        "book_id": book_id,
        "title": clean_text(raw_record.get("title")),
        "author": clean_text(raw_record.get("author")),
        "rating": parse_decimal(raw_record.get("rating")),
        "pages": parse_pages(raw_record.get("pages")),
        "language": clean_text(raw_record.get("language")),
        "publisher": clean_text(raw_record.get("publisher")),
        "publish_date_raw": clean_text(raw_record.get("publishDate")),
        "first_publish_date_raw": clean_text(
            raw_record.get("firstPublishDate")
        ),
        "bbe_votes": bbe_votes,
        "price": parse_decimal(raw_record.get("price")),
        "quality_flags": (
            ["negative_bbe_votes"]
            if bbe_votes is not None and bbe_votes < 0
            else []
        ),
    }
