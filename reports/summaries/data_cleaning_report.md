# SupportSense – Data Cleaning Audit Report

- **Raw input:** `C:\Users\AI\Desktop\project\data\raw\SupportSense_Customer_Support_Tickets.csv` (500 rows)
- **Cleaned output:** `C:\Users\AI\Desktop\project\data\processed\cleaned_support_tickets.csv` (500 rows × 31 columns)
- **Exact duplicates removed:** 0
- **Duplicate `ticket_id` rows removed:** 0
- **SLA labels corrected during validation:** 0
- **Resolved tickets:** 404 (80.8%)
- **Unresolved tickets (intentionally retained with NULL resolution fields):** 96

## Cleaning & Standardization Actions Applied

1. Verified all 19 expected schema columns were present.
2. Trimmed leading/trailing whitespace on string columns and normalized empty values to null.
3. Checked and deduplicated rows on full records and `ticket_id`.
4. Parsed `created_at` and `resolved_at` into `datetime64` and validated chronological order.
5. Cast `first_response_minutes` and `sla_target_hours` to integer, `resolution_hours` to 2-decimal float, and `satisfaction_rating` to nullable integer (`Int64`, range 1–5).
6. Verified `sla_breached` logic against `resolution_hours > sla_target_hours` for resolved tickets.
7. Engineered analytical columns (`is_resolved`, `is_reopened`, `created_date`, `created_year`, `created_month`, `created_month_label`, `created_quarter`, `created_day_of_week`, `created_hour`, `first_response_bucket`, `resolution_bucket`, `csat_sentiment`).