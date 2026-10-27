
from pathlib import Path

from checkpoint import (
    calculate_fingerprint,
    get_checkpoint,
    save_checkpoint,
)

PROJECT_DIR = Path(__file__).resolve().parent.parent
SOURCE_FILE = PROJECT_DIR / "data" / "books_train.csv"

fingerprint = calculate_fingerprint(SOURCE_FILE)
source_name = SOURCE_FILE.name

print(f"Source fingerprint: {fingerprint}")
print(f"Initial checkpoint: {get_checkpoint(source_name, fingerprint)}")

# Use a temporary test position; the pipeline is not connected yet.
save_checkpoint(source_name, fingerprint, 5)

print(f"Saved checkpoint: {get_checkpoint(source_name, fingerprint)}")
