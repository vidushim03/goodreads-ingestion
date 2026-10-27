# Goodreads Data Ingestion Pipeline

A batch-based data engineering project that ingests book data from CSV files into MySQL using Python. The pipeline includes staging, data transformation, data-quality checks, checkpoint-based incremental processing, run tracking, and error logging.

## Architecture

```text
Books CSV Dataset
       |
       v
Python Extraction
       |
       v
MySQL Staging Table
(source_books)
       |
       v
Transformation & Data Quality
       |
       v
MySQL Target Table
(target_books)
       |
       +---- Ingestion Run History
       +---- Rejected Records
       +---- Checkpoint Tracking
       +---- Application Logs
```

## Tech Stack

- Python
- MySQL 8
- pandas / CSV-based ingestion
- mysql-connector-python
- Python logging
- Windows Task Scheduler
- Git and GitHub

## Key Features

- Processes a configurable number of records per execution.
- Uses a checkpoint to resume from the last processed CSV row.
- Stores raw records in a staging table.
- Transforms fields such as ratings, page counts, prices, and text values.
- Uses a primary key to prevent duplicate target book IDs.
- Records pipeline run status and error messages.
- Stores rejected records and data-quality flags.
- Uses a source fingerprint to detect changes to the input file.
- Supports scheduled batch execution.

## Scheduling

The pipeline is configured through Windows Task Scheduler to run twice daily, at 9:00 AM and 6:00 PM.

The current batch size is 500 records per run. The pipeline processes one batch per execution rather than loading the entire dataset at once.

Scheduled execution requires the computer to be available and the configured Windows user to be logged in.

## Database Tables

| Table | Purpose |
|---|---|
| `source_books` | Stores raw source records |
| `target_books` | Stores transformed book records |
| `ingestion_runs` | Tracks execution status and metrics |
| `rejected_records` | Records rejected input data |
| `ingestion_checkpoints` | Tracks processing progress |

## Configuration

The batch size can be configured using the `BATCH_SIZE` environment variable. Database credentials are stored in a local `.env` file and should never be committed to GitHub.

## Current Validation

The pipeline has successfully processed the first 1,000 rows in batches of 500.

Validation performed:
- No duplicate book IDs in the target table.
- No missing titles, authors, ratings, or prices in the currently loaded records.
- Quality flags identify at least one record with negative BBE votes.
- A previous failed batch was recorded, and the checkpoint was advanced after a successful retry.

These results apply to the loaded records, not yet the entire dataset.

## Automated Tests

Run the unit tests from the project root:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

The suite covers transformation helpers, checkpoint validation, and mocked pipeline scenarios including target-load failures, checkpoint-save failures, checkpoint changes during a run, empty batches, and failure to record a successful run. These tests do not connect to MySQL or prove end-to-end transaction recovery.

## Known Limitations and Next Steps

- Staging, target loading, and checkpoint updates use separate database transactions. Crash recovery across these boundaries still needs stronger coordination and integration testing.
- The pipeline has been validated on an initial subset of the dataset; the entire CSV has not yet been reconciled end-to-end.
- Scheduled execution should be verified through Task Scheduler history.
- Add automated monitoring and failure notifications.
- Add data-quality reports and summary metrics.
- Support additional source datasets.
