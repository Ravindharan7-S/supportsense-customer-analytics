# SupportSense – System Architecture

## End-to-End Pipeline Flow

```text
+---------------------------------------------------------------+
| 1. Raw Data Layer (Preserved Untouched)                       |
|    data/raw/SupportSense_Customer_Support_Tickets.csv (500)   |
+-------------------------------+-------------------------------+
                                |
                                v
+---------------------------------------------------------------+
| 2. Exploration & Cleaning (Python / Pandas / NumPy)           |
|    - src/data_exploration.py -> data_exploration_report.md    |
|    - src/data_cleaning.py    -> cleaned_support_tickets.csv   |
+-------------------------------+-------------------------------+
                                |
                                v
+---------------------------------------------------------------+
| 3. Relational Storage (MySQL 8.0 + SQLAlchemy + PyMySQL)      |
|    - sql/01_schema.sql (7 normalized tables + 1 view)         |
|    - src/db_setup.py (transactional lookup & fact load)       |
+-------------------------------+-------------------------------+
                                |
                                v
+---------------------------------------------------------------+
| 4. SQL & Business Analytics (MySQL + Seaborn + Matplotlib)    |
|    - sql/02_analysis_queries.sql + src/sql_analysis.py (22 Q) |
|    - src/business_analytics.py -> 6 PNG charts + CSV summaries|
+-------------------------------+-------------------------------+
                                |
                                v
+---------------------------------------------------------------+
| 5. Executive Reporting Layer (OpenPyXL + Microsoft Excel)     |
|    - src/excel_dashboard.py + src/add_excel_pivots.ps1        |
|    -> SupportSense_Executive_Dashboard.xlsx                   |
+---------------------------------------------------------------+
```

## Design Principles

1. **Raw Data Immutability:** Original input files are never overwritten; all transformations write to `data/processed/`.
2. **Environment-Based Secrets:** Database credentials live in `.env` (git-ignored) and are loaded via `src/config.py`.
3. **3NF Normalized Schema + BI View:** Dimension tables (`teams`, `priorities`, `products`, `cities`, `agents`, `issue_types`) eliminate redundancy while `vw_tickets_enriched` simplifies ad-hoc reporting.
4. **Live Formula Workbook:** The Excel dashboard calculates KPIs and category/priority/monthly/agent tables directly from `Tickets_Data` using native Excel formulas (`COUNTIFS`, `AVERAGEIFS`, `IFERROR`), paired with PivotTables and Slicers.
