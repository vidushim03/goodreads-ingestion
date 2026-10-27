
import sys
import unittest
from decimal import Decimal
from pathlib import Path

# Make the src folder importable when tests run from the project root.
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "src"))

from transform import (
    clean_text,
    parse_decimal,
    parse_integer,
    parse_pages,
    transform_book,
)


class TestTransform(unittest.TestCase):

    def test_clean_text(self):
        self.assertEqual(clean_text("  The Hobbit  "), "The Hobbit")
        self.assertIsNone(clean_text("   "))
        self.assertIsNone(clean_text(None))

    def test_parse_decimal(self):
        self.assertEqual(parse_decimal("4.45"), Decimal("4.45"))
        self.assertIsNone(parse_decimal("invalid"))
        self.assertIsNone(parse_decimal(""))

    def test_parse_integer(self):
        self.assertEqual(parse_integer("120"), 120)
        self.assertIsNone(parse_integer("12.5"))
        self.assertIsNone(parse_integer(None))

    def test_parse_pages(self):
        self.assertEqual(parse_pages("350 pages"), 350)
        self.assertEqual(parse_pages("120page"), 120)
        self.assertEqual(parse_pages(" 85 "), 85)
        self.assertIsNone(parse_pages("unknown"))
        self.assertIsNone(parse_pages("1,200 pages"))

    def test_transform_valid_book(self):
        raw = {
            "id": "101",
            "title": " The Hobbit ",
            "author": "J.R.R. Tolkien",
            "rating": "4.28",
            "pages": "310 pages",
            "language": "English",
            "publisher": "Allen & Unwin",
            "publishDate": "September 21st 1937",
            "firstPublishDate": "1937",
            "bbeVotes": "25",
            "price": "12.50",
        }

        book = transform_book(raw)

        self.assertEqual(book["book_id"], 101)
        self.assertEqual(book["title"], "The Hobbit")
        self.assertEqual(book["rating"], Decimal("4.28"))
        self.assertEqual(book["pages"], 310)
        self.assertEqual(book["price"], Decimal("12.50"))
        self.assertEqual(book["quality_flags"], [])

    def test_negative_votes_are_flagged(self):
        raw = {"id": "102", "bbeVotes": "-5"}

        book = transform_book(raw)

        self.assertEqual(
            book["quality_flags"],
            ["negative_bbe_votes"],
        )

    def test_invalid_book_id_is_rejected(self):
        with self.assertRaises(ValueError):
            transform_book({"id": "not-a-number"})


if __name__ == "__main__":
    unittest.main()
