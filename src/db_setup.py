"""
Module 3 & 7: MySQL Database Setup & Automated Data Import for SupportSense.

Reads the cleaned dataset (`data/processed/cleaned_support_tickets.csv`),
creates the normalized MySQL database schema, populates lookup and fact tables
inside a transaction, and verifies inserted row counts.
"""

from pathlib import Path
from typing import Any, Dict

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from src.config import (
    CLEANED_CSV_PATH,
    SCHEMA_SQL_PATH,
    ensure_directories,
    get_db_config,
)


SEVERITY_MAP = {
    "Critical": 1,
    "High": 2,
    "Medium": 3,
    "Low": 4,
}


def _execute_schema_ddl(db_engine: Any, schema_path: Path) -> None:
    """
    Execute table/view DDL statements from `sql/01_schema.sql` against the
    already-selected target database.
    """
    raw_sql = schema_path.read_text(encoding="utf-8")
    # Strip single-line SQL comments before splitting statements on semicolons
    lines = [
        line for line in raw_sql.splitlines() if not line.strip().startswith("--")
    ]
    cleaned_sql = "\n".join(lines)
    statements = [stmt.strip() for stmt in cleaned_sql.split(";") if stmt.strip()]

    with db_engine.begin() as conn:
        for stmt in statements:
            upper_stmt = stmt.upper()
            # Database creation & USE are handled dynamically via DatabaseConfig
            if upper_stmt.startswith("CREATE DATABASE") or upper_stmt.startswith("USE "):
                continue
            conn.execute(text(stmt))


def setup_and_load_mysql(
    cleaned_csv_path: Path | None = None,
    schema_sql_path: Path | None = None,
) -> Dict[str, Any]:
    """
    Create normalized MySQL tables and import the cleaned SupportSense dataset.

    Returns a dictionary of inserted row counts per table.
    """
    ensure_directories()
    csv_path = cleaned_csv_path or CLEANED_CSV_PATH
    ddl_path = schema_sql_path or SCHEMA_SQL_PATH

    if not csv_path.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at {csv_path}. Run data_cleaning first."
        )
    if not ddl_path.exists():
        raise FileNotFoundError(f"Schema SQL file not found at {ddl_path}.")

    db_cfg = get_db_config(require_password=True)
    df = pd.read_csv(csv_path)
    print(
        f"[MySQL Setup] Loaded {len(df)} cleaned records. "
        f"Connecting to {db_cfg.host}:{db_cfg.port}/{db_cfg.database} as '{db_cfg.user}'..."
    )

    try:
        # Step 1: Ensure target database exists
        server_engine = create_engine(db_cfg.build_server_url(), pool_pre_ping=True)
        with server_engine.begin() as conn:
            conn.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{db_cfg.database}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            )
        server_engine.dispose()

        # Step 2: Connect to target database and apply normalized schema
        db_engine = create_engine(db_cfg.build_db_url(), pool_pre_ping=True)
        _execute_schema_ddl(db_engine, ddl_path)
        print("[MySQL Setup] Normalized schema created successfully.")

        # Step 3: Populate dimension / lookup tables and map surrogate keys
        with db_engine.begin() as conn:
            # 3a. Teams (assigned_team <-> category)
            teams_df = (
                df[["assigned_team", "category"]]
                .drop_duplicates()
                .rename(
                    columns={"assigned_team": "team_name", "category": "category_name"}
                )
                .sort_values("team_name")
                .reset_index(drop=True)
            )
            teams_df.to_sql("teams", conn, if_exists="append", index=False)
            team_rows = conn.execute(text("SELECT team_id, team_name FROM teams")).fetchall()
            team_map = {name: tid for tid, name in team_rows}

            # 3b. Priorities
            priorities_df = (
                df[["priority", "sla_target_hours"]]
                .drop_duplicates()
                .rename(columns={"priority": "priority_name"})
            )
            priorities_df["severity_rank"] = priorities_df["priority_name"].map(
                SEVERITY_MAP
            )
            priorities_df = priorities_df.sort_values("severity_rank").reset_index(
                drop=True
            )
            priorities_df.to_sql("priorities", conn, if_exists="append", index=False)
            prio_rows = conn.execute(
                text("SELECT priority_id, priority_name FROM priorities")
            ).fetchall()
            priority_map = {name: pid for pid, name in prio_rows}

            # 3c. Products
            products_df = (
                df[["product"]]
                .drop_duplicates()
                .rename(columns={"product": "product_name"})
                .sort_values("product_name")
                .reset_index(drop=True)
            )
            products_df.to_sql("products", conn, if_exists="append", index=False)
            prod_rows = conn.execute(
                text("SELECT product_id, product_name FROM products")
            ).fetchall()
            product_map = {name: pid for pid, name in prod_rows}

            # 3d. Cities
            cities_df = (
                df[["city"]]
                .drop_duplicates()
                .rename(columns={"city": "city_name"})
                .sort_values("city_name")
                .reset_index(drop=True)
            )
            cities_df.to_sql("cities", conn, if_exists="append", index=False)
            city_rows = conn.execute(
                text("SELECT city_id, city_name FROM cities")
            ).fetchall()
            city_map = {name: cid for cid, name in city_rows}

            # 3e. Agents (derive primary team from agent's most frequent team)
            agent_primary_team = (
                df.groupby("agent_id")["assigned_team"]
                .agg(lambda s: s.mode().iloc[0])
                .reset_index()
            )
            agent_primary_team["primary_team_id"] = agent_primary_team[
                "assigned_team"
            ].map(team_map)
            agents_df = agent_primary_team[["agent_id", "primary_team_id"]].sort_values(
                "agent_id"
            )
            agents_df.to_sql("agents", conn, if_exists="append", index=False)

            # 3f. Issue types linked to team_id
            issue_df = (
                df[["issue_type", "assigned_team"]]
                .drop_duplicates()
                .rename(columns={"issue_type": "issue_type_name"})
            )
            issue_df["team_id"] = issue_df["assigned_team"].map(team_map)
            issue_df = issue_df[["issue_type_name", "team_id"]].sort_values(
                "issue_type_name"
            )
            issue_df.to_sql("issue_types", conn, if_exists="append", index=False)
            issue_rows = conn.execute(
                text("SELECT issue_type_id, issue_type_name FROM issue_types")
            ).fetchall()
            issue_map = {name: iid for iid, name in issue_rows}

            # 3g. Fact table: tickets
            tickets_load = pd.DataFrame(
                {
                    "ticket_id": df["ticket_id"],
                    "created_at": pd.to_datetime(df["created_at"]),
                    "resolved_at": pd.to_datetime(df["resolved_at"]),
                    "customer_type": df["customer_type"],
                    "channel": df["channel"],
                    "issue_type_id": df["issue_type"].map(issue_map),
                    "priority_id": df["priority"].map(priority_map),
                    "team_id": df["assigned_team"].map(team_map),
                    "agent_id": df["agent_id"],
                    "city_id": df["city"].map(city_map),
                    "product_id": df["product"].map(product_map),
                    "first_response_minutes": df["first_response_minutes"].astype(int),
                    "resolution_hours": df["resolution_hours"],
                    "status": df["status"],
                    "satisfaction_rating": df["satisfaction_rating"],
                    "reopened": df["reopened"],
                    "sla_breached": df["sla_breached"],
                    "is_resolved": df["is_resolved"].astype(int),
                    "is_reopened": df["is_reopened"].astype(int),
                    "created_month": df["created_month"],
                    "created_month_label": df["created_month_label"],
                }
            )

            fk_cols = [
                "issue_type_id",
                "priority_id",
                "team_id",
                "city_id",
                "product_id",
            ]
            if tickets_load[fk_cols].isna().any().any():
                raise ValueError("Foreign key mapping failed for one or more tickets.")

            tickets_load.to_sql("tickets", conn, if_exists="append", index=False)

            # Verify row counts
            counts = {}
            for table_name in (
                "teams",
                "priorities",
                "products",
                "cities",
                "agents",
                "issue_types",
                "tickets",
            ):
                counts[table_name] = int(
                    conn.execute(text(f"SELECT COUNT(*) FROM `{table_name}`")).scalar()
                )

        db_engine.dispose()

        print("[MySQL Setup] Data import complete. Verified table row counts:")
        for tbl, cnt in counts.items():
            print(f"   - {tbl}: {cnt}")
        return counts

    except SQLAlchemyError as exc:
        raise RuntimeError(
            "MySQL database setup/import failed. Verify MySQL80 service is running "
            "and your `.env` credentials (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, "
            "`MYSQL_PASSWORD`) are valid."
        ) from exc


if __name__ == "__main__":
    setup_and_load_mysql()
