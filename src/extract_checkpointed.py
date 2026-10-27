
import csv
from pathlib import Path

from checkpoint import calculate_fingerprint, get_checkpoint


PROJECT_DIR = Path(__file__).resolve().parent.parent


def read_next_batch(file_path: Path, batch_size: int):
    """Read the next batch after the saved CSV data-row position."""
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")

    fingerprint = calculate_fingerprint(file_path)
    last_row_number = get_checkpoint(file_path.name, fingerprint)

    with file_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        # Skip exactly the data rows already processed.
        for _ in range(last_row_number):
            if next(reader, None) is None:
                return

        batch = []
        for _ in range(batch_size):
            row = next(reader, None)
            if row is None:
                break
            batch.append(row)

    if batch:
        yield batch


if __name__ == "__main__":
    source_path = PROJECT_DIR / "data" / "books_train.csv"
    test_batch_size = 5

    next_batch = next(
        read_next_batch(source_path, test_batch_size),
        [],
    )

    print(f"Next batch size: {len(next_batch)}")

    if next_batch:
        print(f"First book ID: {next_batch[0]['id']}")
        print(f"First book title: {next_batch[0]['title']}")
