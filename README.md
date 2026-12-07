# SupportSense – Customer Complaint Intelligence System

An end-to-end **Customer Support Analytics & Complaint Intelligence** project built with **Python 3, Pandas, NumPy, Matplotlib, Seaborn, MySQL, SQLAlchemy, PyMySQL, OpenPyXL, and Microsoft Excel**.

SupportSense ingests 500 customer support tickets, validates and cleans the data while preserving the raw dataset, loads it into a 3NF-normalized MySQL database, runs 22 analytical SQL queries (including CTEs, subqueries, JOINs, and window functions), produces diagnostic charts, and generates a live, formula-and-PivotTable interactive Excel executive dashboard.

---

## Key Features

- **Automated Data Exploration & Quality Auditing:** Profiles schema, duplicates, structural nulls, SLA consistency, and timestamp accuracy (`src/data_exploration.py`).
- **Non-Destructive Data Cleaning & Feature Engineering:** Preserves original CSV/XLSX files in `data/raw/` and outputs a validated, enriched dataset in `data/processed/cleaned_support_tickets.csv` (`src/data_cleaning.py`).
- **Normalized MySQL 8.0 Database:** 7 relational tables (`teams`, `priorities`, `products`, `cities`, `agents`, `issue_types`, `tickets`) with primary/foreign keys, check constraints, indexes, and a reporting view `vw_tickets_enriched` (`sql/01_schema.sql`, `src/db_setup.py`).
- **22 Production SQL Queries:** Covers `SELECT`, `WHERE`, `GROUP BY`, `HAVING`, `JOIN`, scalar/correlated subqueries, CTEs (`WITH`), `LAG()`, and `DENSE_RANK()` (`sql/02_analysis_queries.sql`, `src/sql_analysis.py`).
- **Business Analytics & Visualization:** Generates 6 high-resolution PNG charts and 10 CSV summary tables (`src/business_analytics.py`).
- **Interactive Excel Dashboard:** Multi-sheet `.xlsx` workbook featuring 10 live formula KPI cards, 6 native Excel charts, dynamic `COUNTIFS`/`AVERAGEIFS` summary tables, an Agent Scorecard with conditional formatting, a filterable Excel Table (`tbl_Tickets`), and native Excel PivotTables + Slicers (`src/excel_dashboard.py`, `src/add_excel_pivots.ps1`).
- **Secure Credential Management:** Database host, user, port, database name, and password are loaded via environment variables / `.env` (`src/config.py`).

---

## Observed Headline Results (500 Support Tickets)

| KPI Metric | Value |
|---|---:|
| **Total Tickets** | 500 |
| **Resolved Tickets** | 404 (80.8%) |
| **Unresolved Backlog** | 96 (42 In Progress, 31 Open, 23 Pending Customer) |
| **Avg First Response Time** | 34.72 minutes |
| **Avg Resolution Time** | 20.48 hours (Median: 15.70 hours) |
| **SLA Compliance Rate** | 64.85% (262 met / 142 breached) |
| **Avg Customer Satisfaction (CSAT)** | 3.26 / 5.0 |
| **Reopen Rate** | 5.0% (25 tickets) |

---

## Project Architecture & Folder Structure

```text
project/
├── data/
│   ├── raw/                        # Preserved original CSV & Data Dictionary Excel
│   └── processed/                  # Cleaned & feature-engineered CSV
├── src/
│   ├── config.py                   # Path & environment variable configuration
│   ├── data_exploration.py         # Module 1: Data profiling & quality audit
│   ├── data_cleaning.py            # Module 2: Cleaning & feature engineering
│   ├── db_setup.py                 # Module 3: MySQL schema creation & data import
│   ├── sql_analysis.py             # Module 4: Executes 22 SQL queries & exports CSV/MD
│   ├── business_analytics.py       # Module 5: Pandas KPIs & Matplotlib/Seaborn charts
│   ├── excel_dashboard.py          # Module 6: OpenPyXL interactive dashboard builder
│   ├── add_excel_pivots.ps1        # Optional Windows Excel COM PivotTable + Slicer injector
│   └── main.py                     # End-to-end pipeline orchestrator
├── sql/
│   ├── 01_schema.sql               # Normalized MySQL DDL (7 tables + view)
│   └── 02_analysis_queries.sql     # 22 documented analytical SQL queries
├── reports/
│   ├── excel/                      # SupportSense_Executive_Dashboard.xlsx
│   ├── charts/                     # 6 Seaborn/Matplotlib PNG charts
│   └── summaries/                  # Audit reports, KPI CSVs, SQL export CSVs
├── docs/
│   ├── architecture.md
│   ├── database_setup.md
│   ├── data_dictionary.md
│   └── interview_qa.md
├── screenshots/
│   └── README.md                   # Guidance for capturing portfolio screenshots
├── .env.example                    # Template for MySQL environment variables
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Local Setup & Execution Instructions

### 1. Install Python Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 2. Configure MySQL Environment Variables

1. Ensure **MySQL Server 8.0** is running locally (e.g., Windows service `MySQL80`).
2. Copy `.env.example` to `.env` and enter your MySQL password:

```powershell
Copy-Item .env.example .env
```

`.env` example:
```ini
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_actual_password
MYSQL_DATABASE=supportsense_db
```

### 3. Run the Full End-to-End Pipeline

```powershell
python -m src.main
```

This runs all 6 steps automatically:
1. Data Exploration -> `reports/summaries/data_exploration_report.md`
2. Data Cleaning -> `data/processed/cleaned_support_tickets.csv`
3. MySQL Schema & Data Import -> `supportsense_db`
4. 22 SQL Queries Execution -> `reports/summaries/sql_query_results.md` & `reports/summaries/sql_exports/`
5. Business Analytics & Charts -> `reports/charts/*.png` & `reports/summaries/*.csv`
6. Excel Dashboard Generation -> `reports/excel/SupportSense_Executive_Dashboard.xlsx`

> **Tip:** To run everything *except* the MySQL steps (for quick offline/CSV verification):
> ```powershell
> python -m src.main --skip-db
> ```

---

## Sample Analytical SQL Queries

All 22 queries are maintained in [`sql/02_analysis_queries.sql`](sql/02_analysis_queries.sql). Example highlights:

```sql
-- Priority Distribution and SLA Compliance (JOIN + GROUP BY)
SELECT
    pr.priority_name AS priority,
    pr.sla_target_hours,
    COUNT(*) AS total_tickets,
    ROUND(AVG(t.resolution_hours), 2) AS avg_resolution_hours,
    ROUND(
        SUM(CASE WHEN t.sla_breached = 'No' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(t.is_resolved), 0),
        2
    ) AS sla_compliance_pct
FROM tickets t
JOIN priorities pr ON t.priority_id = pr.priority_id
GROUP BY pr.priority_id, pr.priority_name, pr.sla_target_hours, pr.severity_rank
ORDER BY pr.severity_rank ASC;
```

```sql
-- Top 2 Highest SLA-Breaching Issue Types per Category (CTE + DENSE_RANK)
WITH issue_sla_stats AS (
    SELECT
        tm.category_name AS category,
        it.issue_type_name AS issue_type,
        SUM(t.is_resolved) AS resolved_tickets,
        SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) AS sla_breaches,
        ROUND(
            SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(t.is_resolved), 0),
            2
        ) AS sla_breach_pct
    FROM tickets t
    JOIN teams tm ON t.team_id = tm.team_id
    JOIN issue_types it ON t.issue_type_id = it.issue_type_id
    GROUP BY tm.category_name, it.issue_type_name
),
ranked_issues AS (
    SELECT *, DENSE_RANK() OVER (PARTITION BY category ORDER BY sla_breach_pct DESC) AS breach_rank
    FROM issue_sla_stats
)
SELECT category, issue_type, resolved_tickets, sla_breaches, sla_breach_pct
FROM ranked_issues
WHERE breach_rank <= 2;
```

---

## Documentation & Interview Guide

- **System Architecture:** [`docs/architecture.md`](docs/architecture.md)
- **Database Setup Guide:** [`docs/database_setup.md`](docs/database_setup.md)
- **Data Dictionary:** [`docs/data_dictionary.md`](docs/data_dictionary.md)
- **Interview Q&A & Elevator Pitch:** [`docs/interview_qa.md`](docs/interview_qa.md)
- **Screenshots Guidance:** [`screenshots/README.md`](screenshots/README.md)
