
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "src"))

import checkpoint


class TestCheckpoint(unittest.TestCase):

    @patch("checkpoint.get_connection")
    def test_checkpoint_cannot_move_backwards(self, mock_connection):
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        # Simulate an existing checkpoint at row 1000.
        cursor.fetchone.return_value = (
            "abc123",
            1000,
        )

        with self.assertRaises(ValueError):
            checkpoint.save_checkpoint(
                "books_train.csv",
                "abc123",
                500,
            )

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        connection.close.assert_called_once()

    @patch("checkpoint.get_connection")
    def test_checkpoint_does_not_change_when_unchanged(
        self, mock_connection
    ):
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        cursor.fetchone.return_value = (
            "abc123",
            1000,
        )

        checkpoint.save_checkpoint(
            "books_train.csv",
            "abc123",
            1000,
        )

        connection.commit.assert_called_once()
        connection.close.assert_called_once()

    @patch("checkpoint.get_connection")
    def test_changed_source_fingerprint_is_rejected(
        self, mock_connection
    ):
        connection = mock_connection.return_value
        cursor = connection.cursor.return_value

        cursor.fetchone.return_value = (
            "original_fingerprint",
            1000,
        )

        with self.assertRaises(ValueError):
            checkpoint.save_checkpoint(
                "books_train.csv",
                "different_fingerprint",
                1500,
            )

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
