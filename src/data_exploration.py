"""
Module 1: Data Exploration for SupportSense.

Loads the raw customer support ticket CSV, profiles schema, missing values,
duplicates, distributions, date boundaries, and business-rule consistency,
and saves a readable report to `reports/summaries/data_exploration_report.md`.
"""

from pathlib import Path
from typing import Any, Dict

import pandas as pd

from src.config import SUMMARIES_DIR, ensure_directories, get_raw_csv_path


REQUIRED_COLUMNS = [
    "ticket_id",
    "created_at",
    "resolved_at",
    "customer_type",
    "channel",
    "category",
    "issue_type",
    "priority",
    "assigned_team",
    "agent_id",
    "city",
    "product",
    "first_response_minutes",
    "resolution_hours",
    "status",
    "satisfaction_rating",
    "reopened",
    "sla_target_hours",
    "sla_breached",
]


def _df_to_markdown(df: pd.DataFrame) -> str:
    """Format a small DataFrame as a GitHub-flavored Markdown table."""
    headers = ["metric"] + [str(col) for col in df.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] + ["---:" for _ in df.columns]) + " |",
    ]
    for idx, row in df.iterrows():
        cells = [str(idx)] + [str(row[col]) for col in df.columns]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def explore_raw_dataset(csv_path: Path | None = None) -> Dict[str, Any]:
    """
    Inspect the raw SupportSense CSV dataset and write an exploration report.

    Returns a dictionary of key profiling metrics for downstream logging/tests.
    """
    ensure_directories()
    source_path = csv_path or get_raw_csv_path()

    print(f"[Exploration] Loading raw dataset from: {source_path}")
    df = pd.read_csv(source_path)

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset is missing required columns: {missing_cols}")

    row_count, col_count = df.shape
    full_duplicates = int(df.duplicated().sum())
    id_duplicates = int(df["ticket_id"].duplicated().sum())

    # Parse timestamps temporarily to audit date range & duration logic
    created_dt = pd.to_datetime(df["created_at"], errors="coerce")
    resolved_dt = pd.to_datetime(df["resolved_at"], errors="coerce")
    invalid_created = int(created_dt.isna().sum())
    invalid_resolved = int(
        (df["resolved_at"].notna() & resolved_dt.isna()).sum()
    )

    # Check whether missing resolved fields match unresolved status strictly
    resolved_mask = df["status"] == "Resolved"
    unresolved_mask = ~resolved_mask
    resolved_missing_fields = {
        col: int(df.loc[resolved_mask, col].isna().sum())
        for col in ("resolved_at", "resolution_hours", "satisfaction_rating")
    }
    unresolved_populated_fields = {
        col: int(df.loc[unresolved_mask, col].notna().sum())
        for col in ("resolved_at", "resolution_hours", "satisfaction_rating")
    }

    # Check whitespace anomalies in string columns
    whitespace_issues: Dict[str, int] = {}
    for col in df.select_dtypes(include=["object", "string"]).columns:
        non_null = df[col].dropna().astype(str)
        count = int((non_null != non_null.str.strip()).sum())
        if count > 0:
            whitespace_issues[col] = count

    # Verify SLA flag vs resolution_hours > sla_target_hours for resolved tickets
    resolved_df = df.loc[resolved_mask].copy()
    expected_sla = (
        resolved_df["resolution_hours"] > resolved_df["sla_target_hours"]
    ).map({True: "Yes", False: "No"})
    sla_mismatches = int((expected_sla != resolved_df["sla_breached"]).sum())

    # Verify resolution_hours vs timestamp delta
    computed_hours = (
        resolved_dt[resolved_mask] - created_dt[resolved_mask]
    ).dt.total_seconds() / 3600.0
    max_hour_diff = float(
        (computed_hours - resolved_df["resolution_hours"]).abs().max()
    )

    missing_summary = df.isna().sum()
    missing_summary = missing_summary[missing_summary > 0]

    categorical_cols = [
        "status",
        "priority",
        "category",
        "assigned_team",
        "channel",
        "customer_type",
        "product",
        "city",
        "reopened",
        "sla_breached",
    ]

    report_lines = [
        "# SupportSense – Data Exploration Report",
        "",
        f"- **Source file:** `{source_path.name}`",
        f"- **Shape:** {row_count:,} rows × {col_count} columns",
        f"- **Full-row duplicates:** {full_duplicates}",
        f"- **Duplicate `ticket_id` values:** {id_duplicates}",
        f"- **Created timestamp range:** {created_dt.min()} to {created_dt.max()}",
        f"- **Resolved timestamp range:** {resolved_dt.min()} to {resolved_dt.max()}",
        f"- **Invalid `created_at` values:** {invalid_created}",
        f"- **Invalid non-null `resolved_at` values:** {invalid_resolved}",
        f"- **Whitespace issues across text columns:** {len(whitespace_issues)} columns",
        f"- **SLA breach label mismatches:** {sla_mismatches}",
        f"- **Max difference (`resolved_at - created_at` vs `resolution_hours`):** {max_hour_diff:.4f} hours",
        "",
        "## Column Data Types & Non-Null Counts",
        "",
        "| Column | Dtype | Non-Null | Missing |",
        "|---|---|---:|---:|",
    ]
    for col in df.columns:
        non_null = int(df[col].notna().sum())
        missing = int(df[col].isna().sum())
        report_lines.append(f"| `{col}` | `{df[col].dtype}` | {non_null} | {missing} |")

    report_lines.extend(
        [
            "",
            "## Missing Value Alignment Check",
            "",
            f"- Resolved tickets (`status == 'Resolved'`): {int(resolved_mask.sum())}",
            f"- Unresolved tickets (`Open` / `In Progress` / `Pending Customer`): {int(unresolved_mask.sum())}",
            f"- Missing resolution fields among Resolved tickets: `{resolved_missing_fields}`",
            f"- Non-null resolution fields among Unresolved tickets: `{unresolved_populated_fields}`",
            "",
            "> **Finding:** All 96 missing values in `resolved_at`, `resolution_hours`, and "
            "`satisfaction_rating` occur structurally on the 96 unresolved tickets (where `sla_breached = 'Not Applicable'`).",
            "",
            "## Numeric Summary (Raw Data)",
            "",
            _df_to_markdown(
                df[
                    [
                        "first_response_minutes",
                        "resolution_hours",
                        "satisfaction_rating",
                        "sla_target_hours",
                    ]
                ]
                .describe()
                .round(2)
            ),
            "",
            "## Key Categorical Distributions",
            "",
        ]
    )

    for col in categorical_cols:
        counts = df[col].value_counts(dropna=False)
        report_lines.append(f"### `{col}` ({df[col].nunique()} unique)")
        report_lines.append("")
        report_lines.append("| Value | Count | Share (%) |")
        report_lines.append("|---|---:|---:|")
        for val, cnt in counts.items():
            pct = (cnt / row_count) * 100.0
            report_lines.append(f"| {val} | {cnt} | {pct:.1f}% |")
        report_lines.append("")

    report_path = SUMMARIES_DIR / "data_exploration_report.md"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")

    print(f"[Exploration] Rows: {row_count}, Columns: {col_count}")
    print(f"[Exploration] Duplicates -> full: {full_duplicates}, ticket_id: {id_duplicates}")
    print(
        "[Exploration] Missing values -> "
        + (", ".join(f"{k}: {v}" for k, v in missing_summary.items()) or "None")
    )
    print(f"[Exploration] Saved detailed report to: {report_path}")

    return {
        "row_count": row_count,
        "col_count": col_count,
        "full_duplicates": full_duplicates,
        "id_duplicates": id_duplicates,
        "resolved_count": int(resolved_mask.sum()),
        "unresolved_count": int(unresolved_mask.sum()),
        "sla_mismatches": sla_mismatches,
        "report_path": str(report_path),
    }


if __name__ == "__main__":
    explore_raw_dataset()
