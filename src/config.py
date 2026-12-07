"""
Configuration management for SupportSense.

Loads project paths and MySQL connection settings from environment variables
(via `.env` if present) so credentials are never hardcoded in source files.
"""

from dataclasses import dataclass
import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

# Resolve project root directory (parent of `src/`)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load variables from .env in project root without overriding existing shell env vars
load_dotenv(PROJECT_ROOT / ".env", override=False)

# Standard project directories
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SQL_DIR = PROJECT_ROOT / "sql"
REPORTS_DIR = PROJECT_ROOT / "reports"
EXCEL_REPORTS_DIR = REPORTS_DIR / "excel"
CHARTS_DIR = REPORTS_DIR / "charts"
SUMMARIES_DIR = REPORTS_DIR / "summaries"
DOCS_DIR = PROJECT_ROOT / "docs"
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"

# Primary dataset files
RAW_CSV_PATH = RAW_DATA_DIR / "SupportSense_Customer_Support_Tickets.csv"
FALLBACK_RAW_CSV_PATH = PROJECT_ROOT / "SupportSense_Customer_Support_Tickets.csv"
CLEANED_CSV_PATH = PROCESSED_DATA_DIR / "cleaned_support_tickets.csv"
SCHEMA_SQL_PATH = SQL_DIR / "01_schema.sql"
ANALYSIS_SQL_PATH = SQL_DIR / "02_analysis_queries.sql"
DASHBOARD_XLSX_PATH = EXCEL_REPORTS_DIR / "SupportSense_Executive_Dashboard.xlsx"


@dataclass(frozen=True)
class DatabaseConfig:
    """Typed container for MySQL connection settings."""

    host: str
    port: int
    user: str
    password: str
    database: str

    def build_server_url(self) -> str:
        """Build SQLAlchemy URL targeting the MySQL server (no database selected)."""
        encoded_user = quote_plus(self.user)
        encoded_pass = quote_plus(self.password)
        return f"mysql+pymysql://{encoded_user}:{encoded_pass}@{self.host}:{self.port}/?charset=utf8mb4"

    def build_db_url(self) -> str:
        """Build SQLAlchemy URL targeting the configured SupportSense database."""
        encoded_user = quote_plus(self.user)
        encoded_pass = quote_plus(self.password)
        return (
            f"mysql+pymysql://{encoded_user}:{encoded_pass}"
            f"@{self.host}:{self.port}/{self.database}?charset=utf8mb4"
        )


def ensure_directories() -> None:
    """Create all expected output directories if they do not already exist."""
    for folder in (
        RAW_DATA_DIR,
        PROCESSED_DATA_DIR,
        SQL_DIR,
        EXCEL_REPORTS_DIR,
        CHARTS_DIR,
        SUMMARIES_DIR,
        DOCS_DIR,
        SCREENSHOTS_DIR,
    ):
        folder.mkdir(parents=True, exist_ok=True)


def get_raw_csv_path() -> Path:
    """Return the raw CSV path, falling back to project root if needed."""
    if RAW_CSV_PATH.exists():
        return RAW_CSV_PATH
    if FALLBACK_RAW_CSV_PATH.exists():
        return FALLBACK_RAW_CSV_PATH
    raise FileNotFoundError(
        f"Raw dataset not found at {RAW_CSV_PATH} or {FALLBACK_RAW_CSV_PATH}."
    )


def get_db_config(require_password: bool = True) -> DatabaseConfig:
    """
    Read MySQL connection configuration from environment variables.

    Raises ValueError if required variables are missing or invalid.
    """
    host = os.getenv("MYSQL_HOST", "localhost").strip()
    port_raw = os.getenv("MYSQL_PORT", "3306").strip()
    user = os.getenv("MYSQL_USER", "root").strip()
    password = os.getenv("MYSQL_PASSWORD", "")
    database = os.getenv("MYSQL_DATABASE", "supportsense_db").strip()

    if not host or not user or not database:
        raise ValueError(
            "MYSQL_HOST, MYSQL_USER, and MYSQL_DATABASE must be non-empty."
        )

    try:
        port = int(port_raw)
    except ValueError as exc:
        raise ValueError(f"MYSQL_PORT must be a valid integer, got '{port_raw}'.") from exc

    if require_password and (not password or password == "your_mysql_password_here"):
        raise ValueError(
            "MYSQL_PASSWORD is not configured. Copy '.env.example' to '.env' "
            "or set the MYSQL_PASSWORD environment variable."
        )

    return DatabaseConfig(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
    )
