
import csv
from pathlib import Path

from checkpoint import calculate_fingerprint, save_checkpoint
from extract_checkpointed import read_next_batch

PROJECT_DIR = Path(__file__).resolve().parent.parent
SOURCE_FILE = PROJECT_DIR / "data" / "books_train.csv"
FINGERPRINT = calculate_fingerprint(SOURCE_FILE)


def get_expected_ids(start_row, count):
    """Read expected IDs using 1-based data-row positions."""
    with SOURCE_FILE.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        for _ in range(start_row - 1):
            next(reader, None)

        return [
            row["id"]
            for row in (
                next(reader, None) for _ in range(count)
            )
            if row is not None
        ]


# Test checkpoint 7: the next batch should be data rows 8–12.
save_checkpoint(SOURCE_FILE.name, FINGERPRINT, 7)

batch = next(read_next_batch(SOURCE_FILE, 5), [])
actual_ids = [row["id"] for row in batch]
expected_ids = get_expected_ids(8, 5)

print(f"Batch size: {len(batch)}")
print(f"Actual IDs:   {actual_ids}")
print(f"Expected IDs: {expected_ids}")
print(f"Test passed: {actual_ids == expected_ids}")
