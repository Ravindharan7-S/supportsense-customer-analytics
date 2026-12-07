"""
Module 4 & 7: Automated SQL Analysis Runner for SupportSense.

Parses all 22 analytical queries from `sql/02_analysis_queries.sql`, executes
each query against MySQL using SQLAlchemy, exports CSV snapshots for key tables,
and writes a combined Markdown report to `reports/summaries/sql_query_results.md`.
"""

import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from src.config import (
    ANALYSIS_SQL_PATH,
    SUMMARIES_DIR,
    ensure_directories,
    get_db_config,
)


def parse_named_queries(sql_path: Path) -> List[Tuple[str, str]]:
    """
    Parse `-- QUERY XX: <Title>` blocks from the SQL analysis file.

    Returns a list of (query_title, sql_text) tuples.
    """
    content = sql_path.read_text(encoding="utf-8")
    pattern = re.compile(r"^--\s*(QUERY\s+\d+:\s*.+)$", re.MULTILINE)
    matches = list(pattern.finditer(content))
    if not matches:
        raise ValueError(f"No '-- QUERY XX: ...' sections found in {sql_path}")

    queries: List[Tuple[str, str]] = []
    for idx, match in enumerate(matches):
        title = match.group(1).strip()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(content)
        sql_block = content[start:end].strip().rstrip(";")
        if sql_block:
            queries.append((title, sql_block))
    return queries


def _df_to_markdown(df: pd.DataFrame) -> str:
    """Format a query result DataFrame into a clean Markdown table."""
    if df.empty:
        return "_No rows returned._"
    cols = [str(c) for c in df.columns]
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join("---" for _ in cols) + " |",
    ]
    for _, row in df.iterrows():
        cells = ["NULL" if pd.isna(row[c]) else str(row[c]) for c in df.columns]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def run_sql_analysis(sql_path: Path | None = None) -> Dict[str, Any]:
    """
    Execute all SQL queries against MySQL and save structured results.

    Returns a summary dictionary with total queries run and output file paths.
    """
    ensure_directories()
    query_file = sql_path or ANALYSIS_SQL_PATH
    queries = parse_named_queries(query_file)

    db_cfg = get_db_config(require_password=True)
    exports_dir = SUMMARIES_DIR / "sql_exports"
    exports_dir.mkdir(parents=True, exist_ok=True)

    print(
        f"[SQL Analysis] Running {len(queries)} queries against "
        f"{db_cfg.host}:{db_cfg.port}/{db_cfg.database}..."
    )

    md_lines = [
        "# SupportSense – MySQL Analytical Query Results",
        "",
        f"- **Database:** `{db_cfg.database}`",
        f"- **Total queries executed:** {len(queries)}",
        "",
    ]

    executed_summaries: List[Dict[str, Any]] = []

    try:
        engine = create_engine(db_cfg.build_db_url(), pool_pre_ping=True)
        with engine.connect() as conn:
            for idx, (title, sql_text) in enumerate(queries, start=1):
                df = pd.read_sql(text(sql_text), conn)
                slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
                csv_out = exports_dir / f"{idx:02d}_{slug[:50]}.csv"
                df.to_csv(csv_out, index=False)

                md_lines.append(f"## {title}")
                md_lines.append("")
                md_lines.append(f"_Rows returned: {len(df)} | CSV: `{csv_out.name}`_")
                md_lines.append("")
                md_lines.append(_df_to_markdown(df))
                md_lines.append("")

                executed_summaries.append(
                    {"title": title, "rows": len(df), "csv": str(csv_out)}
                )
                print(f"   [OK] {title} ({len(df)} rows)")

        engine.dispose()
    except SQLAlchemyError as exc:
        raise RuntimeError(
            "Failed executing SQL analysis queries against MySQL. "
            "Ensure `db_setup.py` has been run and `.env` credentials are valid."
        ) from exc

    report_path = SUMMARIES_DIR / "sql_query_results.md"
    report_path.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"[SQL Analysis] Saved full Markdown query report to: {report_path}")

    return {
        "queries_executed": len(executed_summaries),
        "report_path": str(report_path),
        "exports_dir": str(exports_dir),
        "details": executed_summaries,
    }


if __name__ == "__main__":
    run_sql_analysis()
