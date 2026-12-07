"""
Module 2: Data Cleaning & Feature Engineering for SupportSense.

Reads the preserved raw CSV, validates and standardizes all columns, converts
timestamps and numeric types, checks business logic, engineers analytical fields,
and writes the cleaned dataset to `data/processed/cleaned_support_tickets.csv`.
"""

from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd

from src.config import CLEANED_CSV_PATH, SUMMARIES_DIR, ensure_directories, get_raw_csv_path
from src.data_exploration import REQUIRED_COLUMNS


def _bucket_first_response(minutes: float) -> str:
    """Group first response time (minutes) into operational SLA bands."""
    if minutes <= 15:
        return "0-15 min"
    if minutes <= 30:
        return "16-30 min"
    if minutes <= 60:
        return "31-60 min"
    return "60+ min"


def _bucket_resolution_hours(hours: float) -> str:
    """Group ticket resolution time (hours) into clear performance bands."""
    if pd.isna(hours):
        return "Unresolved"
    if hours <= 8:
        return "0-8 hrs"
    if hours <= 24:
        return "8-24 hrs"
    if hours <= 48:
        return "24-48 hrs"
    return "48+ hrs"


def _label_csat(rating: float) -> str:
    """Convert numeric CSAT rating (1-5) into customer sentiment bucket."""
    if pd.isna(rating):
        return "Not Rated"
    if rating >= 4:
        return "Satisfied (4-5)"
    if rating == 3:
        return "Neutral (3)"
    return "Dissatisfied (1-2)"


def clean_dataset(
    raw_csv_path: Path | None = None,
    output_csv_path: Path | None = None,
) -> Dict[str, Any]:
    """
    Clean and validate the raw support ticket dataset and export a clean CSV.

    Preserves the raw input file untouched and returns cleaning audit stats.
    """
    ensure_directories()
    source_path = raw_csv_path or get_raw_csv_path()
    target_path = output_csv_path or CLEANED_CSV_PATH

    print(f"[Cleaning] Reading raw dataset: {source_path}")
    df = pd.read_csv(source_path)

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Cannot clean dataset; missing columns: {missing_cols}")

    initial_rows = len(df)

    # 1. Trim whitespace on all text columns and normalize empty strings to NaN
    text_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    for col in text_cols:
        df[col] = df[col].astype("string").str.strip()
        df.loc[df[col] == "", col] = pd.NA

    # 2. Remove exact duplicates or duplicate ticket_id rows (keeping first)
    df = df.drop_duplicates().copy()
    after_exact_dedup = len(df)
    df = df.drop_duplicates(subset=["ticket_id"], keep="first").copy()
    duplicates_removed = initial_rows - len(df)

    # 3. Standardize timestamp columns
    df["created_at"] = pd.to_datetime(df["created_at"], errors="raise")
    df["resolved_at"] = pd.to_datetime(df["resolved_at"], errors="raise")

    # Validate chronological order where resolved_at exists
    bad_chronology = df["resolved_at"].notna() & (df["resolved_at"] < df["created_at"])
    if bad_chronology.any():
        bad_ids = df.loc[bad_chronology, "ticket_id"].tolist()
        raise ValueError(f"Found tickets resolved before creation: {bad_ids}")

    # 4. Enforce numeric data types and valid bounds
    df["first_response_minutes"] = pd.to_numeric(
        df["first_response_minutes"], errors="raise"
    ).astype(int)
    df["sla_target_hours"] = pd.to_numeric(
        df["sla_target_hours"], errors="raise"
    ).astype(int)
    df["resolution_hours"] = pd.to_numeric(
        df["resolution_hours"], errors="raise"
    ).round(2)
    df["satisfaction_rating"] = pd.to_numeric(
        df["satisfaction_rating"], errors="raise"
    ).astype("Int64")

    if (df["first_response_minutes"] < 0).any():
        raise ValueError("Negative values found in first_response_minutes.")
    if (df["resolution_hours"].dropna() <= 0).any():
        raise ValueError("Non-positive values found in resolution_hours.")
    invalid_ratings = df["satisfaction_rating"].dropna()
    if ((invalid_ratings < 1) | (invalid_ratings > 5)).any():
        raise ValueError("Out-of-range satisfaction_rating values found (expected 1-5).")

    # 5. Re-verify structural consistency for resolved vs unresolved tickets
    is_resolved_mask = df["status"] == "Resolved"
    df["is_resolved"] = is_resolved_mask.astype(int)
    df["is_reopened"] = (df["reopened"] == "Yes").astype(int)

    # Recompute SLA breach indicator deterministically to guarantee consistency
    recomputed_sla = np.where(
        ~is_resolved_mask,
        "Not Applicable",
        np.where(df["resolution_hours"] > df["sla_target_hours"], "Yes", "No"),
    )
    sla_corrections = int((df["sla_breached"].astype(str) != recomputed_sla).sum())
    df["sla_breached"] = recomputed_sla

    # 6. Derive time and analytical features for SQL & Excel reporting
    df["created_date"] = df["created_at"].dt.strftime("%Y-%m-%d")
    df["created_year"] = df["created_at"].dt.year.astype(int)
    df["created_month"] = df["created_at"].dt.strftime("%Y-%m")
    df["created_month_label"] = df["created_at"].dt.strftime("%b %Y")
    df["created_quarter"] = df["created_at"].dt.to_period("Q").astype(str)
    df["created_day_of_week"] = df["created_at"].dt.day_name()
    df["created_hour"] = df["created_at"].dt.hour.astype(int)

    df["first_response_bucket"] = df["first_response_minutes"].apply(
        _bucket_first_response
    )
    df["resolution_bucket"] = df["resolution_hours"].apply(_bucket_resolution_hours)
    df["csat_sentiment"] = df["satisfaction_rating"].apply(_label_csat)

    # Sort deterministically by ticket_id for clean reproducibility
    df = df.sort_values("ticket_id").reset_index(drop=True)

    # Format timestamps cleanly as ISO-like strings for portable CSV & MySQL loading
    export_df = df.copy()
    export_df["created_at"] = export_df["created_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
    export_df["resolved_at"] = export_df["resolved_at"].dt.strftime("%Y-%m-%d %H:%M:%S")

    export_df.to_csv(target_path, index=False)

    # Write a concise cleaning audit report
    audit_lines = [
        "# SupportSense – Data Cleaning Audit Report",
        "",
        f"- **Raw input:** `{source_path}` ({initial_rows:,} rows)",
        f"- **Cleaned output:** `{target_path}` ({len(export_df):,} rows × {export_df.shape[1]} columns)",
        f"- **Exact duplicates removed:** {initial_rows - after_exact_dedup}",
        f"- **Duplicate `ticket_id` rows removed:** {duplicates_removed}",
        f"- **SLA labels corrected during validation:** {sla_corrections}",
        f"- **Resolved tickets:** {int(is_resolved_mask.sum())} ({is_resolved_mask.mean() * 100:.1f}%)",
        f"- **Unresolved tickets (intentionally retained with NULL resolution fields):** {int((~is_resolved_mask).sum())}",
        "",
        "## Cleaning & Standardization Actions Applied",
        "",
        "1. Verified all 19 expected schema columns were present.",
        "2. Trimmed leading/trailing whitespace on string columns and normalized empty values to null.",
        "3. Checked and deduplicated rows on full records and `ticket_id`.",
        "4. Parsed `created_at` and `resolved_at` into `datetime64` and validated chronological order.",
        "5. Cast `first_response_minutes` and `sla_target_hours` to integer, `resolution_hours` to 2-decimal float, and `satisfaction_rating` to nullable integer (`Int64`, range 1–5).",
        "6. Verified `sla_breached` logic against `resolution_hours > sla_target_hours` for resolved tickets.",
        "7. Engineered analytical columns (`is_resolved`, `is_reopened`, `created_date`, `created_year`, `created_month`, `created_month_label`, `created_quarter`, `created_day_of_week`, `created_hour`, `first_response_bucket`, `resolution_bucket`, `csat_sentiment`).",
    ]
    audit_path = SUMMARIES_DIR / "data_cleaning_report.md"
    audit_path.write_text("\n".join(audit_lines), encoding="utf-8")

    print(f"[Cleaning] Cleaned dataset saved to: {target_path} ({len(export_df)} rows)")
    print(f"[Cleaning] Audit report saved to: {audit_path}")

    return {
        "initial_rows": initial_rows,
        "cleaned_rows": len(export_df),
        "cleaned_cols": export_df.shape[1],
        "duplicates_removed": duplicates_removed,
        "sla_corrections": sla_corrections,
        "output_path": str(target_path),
        "audit_path": str(audit_path),
    }


if __name__ == "__main__":
    clean_dataset()
