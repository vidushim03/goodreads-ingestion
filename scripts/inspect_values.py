
import csv
from collections import Counter
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"

FILES = [
    DATA_DIR / "books_train.csv",
    DATA_DIR / "books_test.csv",
]

NUMERIC_FIELDS = [
    "rating",
    "pages",
    "numRatings",
    "likedPercent",
    "bbeScore",
    "bbeVotes",
    "price",
]

ids_by_file = {}

for file_path in FILES:
    print(f"\n{'=' * 60}")
    print(f"Inspecting: {file_path.name}")

    ids = set()
    numeric_issues = Counter()
    numeric_examples = {}
    list_examples = {}

    with file_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            ids.add(row["id"])

            for field in NUMERIC_FIELDS:
                value = (row.get(field) or "").strip()

                if not value:
                    continue

                try:
                    number = float(value)
                except ValueError:
                    numeric_issues[field] += 1
                    numeric_examples.setdefault(field, value)
                    continue

                if field == "rating" and not 0 <= number <= 5:
                    numeric_issues[field] += 1
                    numeric_examples.setdefault(field, value)

                elif field == "likedPercent" and not 0 <= number <= 100:
                    numeric_issues[field] += 1
                    numeric_examples.setdefault(field, value)

                elif field in ("pages", "numRatings", "bbeVotes"):
                    if not number.is_integer() or number < 0:
                        numeric_issues[field] += 1
                        numeric_examples.setdefault(field, value)

                elif field in ("bbeScore", "price") and number < 0:
                    numeric_issues[field] += 1
                    numeric_examples.setdefault(field, value)

            for field in ("genres", "ratingsByStars"):
                value = row[field].strip()

                if value:
                    list_examples.setdefault(field, value)

    ids_by_file[file_path.name] = ids

    print("\nNumeric issues:")
    if numeric_issues:
        for field, count in numeric_issues.items():
            print(
                f"  {field}: {count} values; "
                f"example={numeric_examples[field]!r}"
            )
    else:
        print("  None found by these checks.")

    print("\nExamples of list-formatted fields:")
    for field, value in list_examples.items():
        print(f"  {field}: {value[:200]!r}")

overlap = ids_by_file["books_train.csv"] & ids_by_file["books_test.csv"]

print("\n" + "=" * 60)
print(f"IDs shared across files: {len(overlap):,}")
