# Copilot Instructions for Oaz Codebase

## Overview
This project automates data synchronization between a PostgreSQL database and Klaviyo, and provides utilities for cleaning and formatting CSV data. The main scripts are:
- `sync_klaviyo_production.py`: Syncs customer profiles from PostgreSQL to Klaviyo in production.
- `sync_klaviyo_test.py`: Runs a test sync with limits and debug output.
- `csv.py`: Cleans and formats phone numbers in CSV files.

## Architecture & Data Flow
- **PostgreSQL → Python → Klaviyo**: Customer data is fetched from PostgreSQL, cleaned, and sent to Klaviyo via its API.
- **CSV Utility**: Standalone script for batch formatting phone numbers in CSV files.
- **Environment Variables**: Sensitive credentials and configuration are loaded from `.env` using `python-dotenv`.
- **Data Cleaning**: Phone numbers and names are normalized before syncing. See `build_klaviyo_profiles` in both sync scripts for details.

## Key Workflows
- **Production Sync**: Run `sync_klaviyo_production.py` to sync all customers. Requires valid `.env` and database access.
- **Test Sync**: Run `sync_klaviyo_test.py` for limited, debug-friendly sync. Adjust `IS_TEST_RUN`, `TEST_LIMIT`, and `TEST_LAST_SYNC_DAYS_AGO` as needed.
- **CSV Cleaning**: Run `csv.py` after setting `arquivo_entrada`, `arquivo_saida`, and `nome_coluna_telefone` at the top of the file.

## Patterns & Conventions
- **Error Handling**: Scripts use try/except blocks for robust error reporting. Database errors and missing columns are handled gracefully.
- **Data Formatting**: Phone numbers are cleaned to `+55XXXXXXXXXXX` format. See `formatar_telefone` in `csv.py` and phone cleaning logic in sync scripts.
- **Debug Output**: Test sync script prints raw database rows and errors for easier troubleshooting.
- **Batch API Usage**: Klaviyo bulk import jobs are used for efficient profile syncing.
- **Date Handling**: Only birthdays after 1970 are synced. Last sync date is tracked in `last_sync.txt` for incremental updates.

## Integration Points
- **Klaviyo API**: Uses `klaviyo_api` Python package. API key required in `.env`.
- **PostgreSQL**: Connection details in `.env`. Uses `psycopg2`.
- **CSV Files**: Pandas is used for reading/writing and cleaning CSVs.

## Example: Running a Test Sync
```shell
python sync_klaviyo_test.py
```

## Example: Cleaning a CSV
Edit the config at the top of `csv.py`, then run:
```shell
python csv.py
```

## Directory Reference
- `Analitycs/`: Contains source data files (CSV, XLSX) for sync and cleaning.
- `TEST/`: (Not a directory) May be used for test artifacts.
- `venv/`: Python virtual environment.

## Notes
- Always check `.env` for required secrets and connection info.
- For new data sources or sync logic, follow the patterns in `build_klaviyo_profiles` and error handling in main scripts.
- Debug output is verbose in test mode for easier troubleshooting.

---
*Update this file if you add new sync targets, change data cleaning rules, or introduce new workflows.*
