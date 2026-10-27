
from pathlib import Path

from extract import read_batches

PROJECT_DIR = Path(__file__).resolve().parent.parent
TRAIN_FILE = PROJECT_DIR / "data" / "books_train.csv"

# Temporary test value, not the project's final configuration.
test_batch_size = 5

batches = read_batches(TRAIN_FILE, test_batch_size)

first_batch = next(batches)

print(f"Records in first batch: {len(first_batch)}")
print(f"First book ID: {first_batch[0]['id']}")
print(f"First book title: {first_batch[0]['title']}")
print(f"Columns in first record: {len(first_batch[0])}")
