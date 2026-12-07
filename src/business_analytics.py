"""
Module 5: Business Analytics & Visualization for SupportSense.

Computes descriptive and diagnostic KPIs across complaint categories, priorities,
SLA compliance, customer satisfaction, channels, products, cities, monthly
trends, and agent performance. Generates Seaborn/Matplotlib charts in
`reports/charts/` and structured summary files in `reports/summaries/`.
"""

from pathlib import Path
from typing import Any, Dict

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sqlalchemy import create_engine, text

from src.config import (
    CHARTS_DIR,
    CLEANED_CSV_PATH,
    SUMMARIES_DIR,
    ensure_directories,
    get_db_config,
)

# Consistent executive color palette
PALETTE = {
    "navy": "#1B365D",
    "teal": "#008080",
    "amber": "#D97706",
    "crimson": "#C0392B",
    "emerald": "#2E7D32",
    "slate": "#5C6B73",
    "light_blue": "#3B82F6",
}


def _load_analytics_dataframe(source: str = "csv") -> pd.DataFrame:
    """Load ticket data from either cleaned CSV or MySQL `vw_tickets_enriched`."""
    if source == "mysql":
        db_cfg = get_db_config(require_password=True)
        engine = create_engine(db_cfg.build_db_url(), pool_pre_ping=True)
        with engine.connect() as conn:
            df = pd.read_sql(text("SELECT * FROM vw_tickets_enriched"), conn)
        engine.dispose()
    else:
        if not CLEANED_CSV_PATH.exists():
            raise FileNotFoundError(
                f"Cleaned CSV not found at {CLEANED_CSV_PATH}. Run data_cleaning first."
            )
        df = pd.read_csv(CLEANED_CSV_PATH)

    df["created_at"] = pd.to_datetime(df["created_at"])
    df["resolved_at"] = pd.to_datetime(df["resolved_at"])
    return df


def _sla_compliance_pct(group: pd.DataFrame) -> float:
    """Compute SLA compliance % among resolved tickets in a group."""
    resolved = group[group["is_resolved"] == 1]
    if len(resolved) == 0:
        return np.nan
    met = (resolved["sla_breached"] == "No").sum()
    return round((met / len(resolved)) * 100.0, 2)


def _summarize_group(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Produce uniform operational KPIs grouped by a single categorical column."""
    rows = []
    for key, grp in df.groupby(group_col, dropna=False):
        resolved = grp[grp["is_resolved"] == 1]
        breaches = int((resolved["sla_breached"] == "Yes").sum())
        sla_comp = _sla_compliance_pct(grp)
        rows.append(
            {
                group_col: key,
                "total_tickets": int(len(grp)),
                "resolved_tickets": int(len(resolved)),
                "unresolved_tickets": int(len(grp) - len(resolved)),
                "avg_first_response_min": round(grp["first_response_minutes"].mean(), 2),
                "avg_resolution_hours": (
                    round(resolved["resolution_hours"].mean(), 2)
                    if len(resolved)
                    else np.nan
                ),
                "avg_csat": (
                    round(resolved["satisfaction_rating"].mean(), 2)
                    if len(resolved)
                    else np.nan
                ),
                "sla_breaches": breaches,
                "sla_compliance_pct": sla_comp,
                "reopen_rate_pct": round(grp["is_reopened"].mean() * 100.0, 2),
            }
        )
    return (
        pd.DataFrame(rows)
        .sort_values("total_tickets", ascending=False)
        .reset_index(drop=True)
    )


def _configure_plot_style() -> None:
    """Set clean Seaborn styling for readable portfolio/executive charts."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def _generate_charts(
    df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    category_df: pd.DataFrame,
    priority_df: pd.DataFrame,
    channel_df: pd.DataFrame,
    agent_df: pd.DataFrame,
    issue_df: pd.DataFrame,
) -> list[Path]:
    """Generate and save 6 analytical PNG charts in `reports/charts/`."""
    _configure_plot_style()
    saved_charts: list[Path] = []

    # 1. Monthly Ticket Volume & SLA Compliance Trend
    fig, ax1 = plt.subplots(figsize=(11, 5.2))
    x = np.arange(len(monthly_df))
    bars = ax1.bar(
        x,
        monthly_df["total_tickets"],
        color=PALETTE["navy"],
        alpha=0.85,
        label="Total Tickets",
    )
    ax1.set_ylabel("Ticket Volume", color=PALETTE["navy"], fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(monthly_df["created_month_label"], rotation=35, ha="right")
    ax1.set_ylim(0, monthly_df["total_tickets"].max() * 1.25)

    for bar in bars:
        height = bar.get_height()
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            height + 0.8,
            f"{int(height)}",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )

    ax2 = ax1.twinx()
    ax2.plot(
        x,
        monthly_df["sla_compliance_pct"],
        color=PALETTE["amber"],
        marker="o",
        linewidth=2.3,
        label="SLA Compliance (%)",
    )
    ax2.set_ylabel("SLA Compliance (%)", color=PALETTE["amber"], fontweight="bold")
    ax2.set_ylim(0, 110)
    ax2.grid(False)

    plt.title("Monthly Ticket Volume & SLA Compliance Trend")
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")
    plt.tight_layout()
    chart1 = CHARTS_DIR / "01_monthly_ticket_and_sla_trend.png"
    plt.savefig(chart1, dpi=180)
    plt.close(fig)
    saved_charts.append(chart1)

    # 2. Complaint Category Volume & Avg Resolution Hours
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    cat_sorted = category_df.sort_values("total_tickets", ascending=True)
    axes[0].barh(cat_sorted["category"], cat_sorted["total_tickets"], color=PALETTE["teal"])
    axes[0].set_title("Tickets by Complaint Category")
    axes[0].set_xlabel("Total Tickets")
    for idx, val in enumerate(cat_sorted["total_tickets"]):
        axes[0].text(val + 1.5, idx, f"{int(val)}", va="center", fontsize=9)
    axes[0].set_xlim(0, cat_sorted["total_tickets"].max() * 1.18)

    cat_res = category_df.sort_values("avg_resolution_hours", ascending=True)
    axes[1].barh(
        cat_res["category"], cat_res["avg_resolution_hours"], color=PALETTE["light_blue"]
    )
    axes[1].set_title("Avg Resolution Time (Hours) by Category")
    axes[1].set_xlabel("Average Resolution Hours")
    for idx, val in enumerate(cat_res["avg_resolution_hours"]):
        axes[1].text(val + 0.3, idx, f"{val:.1f}h", va="center", fontsize=9)
    axes[1].set_xlim(0, cat_res["avg_resolution_hours"].max() * 1.18)

    plt.tight_layout()
    chart2 = CHARTS_DIR / "02_category_breakdown_and_resolution.png"
    plt.savefig(chart2, dpi=180)
    plt.close(fig)
    saved_charts.append(chart2)

    # 3. Priority SLA Compliance vs Breach Breakdown
    prio_order = ["Critical", "High", "Medium", "Low"]
    prio_plot = (
        priority_df.set_index("priority").reindex(prio_order).reset_index()
    )
    prio_plot["sla_met"] = prio_plot["resolved_tickets"] - prio_plot["sla_breaches"]
    fig, ax = plt.subplots(figsize=(9.5, 5))
    xp = np.arange(len(prio_plot))
    width = 0.35
    b1 = ax.bar(
        xp - width / 2,
        prio_plot["sla_met"],
        width,
        label="SLA Met",
        color=PALETTE["emerald"],
    )
    b2 = ax.bar(
        xp + width / 2,
        prio_plot["sla_breaches"],
        width,
        label="SLA Breached",
        color=PALETTE["crimson"],
    )
    ax.set_xticks(xp)
    ax.set_xticklabels(
        [
            f"{row['priority']}\n(Target: {int(row['sla_target_hours'])}h | {row['sla_compliance_pct']:.1f}% Met)"
            for _, row in prio_plot.iterrows()
        ]
    )
    ax.set_ylabel("Resolved Tickets")
    ax.set_title("SLA Compliance vs Breaches by Priority Level")
    ax.legend()
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + 1.5,
            f"{int(h)}",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )
    ax.set_ylim(0, max(prio_plot["sla_met"].max(), prio_plot["sla_breaches"].max()) * 1.18)
    plt.tight_layout()
    chart3 = CHARTS_DIR / "03_priority_sla_compliance.png"
    plt.savefig(chart3, dpi=180)
    plt.close(fig)
    saved_charts.append(chart3)

    # 4. Channel Performance & CSAT Rating Distribution
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    sns.barplot(
        data=channel_df,
        x="channel",
        y="total_tickets",
        hue="channel",
        palette="Blues_d",
        legend=False,
        ax=axes[0],
    )
    axes[0].set_title("Ticket Volume by Support Channel")
    axes[0].set_xlabel("Channel")
    axes[0].set_ylabel("Total Tickets")
    for p in axes[0].patches:
        axes[0].text(
            p.get_x() + p.get_width() / 2,
            p.get_height() + 2,
            f"{int(p.get_height())}",
            ha="center",
            fontsize=9,
        )
    axes[0].set_ylim(0, channel_df["total_tickets"].max() * 1.15)

    rated = df.dropna(subset=["satisfaction_rating"]).copy()
    rated["satisfaction_rating"] = rated["satisfaction_rating"].astype(int)
    csat_counts = rated["satisfaction_rating"].value_counts().sort_index()
    csat_colors = [
        PALETTE["crimson"],
        "#E67E22",
        PALETTE["amber"],
        "#52B788",
        PALETTE["emerald"],
    ]
    bars_csat = axes[1].bar(
        csat_counts.index.astype(str),
        csat_counts.values,
        color=csat_colors,
    )
    axes[1].set_title(
        f"Customer Satisfaction Rating Distribution (Avg: {rated['satisfaction_rating'].mean():.2f}/5)"
    )
    axes[1].set_xlabel("Satisfaction Rating (1 = Lowest, 5 = Highest)")
    axes[1].set_ylabel("Rated Tickets")
    for bar in bars_csat:
        h = bar.get_height()
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            h + 1.5,
            f"{int(h)}",
            ha="center",
            fontsize=9,
        )
    axes[1].set_ylim(0, csat_counts.max() * 1.15)

    plt.tight_layout()
    chart4 = CHARTS_DIR / "04_channel_and_csat_analysis.png"
    plt.savefig(chart4, dpi=180)
    plt.close(fig)
    saved_charts.append(chart4)

    # 5. Agent Performance Leaderboard (Top 12 by SLA Compliance)
    top_agents = agent_df.sort_values(
        ["sla_compliance_pct", "avg_csat"], ascending=[True, True]
    ).tail(15)
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = [
        PALETTE["emerald"] if v >= 70 else (PALETTE["teal"] if v >= 60 else PALETTE["amber"])
        for v in top_agents["sla_compliance_pct"]
    ]
    bars = ax.barh(top_agents["agent_id"], top_agents["sla_compliance_pct"], color=colors)
    ax.axvline(
        agent_df["sla_compliance_pct"].mean(),
        color=PALETTE["crimson"],
        linestyle="--",
        linewidth=1.5,
        label=f"Team Avg ({agent_df['sla_compliance_pct'].mean():.1f}%)",
    )
    ax.set_xlabel("SLA Compliance (%)")
    ax.set_title("Top 15 Agents by SLA Compliance Rate")
    ax.set_xlim(0, 105)
    for bar, (_, row) in zip(bars, top_agents.iterrows()):
        ax.text(
            bar.get_width() + 1.2,
            bar.get_y() + bar.get_height() / 2,
            f"{row['sla_compliance_pct']:.1f}% (CSAT {row['avg_csat']:.2f}, n={int(row['total_tickets'])})",
            va="center",
            fontsize=8.5,
        )
    ax.legend(loc="lower right")
    plt.tight_layout()
    chart5 = CHARTS_DIR / "05_agent_performance_leaderboard.png"
    plt.savefig(chart5, dpi=180)
    plt.close(fig)
    saved_charts.append(chart5)

    # 6. Top 10 Issue Types by Volume & SLA Breach %
    top_issues = issue_df.head(10).sort_values("total_tickets", ascending=True).copy()
    top_issues["sla_breach_pct"] = (
        (top_issues["sla_breaches"] / top_issues["resolved_tickets"]) * 100.0
    ).round(1)
    fig, ax = plt.subplots(figsize=(10.5, 5.5))
    bars = ax.barh(
        top_issues["issue_type"],
        top_issues["total_tickets"],
        color=PALETTE["navy"],
        alpha=0.88,
    )
    ax.set_title("Top 10 Specific Issue Types by Volume (with SLA Breach %)")
    ax.set_xlabel("Total Tickets")
    ax.set_xlim(0, top_issues["total_tickets"].max() * 1.28)
    for bar, (_, row) in zip(bars, top_issues.iterrows()):
        ax.text(
            bar.get_width() + 0.6,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['total_tickets'])} tickets ({row['sla_breach_pct']:.1f}% breach)",
            va="center",
            fontsize=8.5,
        )
    plt.tight_layout()
    chart6 = CHARTS_DIR / "06_issue_type_hotspots.png"
    plt.savefig(chart6, dpi=180)
    plt.close(fig)
    saved_charts.append(chart6)

    return saved_charts


def run_business_analytics(source: str = "csv") -> Dict[str, Any]:
    """
    Run full SupportSense business analytics and export summaries + charts.

    `source` can be `'csv'` (cleaned dataset) or `'mysql'` (`vw_tickets_enriched`).
    """
    ensure_directories()
    print(f"[Analytics] Loading dataset for analytics from source='{source}'...")
    df = _load_analytics_dataframe(source=source)

    resolved = df[df["is_resolved"] == 1]
    unresolved = df[df["is_resolved"] == 0]
    sla_met_count = int((resolved["sla_breached"] == "No").sum())
    sla_breach_count = int((resolved["sla_breached"] == "Yes").sum())

    kpis = {
        "total_tickets": int(len(df)),
        "resolved_tickets": int(len(resolved)),
        "unresolved_tickets": int(len(unresolved)),
        "open_tickets": int((df["status"] == "Open").sum()),
        "in_progress_tickets": int((df["status"] == "In Progress").sum()),
        "pending_customer_tickets": int((df["status"] == "Pending Customer").sum()),
        "resolution_rate_pct": round((len(resolved) / len(df)) * 100.0, 2),
        "avg_first_response_minutes": round(df["first_response_minutes"].mean(), 2),
        "avg_resolution_hours": round(resolved["resolution_hours"].mean(), 2),
        "median_resolution_hours": round(resolved["resolution_hours"].median(), 2),
        "avg_csat_rating": round(resolved["satisfaction_rating"].mean(), 2),
        "sla_met_count": sla_met_count,
        "sla_breached_count": sla_breach_count,
        "sla_compliance_pct": round((sla_met_count / len(resolved)) * 100.0, 2),
        "reopened_count": int(df["is_reopened"].sum()),
        "reopen_rate_pct": round(df["is_reopened"].mean() * 100.0, 2),
    }

    # Dimensional summaries
    category_df = _summarize_group(df, "category")
    priority_df = _summarize_group(df, "priority").merge(
        df[["priority", "sla_target_hours"]].drop_duplicates(),
        on="priority",
        how="left",
    )
    channel_df = _summarize_group(df, "channel")
    customer_df = _summarize_group(df, "customer_type")
    product_df = _summarize_group(df, "product")
    city_df = _summarize_group(df, "city")
    issue_df = _summarize_group(df, "issue_type")
    agent_df = _summarize_group(df, "agent_id")

    # Monthly trend sorted chronologically
    monthly_rows = []
    for month_key, grp in df.groupby("created_month"):
        res_grp = grp[grp["is_resolved"] == 1]
        monthly_rows.append(
            {
                "created_month": month_key,
                "created_month_label": grp["created_month_label"].iloc[0],
                "total_tickets": int(len(grp)),
                "resolved_tickets": int(len(res_grp)),
                "unresolved_tickets": int(len(grp) - len(res_grp)),
                "avg_first_response_min": round(grp["first_response_minutes"].mean(), 2),
                "avg_resolution_hours": (
                    round(res_grp["resolution_hours"].mean(), 2)
                    if len(res_grp)
                    else np.nan
                ),
                "avg_csat": (
                    round(res_grp["satisfaction_rating"].mean(), 2)
                    if len(res_grp)
                    else np.nan
                ),
                "sla_breaches": int((res_grp["sla_breached"] == "Yes").sum()),
                "sla_compliance_pct": _sla_compliance_pct(grp),
            }
        )
    monthly_df = pd.DataFrame(monthly_rows).sort_values("created_month").reset_index(drop=True)

    # Export CSV summaries
    summary_tables = {
        "kpi_overview": pd.DataFrame([kpis]),
        "category_summary": category_df,
        "priority_summary": priority_df,
        "monthly_trend": monthly_df,
        "channel_summary": channel_df,
        "customer_type_summary": customer_df,
        "product_summary": product_df,
        "city_summary": city_df,
        "issue_type_summary": issue_df,
        "agent_performance_summary": agent_df.sort_values(
            ["sla_compliance_pct", "avg_csat"], ascending=[False, False]
        ),
    }
    for name, tbl in summary_tables.items():
        tbl.to_csv(SUMMARIES_DIR / f"{name}.csv", index=False)

    charts = _generate_charts(
        df=df,
        monthly_df=monthly_df,
        category_df=category_df,
        priority_df=priority_df,
        channel_df=channel_df,
        agent_df=agent_df,
        issue_df=issue_df,
    )

    # Write Markdown executive summary grounded strictly in computed data
    top_cat = category_df.iloc[0]
    worst_prio = priority_df.sort_values("sla_compliance_pct").iloc[0]
    best_agent = agent_df.sort_values(
        ["sla_compliance_pct", "avg_csat"], ascending=[False, False]
    ).iloc[0]
    reopen_stats = (
        resolved.groupby("reopened")
        .agg(
            count=("ticket_id", "count"),
            avg_hours=("resolution_hours", "mean"),
            avg_csat=("satisfaction_rating", "mean"),
        )
        .round(2)
    )

    md_summary = [
        "# SupportSense – Executive Business Analytics Summary",
        "",
        "## Headline KPIs",
        "",
        f"- **Total Tickets:** {kpis['total_tickets']}",
        f"- **Resolved Tickets:** {kpis['resolved_tickets']} ({kpis['resolution_rate_pct']}%)",
        f"- **Unresolved Backlog:** {kpis['unresolved_tickets']} "
        f"(In Progress: {kpis['in_progress_tickets']}, Open: {kpis['open_tickets']}, Pending Customer: {kpis['pending_customer_tickets']})",
        f"- **Average First Response Time:** {kpis['avg_first_response_minutes']} minutes",
        f"- **Average Resolution Time:** {kpis['avg_resolution_hours']} hours (Median: {kpis['median_resolution_hours']} hours)",
        f"- **SLA Compliance Rate:** {kpis['sla_compliance_pct']}% ({kpis['sla_met_count']} met / {kpis['sla_breached_count']} breached)",
        f"- **Average Customer Satisfaction (CSAT):** {kpis['avg_csat_rating']} / 5.0",
        f"- **Reopened Tickets:** {kpis['reopened_count']} ({kpis['reopen_rate_pct']}% of all tickets)",
        "",
        "## Key Analytical Findings",
        "",
        f"1. **Top Complaint Category:** `{top_cat['category']}` leads volume with {int(top_cat['total_tickets'])} tickets "
        f"(avg resolution: {top_cat['avg_resolution_hours']}h, SLA compliance: {top_cat['sla_compliance_pct']}%).",
        f"2. **Highest SLA Risk Priority:** `{worst_prio['priority']}` tickets (target {int(worst_prio['sla_target_hours'])}h) "
        f"recorded the lowest SLA compliance at {worst_prio['sla_compliance_pct']}% (avg resolution: {worst_prio['avg_resolution_hours']}h).",
        f"3. **Top Performing Agent (by SLA Compliance):** `{best_agent['agent_id']}` achieved {best_agent['sla_compliance_pct']}% SLA compliance "
        f"with an average CSAT of {best_agent['avg_csat']} across {int(best_agent['total_tickets'])} tickets.",
        f"4. **Reopened Ticket Impact:** Reopened resolved tickets averaged "
        f"{reopen_stats.loc['Yes', 'avg_hours']}h resolution and {reopen_stats.loc['Yes', 'avg_csat']} CSAT vs. "
        f"{reopen_stats.loc['No', 'avg_hours']}h and {reopen_stats.loc['No', 'avg_csat']} CSAT for non-reopened tickets.",
        "",
        "## Generated Visual Charts (`reports/charts/`)",
        "",
    ]
    for chart in charts:
        md_summary.append(f"- `{chart.name}`")

    report_path = SUMMARIES_DIR / "business_analytics_summary.md"
    report_path.write_text("\n".join(md_summary), encoding="utf-8")

    print(f"[Analytics] KPIs computed -> SLA Compliance: {kpis['sla_compliance_pct']}%, Avg CSAT: {kpis['avg_csat_rating']}")
    print(f"[Analytics] Generated {len(charts)} charts in: {CHARTS_DIR}")
    print(f"[Analytics] Summary report saved to: {report_path}")

    return {
        "kpis": kpis,
        "charts": [str(c) for c in charts],
        "summary_report": str(report_path),
    }


if __name__ == "__main__":
    run_business_analytics()
