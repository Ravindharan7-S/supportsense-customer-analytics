"""
SupportSense – Customer Complaint Intelligence System
End-to-End Pipeline Orchestrator (`src/main.py`)

Runs all modules in sequence:
1. Data Exploration
2. Data Cleaning & Feature Engineering
3. MySQL Database Schema Setup & Import
4. MySQL Analytical Query Execution (22 Queries)
5. Business Analytics & Seaborn/Matplotlib Charts
6. Interactive Excel Dashboard Generation
"""

import argparse
import sys

from src.business_analytics import run_business_analytics
from src.config import ensure_directories
from src.data_cleaning import clean_dataset
from src.data_exploration import explore_raw_dataset
from src.db_setup import setup_and_load_mysql
from src.excel_dashboard import generate_excel_dashboard
from src.sql_analysis import run_sql_analysis


def run_pipeline(skip_db: bool = False) -> None:
    """Execute the full SupportSense analytics pipeline."""
    ensure_directories()
    print("=" * 72)
    print(" SupportSense - Customer Complaint Intelligence System")
    print("=" * 72)

    print("\n[Step 1/6] Running Data Exploration...")
    explore_raw_dataset()

    print("\n[Step 2/6] Running Data Cleaning & Validation...")
    clean_dataset()

    analytics_source = "csv"
    if not skip_db:
        print("\n[Step 3/6] Setting up MySQL Schema & Importing Cleaned Data...")
        setup_and_load_mysql()

        print("\n[Step 4/6] Executing 22 MySQL Analytical Queries...")
        run_sql_analysis()
        analytics_source = "mysql"
    else:
        print("\n[Step 3/6 & 4/6] Skipped MySQL steps (--skip-db enabled).")

    print(f"\n[Step 5/6] Running Business Analytics & Generating Charts (source={analytics_source})...")
    run_business_analytics(source=analytics_source)

    print("\n[Step 6/6] Building Interactive Excel Dashboard...")
    generate_excel_dashboard()

    print("\n" + "=" * 72)
    print(" SupportSense Pipeline Completed Successfully!")
    print("=" * 72)


def main() -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Run the SupportSense Customer Complaint Intelligence pipeline."
    )
    parser.add_argument(
        "--skip-db",
        action="store_true",
        help="Run exploration, cleaning, Python analytics, and Excel dashboard without MySQL.",
    )
    args = parser.parse_args()

    try:
        run_pipeline(skip_db=args.skip_db)
        return 0
    except Exception as exc:
        print(f"\n[ERROR] Pipeline failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
