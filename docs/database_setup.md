# MySQL Database Setup Guide

## Prerequisites

- **MySQL Server 8.0** running locally (Windows service `MySQL80`, or equivalent on macOS/Linux)
- Python dependencies installed (`pip install -r requirements.txt`)

## Step 1: Configure Credentials Safely

Never hardcode your MySQL password inside Python scripts. Copy `.env.example` to `.env` in the project root:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and fill in your local MySQL credentials:

```ini
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_actual_mysql_password
MYSQL_DATABASE=supportsense_db
```

Alternatively, set them in your current PowerShell session:

```powershell
$env:MYSQL_HOST = "localhost"
$env:MYSQL_PORT = "3306"
$env:MYSQL_USER = "root"
$env:MYSQL_PASSWORD = "your_actual_mysql_password"
$env:MYSQL_DATABASE = "supportsense_db"
```

## Step 2: Automated Schema Creation & Import (Recommended)

Run the Python database loader after cleaning the dataset:

```powershell
python -m src.data_cleaning
python -m src.db_setup
```

This creates `supportsense_db`, builds all 7 normalized tables (`teams`, `priorities`, `products`, `cities`, `agents`, `issue_types`, `tickets`) plus `vw_tickets_enriched`, imports all 500 records inside a transaction, and verifies row counts.

## Step 3: Run the 22 Analytical SQL Queries

```powershell
python -m src.sql_analysis
```

Outputs are exported to:
- `reports/summaries/sql_query_results.md`
- `reports/summaries/sql_exports/*.csv`

## Optional: Manual MySQL CLI Execution

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < sql/01_schema.sql
```
