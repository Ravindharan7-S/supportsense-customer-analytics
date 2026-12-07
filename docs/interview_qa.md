# SupportSense – Interview Preparation & Project Explanation Guide

## 30-Second Elevator Pitch

> "I built **SupportSense**, an end-to-end Customer Complaint Intelligence System using Python, MySQL, and Excel. Starting from 500 raw customer support tickets, I implemented automated data profiling and cleaning in Pandas, designed a 3NF-normalized MySQL database with 7 tables and foreign keys, wrote 22 analytical SQL queries using JOINs, CTEs, subqueries, and window functions, generated Seaborn/Matplotlib diagnostic charts, and delivered an interactive formula-and-PivotTable Excel executive dashboard."

## Common Interview Questions & Answers

### 1. Why did you keep the 96 missing values in `resolved_at`, `resolution_hours`, and `satisfaction_rating` instead of imputing them?
Because those missing values are **structurally valid (Missing Not At Random)** — all 96 correspond strictly to unresolved tickets (`In Progress`, `Open`, `Pending Customer`), where `sla_breached = 'Not Applicable'`. Imputing fake resolution hours or CSAT ratings onto open tickets would distort SLA compliance and satisfaction averages. Instead, we preserved `NULL`s and added an `is_resolved` flag so aggregations filter cleanly.

### 2. Why normalize the CSV into 7 MySQL tables instead of keeping one flat table?
Normalization (3NF) eliminates repeating text strings (`team_name`, `priority_name`, `product_name`, `city_name`, `issue_type_name`), enforces referential integrity via foreign keys (e.g., `issue_types.team_id -> teams.team_id`), guarantees consistent `sla_target_hours` per priority, and demonstrates real-world relational modeling. For analyst convenience, `vw_tickets_enriched` joins the tables back into a single queryable view.

### 3. What were the biggest operational insights from the dataset?
- Across **500 tickets**, **404 (80.8%)** were resolved with an overall **64.85% SLA compliance rate** and **3.26/5.0 average CSAT**.
- **Technical** had the highest ticket volume (**128 tickets**) and the highest reopen rate (**8.59%**), while **Delivery** had the lowest SLA compliance (**57.14%**).
- **High-priority** tickets (8h target) experienced the worst SLA compliance (**53.12%**), indicating a staffing or triage bottleneck on urgent 8-hour tickets.
- **Web Form** had the lowest CSAT (**2.90**) and lowest SLA compliance (**60.78%**) compared to **Chat** (**3.37** CSAT, **65.96%** SLA compliance).

### 4. How did you prevent SQL credentials from leaking?
Database configuration (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`) is loaded via `python-dotenv` and `os.getenv()` in `src/config.py`, with `.env` listed in `.gitignore` and `.env.example` provided as a template.

### 5. How is the Excel dashboard made dynamic rather than static?
Every KPI card and summary table in `Executive_Dashboard`, `Analytics_Tables`, and `Agent_Performance` uses live Excel formulas (`COUNTIFS`, `AVERAGEIFS`, `IFERROR`, `SUM`) pointing to the structured `Tickets_Data` Excel table (`tbl_Tickets`), paired with native Excel charts, conditional formatting, and interactive PivotTables with Slicers on `Pivot_Analysis`.
