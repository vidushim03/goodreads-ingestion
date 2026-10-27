# Goodreads Book Data Ingestion Pipeline

A portfolio/demo data engineering project that ingests a book dataset from CSV into MySQL using Python. It demonstrates batch processing, staging and target tables, data cleaning, checkpointing, run history, and rejected-record handling.

> **Project scope:** This is a learning and demonstration project, not a production ingestion service. The goal is to show core data-engineering concepts clearly without adding unnecessary infrastructure.

## Architecture

```text
Books CSV Dataset
       |
       v
Python batch extraction
       |
       v
MySQL staging table (source_books)
       |
       v
Transform and validate
       |
       +---- rejected_records
       |
       v
MySQL target table (target_books)
       |
       +---- ingestion_runs
       +---- ingestion_checkpoints
       +---- application logs
```

## Tech Stack

- Python
- MySQL 8
- `mysql-connector-python`
- CSV processing
- Python logging
- `unittest` and `unittest.mock`
- Git and GitHub
- Windows Task Scheduler (optional demonstration of scheduled execution)

## Implemented Features

- Configurable batch size using `BATCH_SIZE` (default: 500).
- CSV extraction that resumes from a saved row checkpoint.
- SHA-256 source fingerprint to detect changes to the input file.
- Raw staging records stored separately from transformed target records.
- Parsing and cleaning for book IDs, text, ratings, page counts, votes, and prices.
- Data-quality flags for detected anomalies such as negative BBE votes.
- Rejected-record storage for invalid records.
- Duplicate-key handling for staging and target inserts.
- Ingestion run status and error logging.
- Unit tests for transformations, checkpoint validation, and mocked failure scenarios.

## Database Tables

| Table | Purpose |
|---|---|
| `source_books` | Raw source records |
| `target_books` | Transformed book records |
| `ingestion_runs` | Execution status and metrics |
| `rejected_records` | Invalid records and rejection reasons |
| `ingestion_checkpoints` | Source-file processing progress |

## Setup

1. Create the MySQL database and tables using the SQL setup files in the repository.
2. Create a local `.env` file based on `.env.example`.
3. Install the project's dependencies in your virtual environment.
4. Put the input CSV at `data/books_train.csv`.
5. Run tests before demonstrating the pipeline.

Never commit the real `.env` file or database credentials.

## Run the Tests

From the project root:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

The latest local test run reported **18 passing tests**. The suite uses mocks for database and pipeline failure tests, so it does not prove full integration behavior against MySQL.

## Run the Pipeline

After checking your local database configuration and confirming that the input file and checkpoint are in the expected state:

```bash
python src/pipeline.py
```

The pipeline processes **one batch per execution**. With the default batch size, each successful run advances by up to 500 CSV data rows. Do not run this command just to test the unit suite: it writes to MySQL.

## Demonstration Status

The project has previously been reported to process the first 1,000 rows in two batches of 500. That is a historical milestone, not a claim that the full dataset is currently loaded. Check the current database and checkpoint before presenting live counts.

Suggested demo walkthrough:

1. Show the CSV and explain the batch size.
2. Show the staging and target tables in MySQL.
3. Explain how transformation and quality flags work.
4. Show the run-history, rejected-record, and checkpoint tables.
5. Run the unit tests and point out that failure tests use mocks.
6. Explain the remaining limitations honestly.

## Known Limitations

This is intentionally a compact demo project. It does not yet provide atomic transactions across staging, target loading, and checkpoint updates; comprehensive crash recovery; production monitoring; or automated notifications. Full-dataset reconciliation and Task Scheduler history should be verified before claiming those outcomes.

These limitations are acceptable for the current learning/demo scope and can be addressed later if the project needs to evolve beyond a portfolio demonstration.
