
import os

# Number of records processed per batch.
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "500"))

if BATCH_SIZE <= 0:
    raise ValueError("BATCH_SIZE must be greater than zero")
