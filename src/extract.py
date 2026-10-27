
import csv
from pathlib import Path
from typing import Iterator

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"


def read_batches(
    file_path: Path,
    batch_size: int,
) -> Iterator[list[dict[str, str]]]:
    """Yield CSV records in batches without loading the whole file."""

    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")

    with file_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file)
        batch = []

        for row in reader:
            batch.append(row)

            if len(batch) == batch_size:
                yield batch
                batch = []

        if batch:
            yield batch
