# SupportSense – Data Exploration Report

- **Source file:** `SupportSense_Customer_Support_Tickets.csv`
- **Shape:** 500 rows × 19 columns
- **Full-row duplicates:** 0
- **Duplicate `ticket_id` values:** 0
- **Created timestamp range:** 2025-01-01 10:45:00 to 2026-01-01 05:56:00
- **Resolved timestamp range:** 2025-01-01 20:39:00 to 2026-01-01 13:56:00
- **Invalid `created_at` values:** 0
- **Invalid non-null `resolved_at` values:** 0
- **Whitespace issues across text columns:** 0 columns
- **SLA breach label mismatches:** 0
- **Max difference (`resolved_at - created_at` vs `resolution_hours`):** 0.0000 hours

## Column Data Types & Non-Null Counts

| Column | Dtype | Non-Null | Missing |
|---|---|---:|---:|
| `ticket_id` | `str` | 500 | 0 |
| `created_at` | `str` | 500 | 0 |
| `resolved_at` | `str` | 404 | 96 |
| `customer_type` | `str` | 500 | 0 |
| `channel` | `str` | 500 | 0 |
| `category` | `str` | 500 | 0 |
| `issue_type` | `str` | 500 | 0 |
| `priority` | `str` | 500 | 0 |
| `assigned_team` | `str` | 500 | 0 |
| `agent_id` | `str` | 500 | 0 |
| `city` | `str` | 500 | 0 |
| `product` | `str` | 500 | 0 |
| `first_response_minutes` | `int64` | 500 | 0 |
| `resolution_hours` | `float64` | 404 | 96 |
| `status` | `str` | 500 | 0 |
| `satisfaction_rating` | `float64` | 404 | 96 |
| `reopened` | `str` | 500 | 0 |
| `sla_target_hours` | `int64` | 500 | 0 |
| `sla_breached` | `str` | 500 | 0 |

## Missing Value Alignment Check

- Resolved tickets (`status == 'Resolved'`): 404
- Unresolved tickets (`Open` / `In Progress` / `Pending Customer`): 96
- Missing resolution fields among Resolved tickets: `{'resolved_at': 0, 'resolution_hours': 0, 'satisfaction_rating': 0}`
- Non-null resolution fields among Unresolved tickets: `{'resolved_at': 0, 'resolution_hours': 0, 'satisfaction_rating': 0}`

> **Finding:** All 96 missing values in `resolved_at`, `resolution_hours`, and `satisfaction_rating` occur structurally on the 96 unresolved tickets (where `sla_breached = 'Not Applicable'`).

## Numeric Summary (Raw Data)

| metric | first_response_minutes | resolution_hours | satisfaction_rating | sla_target_hours |
| --- | ---: | ---: | ---: | ---: |
| count | 500.0 | 404.0 | 404.0 | 500.0 |
| mean | 34.72 | 20.48 | 3.26 | 24.84 |
| std | 25.64 | 17.38 | 1.15 | 15.0 |
| min | 1.0 | 0.5 | 1.0 | 4.0 |
| 25% | 15.75 | 8.0 | 3.0 | 8.0 |
| 50% | 28.0 | 15.7 | 3.0 | 24.0 |
| 75% | 46.0 | 27.3 | 4.0 | 24.0 |
| max | 163.0 | 100.3 | 5.0 | 48.0 |

## Key Categorical Distributions

### `status` (4 unique)

| Value | Count | Share (%) |
|---|---:|---:|
| Resolved | 404 | 80.8% |
| In Progress | 42 | 8.4% |
| Open | 31 | 6.2% |
| Pending Customer | 23 | 4.6% |

### `priority` (4 unique)

| Value | Count | Share (%) |
|---|---:|---:|
| Medium | 228 | 45.6% |
| High | 123 | 24.6% |
| Low | 122 | 24.4% |
| Critical | 27 | 5.4% |

### `category` (5 unique)

| Value | Count | Share (%) |
|---|---:|---:|
| Technical | 128 | 25.6% |
| Billing | 110 | 22.0% |
| Delivery | 101 | 20.2% |
| Product | 82 | 16.4% |
| Account | 79 | 15.8% |

### `assigned_team` (5 unique)

| Value | Count | Share (%) |
|---|---:|---:|
| Technical Support | 128 | 25.6% |
| Payments Team | 110 | 22.0% |
| Logistics Support | 101 | 20.2% |
| Product Support | 82 | 16.4% |
| Account Services | 79 | 15.8% |

### `channel` (4 unique)

| Value | Count | Share (%) |
|---|---:|---:|
| Chat | 177 | 35.4% |
| Email | 138 | 27.6% |
| Phone | 123 | 24.6% |
| Web Form | 62 | 12.4% |

### `customer_type` (3 unique)

| Value | Count | Share (%) |
|---|---:|---:|
| Returning | 278 | 55.6% |
| New | 136 | 27.2% |
| Premium | 86 | 17.2% |

### `product` (5 unique)

| Value | Count | Share (%) |
|---|---:|---:|
| Mobile App | 113 | 22.6% |
| Home Appliances | 101 | 20.2% |
| Subscription Service | 101 | 20.2% |
| Smart Devices | 100 | 20.0% |
| Website | 85 | 17.0% |

### `city` (8 unique)

| Value | Count | Share (%) |
|---|---:|---:|
| Hyderabad | 68 | 13.6% |
| Bengaluru | 67 | 13.4% |
| Pune | 66 | 13.2% |
| Kolkata | 65 | 13.0% |
| Chennai | 63 | 12.6% |
| Delhi | 61 | 12.2% |
| Mumbai | 59 | 11.8% |
| Coimbatore | 51 | 10.2% |

### `reopened` (2 unique)

| Value | Count | Share (%) |
|---|---:|---:|
| No | 475 | 95.0% |
| Yes | 25 | 5.0% |

### `sla_breached` (3 unique)

| Value | Count | Share (%) |
|---|---:|---:|
| No | 262 | 52.4% |
| Yes | 142 | 28.4% |
| Not Applicable | 96 | 19.2% |
