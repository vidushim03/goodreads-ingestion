import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "src"))

import load_target


VALID_BOOK = {
    "id": "101",
    "title": "The Hobbit",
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


class TestTargetLoaderTransactions(unittest.TestCase):
    @patch("load_target.get_connection")
    def test_successful_target_insert_commits_and_returns_rowcount(self, mock_get_connection):
        connection = mock_get_connection.return_value
        cursor = connection.cursor.return_value
        cursor.rowcount = 1

        result = load_target.load_target_batch(
            [("books_train.csv", VALID_BOOK)],
            run_id=7,
            manage_run_status=False,
        )

        self.assertEqual(result, (7, 1, 1, 0))
        cursor.executemany.assert_called_once()
        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()
        connection.close.assert_called_once()

    @patch("load_target.get_connection")
    def test_database_insert_failure_rolls_back_batch(self, mock_get_connection):
        connection = mock_get_connection.return_value
        cursor = connection.cursor.return_value
        cursor.executemany.side_effect = RuntimeError("insert failed")

        with self.assertRaisesRegex(RuntimeError, "insert failed"):
            load_target.load_target_batch(
                [("books_train.csv", VALID_BOOK)],
                run_id=7,
                manage_run_status=False,
            )

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()

    @patch("load_target.get_connection")
    def test_duplicate_only_batch_can_return_zero_inserted(self, mock_get_connection):
        connection = mock_get_connection.return_value
        cursor = connection.cursor.return_value
        cursor.rowcount = 0

        result = load_target.load_target_batch(
            [("books_train.csv", VALID_BOOK)],
            run_id=7,
            manage_run_status=False,
        )

        self.assertEqual(result, (7, 0, 1, 0))
        connection.commit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
