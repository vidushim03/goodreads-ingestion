
import csv
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"

FILES = [
    DATA_DIR / "books_train.csv",
    DATA_DIR / "books_test.csv",
]

for file_path in FILES:
    print(f"\n{'=' * 60}")
    print(f"File: {file_path.name}")

    with file_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        print("\nRecords with negative bbeVotes:")
        count = 0

        for row in reader:
            value = (row.get("bbeVotes") or "").strip()

            if value:
                try:
                    if float(value) < 0:
                        print(
                            f"ID: {row['id']} | "
                            f"Title: {row['title'][:60]} | "
                            f"bbeVotes: {value} | "
                            f"bbeScore: {row['bbeScore']}"
                        )
                        count += 1
                except ValueError:
                    pass

                if count >= 5:
                    break

    with file_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        print("\nRecords with unusual page values:")
        count = 0

        for row in reader:
            value = (row.get("pages") or "").strip()

            if value and not value.isdigit():
                print(
                    f"ID: {row['id']} | "
                    f"Title: {row['title'][:60]} | "
                    f"Pages: {value!r}"
                )
                count += 1

                if count >= 5:
                    break
