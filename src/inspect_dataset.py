
import csv
from pathlib import Path

# Locate the project and dataset files
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"

FILES = [
    DATA_DIR / "books_train.csv",
    DATA_DIR / "books_test.csv",
]

for file_path in FILES:
    print(f"\n{'=' * 60}")
    print(f"File: {file_path.name}")
    print(f"Size: {file_path.stat().st_size:,} bytes")

    with file_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        columns = reader.fieldnames
        row_count = 0
        empty_cells = 0

        for row in reader:
            row_count += 1
            empty_cells += sum(
                1 for value in row.values()
                if value is None or value.strip() == ""
            )

        print(f"Columns ({len(columns)}):")
        for column in columns:
            print(f"  - {column}")

        print(f"Total records: {row_count:,}")
        print(f"Empty cells: {empty_cells:,}")
