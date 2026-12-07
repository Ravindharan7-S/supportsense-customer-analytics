# SupportSense – Data Dictionary

## Original Columns (19 Fields)

| Column | Type | Description |
|---|---|---|
| `ticket_id` | String | Unique ticket identifier (`SS-10001` – `SS-10500`) |
| `created_at` | Datetime | Timestamp when the ticket was created |
| `resolved_at` | Datetime (nullable) | Timestamp when resolved; blank for 96 unresolved tickets |
| `customer_type` | Category | `New`, `Returning`, or `Premium` |
| `channel` | Category | `Chat`, `Email`, `Phone`, or `Web Form` |
| `category` | Category | `Technical`, `Billing`, `Delivery`, `Product`, or `Account` |
| `issue_type` | Category | Specific issue (21 distinct types across the 5 categories) |
| `priority` | Category | `Critical` (4h SLA), `High` (8h), `Medium` (24h), `Low` (48h) |
| `assigned_team` | Category | `Technical Support`, `Payments Team`, `Logistics Support`, `Product Support`, or `Account Services` |
| `agent_id` | String | Support agent code (`AG001` – `AG025`) |
| `city` | Category | Customer city (8 Indian metro/tier-1 & tier-2 cities) |
| `product` | Category | `Mobile App`, `Home Appliances`, `Subscription Service`, `Smart Devices`, or `Website` |
| `first_response_minutes` | Integer | Minutes elapsed until first agent response |
| `resolution_hours` | Float (nullable) | Hours taken to resolve; blank if unresolved |
| `status` | Category | `Resolved`, `In Progress`, `Open`, or `Pending Customer` |
| `satisfaction_rating` | Integer 1–5 (nullable) | Post-resolution CSAT score; blank if unresolved |
| `reopened` | Flag (`Yes`/`No`) | Whether the ticket was reopened |
| `sla_target_hours` | Integer | SLA resolution target in hours determined by priority |
| `sla_breached` | Category | `Yes`, `No`, or `Not Applicable` (for unresolved tickets) |

## Engineered Analytical Columns (Added in `cleaned_support_tickets.csv`)

| Column | Type | Description |
|---|---|---|
| `is_resolved` | Integer (`0`/`1`) | `1` if `status == 'Resolved'`, else `0` |
| `is_reopened` | Integer (`0`/`1`) | `1` if `reopened == 'Yes'`, else `0` |
| `created_date` | Date (`YYYY-MM-DD`) | Calendar date of ticket creation |
| `created_year` | Integer | Year of ticket creation (`2025` or `2026`) |
| `created_month` | String (`YYYY-MM`) | Sortable year-month key |
| `created_month_label` | String (`MMM YYYY`) | Human-readable month label (e.g., `Jun 2025`) |
| `created_quarter` | String | Quarter label (e.g., `2025Q2`) |
| `created_day_of_week` | String | Day name (`Monday` – `Sunday`) |
| `created_hour` | Integer (`0`–`23`) | Hour of ticket creation |
| `first_response_bucket` | Category | `0-15 min`, `16-30 min`, `31-60 min`, `60+ min` |
| `resolution_bucket` | Category | `0-8 hrs`, `8-24 hrs`, `24-48 hrs`, `48+ hrs`, `Unresolved` |
| `csat_sentiment` | Category | `Satisfied (4-5)`, `Neutral (3)`, `Dissatisfied (1-2)`, `Not Rated` |
