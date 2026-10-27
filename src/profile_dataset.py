
import csv
from collections import Counter
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"

FILES = [
    DATA_DIR / "books_train.csv",
    DATA_DIR / "books_test.csv",
]

for file_path in FILES:
    print(f"\n{'=' * 60}")
    print(f"Profiling: {file_path.name}")

    missing_counts = Counter()
    id_counts = Counter()
    page_values = Counter()
    date_examples = Counter()
    row_count = 0

    with file_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            row_count += 1

            # Count missing values in each column
            for column, value in row.items():
                if value is None or value.strip() == "":
                    missing_counts[column] += 1

            # Check whether IDs repeat
            id_counts[row["id"]] += 1

            # Inspect page-count values
            if row["pages"].strip():
                page_values[row["pages"].strip()] += 1

            # Collect examples of publication dates
            for column in ("publishDate", "firstPublishDate"):
                value = row[column].strip()
                if value:
                    date_examples[(column, value)] += 1

    print(f"Records: {row_count:,}")

    print("\nColumns with most missing values:")
    for column, count in missing_counts.most_common(10):
        print(f"  {column}: {count:,}")

    duplicate_ids = sum(
        count - 1 for count in id_counts.values() if count > 1
    )
    print(f"\nDuplicate ID occurrences: {duplicate_ids:,}")

    print("\nMost common non-empty page values:")
    for value, count in page_values.most_common(10):
        print(f"  {value!r}: {count:,}")

    print("\nPublication-date examples:")
    for (column, value), _ in list(date_examples.items())[:10]:
        print(f"  {column}: {value!r}")
