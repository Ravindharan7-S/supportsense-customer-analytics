-- ============================================================================
-- SupportSense – Customer Complaint Intelligence System
-- File: sql/02_analysis_queries.sql
-- Purpose: 22 analytical SQL queries covering SELECT, WHERE, GROUP BY, HAVING,
--          JOINs, Subqueries, CTEs, and Window Functions.
-- ============================================================================

-- QUERY 01: Executive KPI Summary
SELECT
    COUNT(*) AS total_tickets,
    SUM(is_resolved) AS resolved_tickets,
    SUM(CASE WHEN is_resolved = 0 THEN 1 ELSE 0 END) AS open_or_pending_tickets,
    ROUND(AVG(is_resolved) * 100, 2) AS resolution_rate_pct,
    ROUND(AVG(first_response_minutes), 2) AS avg_first_response_minutes,
    ROUND(AVG(resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(satisfaction_rating), 2) AS avg_csat_rating,
    SUM(CASE WHEN sla_breached = 'Yes' THEN 1 ELSE 0 END) AS sla_breached_tickets,
    ROUND(
        SUM(CASE WHEN sla_breached = 'No' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(is_resolved), 0),
        2
    ) AS sla_compliance_pct,
    ROUND(AVG(is_reopened) * 100, 2) AS reopen_rate_pct
FROM tickets;

-- QUERY 02: Ticket Status Breakdown
SELECT
    status,
    COUNT(*) AS ticket_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM tickets), 2) AS share_pct
FROM tickets
GROUP BY status
ORDER BY ticket_count DESC;

-- QUERY 03: Complaint Category and Team Performance (JOIN + GROUP BY)
SELECT
    tm.category_name AS category,
    tm.team_name AS assigned_team,
    COUNT(*) AS total_tickets,
    SUM(t.is_resolved) AS resolved_tickets,
    ROUND(AVG(t.first_response_minutes), 2) AS avg_first_response_min,
    ROUND(AVG(t.resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(t.satisfaction_rating), 2) AS avg_csat,
    SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) AS sla_breaches,
    ROUND(
        SUM(CASE WHEN t.sla_breached = 'No' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(t.is_resolved), 0),
        2
    ) AS sla_compliance_pct
FROM tickets t
JOIN teams tm ON t.team_id = tm.team_id
GROUP BY tm.category_name, tm.team_name
ORDER BY total_tickets DESC;

-- QUERY 04: Top 10 Specific Issue Types by Ticket Volume and SLA Breaches
SELECT
    it.issue_type_name AS issue_type,
    tm.category_name AS category,
    COUNT(*) AS total_tickets,
    ROUND(AVG(t.resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(t.satisfaction_rating), 2) AS avg_csat,
    SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) AS sla_breaches,
    ROUND(
        SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(t.is_resolved), 0),
        2
    ) AS sla_breach_pct
FROM tickets t
JOIN issue_types it ON t.issue_type_id = it.issue_type_id
JOIN teams tm ON t.team_id = tm.team_id
GROUP BY it.issue_type_name, tm.category_name
ORDER BY total_tickets DESC, sla_breach_pct DESC
LIMIT 10;

-- QUERY 05: Priority Distribution and SLA Compliance
SELECT
    pr.priority_name AS priority,
    pr.sla_target_hours,
    COUNT(*) AS total_tickets,
    SUM(t.is_resolved) AS resolved_tickets,
    ROUND(AVG(t.resolution_hours), 2) AS avg_resolution_hours,
    SUM(CASE WHEN t.sla_breached = 'No' THEN 1 ELSE 0 END) AS sla_met_count,
    SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) AS sla_breached_count,
    ROUND(
        SUM(CASE WHEN t.sla_breached = 'No' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(t.is_resolved), 0),
        2
    ) AS sla_compliance_pct,
    ROUND(AVG(t.satisfaction_rating), 2) AS avg_csat
FROM tickets t
JOIN priorities pr ON t.priority_id = pr.priority_id
GROUP BY pr.priority_id, pr.priority_name, pr.sla_target_hours, pr.severity_rank
ORDER BY pr.severity_rank ASC;

-- QUERY 06: Monthly Ticket Volume, Resolution Time, and SLA Compliance Trend
SELECT
    created_month,
    created_month_label,
    COUNT(*) AS total_tickets,
    SUM(is_resolved) AS resolved_tickets,
    SUM(CASE WHEN is_resolved = 0 THEN 1 ELSE 0 END) AS unresolved_tickets,
    ROUND(AVG(resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(satisfaction_rating), 2) AS avg_csat,
    ROUND(
        SUM(CASE WHEN sla_breached = 'No' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(is_resolved), 0),
        2
    ) AS sla_compliance_pct
FROM tickets
GROUP BY created_month, created_month_label
ORDER BY created_month ASC;

-- QUERY 07: Support Channel Performance Comparison
SELECT
    channel,
    COUNT(*) AS total_tickets,
    ROUND(AVG(first_response_minutes), 2) AS avg_first_response_min,
    ROUND(AVG(resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(satisfaction_rating), 2) AS avg_csat,
    ROUND(
        SUM(CASE WHEN sla_breached = 'No' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(is_resolved), 0),
        2
    ) AS sla_compliance_pct
FROM tickets
GROUP BY channel
ORDER BY total_tickets DESC;

-- QUERY 08: Customer Type Experience Analysis
SELECT
    customer_type,
    COUNT(*) AS total_tickets,
    SUM(is_resolved) AS resolved_tickets,
    ROUND(AVG(first_response_minutes), 2) AS avg_first_response_min,
    ROUND(AVG(resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(satisfaction_rating), 2) AS avg_csat,
    ROUND(AVG(is_reopened) * 100, 2) AS reopen_rate_pct
FROM tickets
GROUP BY customer_type
ORDER BY total_tickets DESC;

-- QUERY 09: Product-Wise Complaint Volume and Satisfaction
SELECT
    p.product_name AS product,
    COUNT(*) AS total_tickets,
    SUM(t.is_resolved) AS resolved_tickets,
    ROUND(AVG(t.resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(t.satisfaction_rating), 2) AS avg_csat,
    ROUND(
        SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(t.is_resolved), 0),
        2
    ) AS sla_breach_pct
FROM tickets t
JOIN products p ON t.product_id = p.product_id
GROUP BY p.product_name
ORDER BY total_tickets DESC;

-- QUERY 10: City-Wise Support Demand and SLA Breach Rate
SELECT
    c.city_name AS city,
    COUNT(*) AS total_tickets,
    SUM(t.is_resolved) AS resolved_tickets,
    ROUND(AVG(t.resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(t.satisfaction_rating), 2) AS avg_csat,
    ROUND(
        SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(t.is_resolved), 0),
        2
    ) AS sla_breach_pct
FROM tickets t
JOIN cities c ON t.city_id = c.city_id
GROUP BY c.city_name
ORDER BY total_tickets DESC;

-- QUERY 11: Agent Performance Leaderboard
SELECT
    a.agent_id,
    tm.team_name AS primary_team,
    COUNT(*) AS total_tickets,
    SUM(t.is_resolved) AS resolved_tickets,
    ROUND(AVG(t.first_response_minutes), 2) AS avg_first_response_min,
    ROUND(AVG(t.resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(t.satisfaction_rating), 2) AS avg_csat,
    ROUND(
        SUM(CASE WHEN t.sla_breached = 'No' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(t.is_resolved), 0),
        2
    ) AS sla_compliance_pct,
    SUM(t.is_reopened) AS reopened_tickets
FROM tickets t
JOIN agents a ON t.agent_id = a.agent_id
LEFT JOIN teams tm ON a.primary_team_id = tm.team_id
GROUP BY a.agent_id, tm.team_name
HAVING COUNT(*) >= 10
ORDER BY sla_compliance_pct DESC, avg_csat DESC;

-- QUERY 12: Reopened vs Non-Reopened Ticket Impact (Resolved Tickets)
SELECT
    reopened,
    COUNT(*) AS resolved_ticket_count,
    ROUND(AVG(resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(satisfaction_rating), 2) AS avg_csat,
    ROUND(
        SUM(CASE WHEN sla_breached = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
        2
    ) AS sla_breach_pct
FROM tickets
WHERE is_resolved = 1
GROUP BY reopened;

-- QUERY 13: Critical and High Priority Unresolved Backlog
SELECT
    t.ticket_id,
    t.created_at,
    pr.priority_name AS priority,
    t.status,
    tm.category_name AS category,
    it.issue_type_name AS issue_type,
    t.agent_id,
    c.city_name AS city,
    p.product_name AS product,
    t.first_response_minutes
FROM tickets t
JOIN priorities pr ON t.priority_id = pr.priority_id
JOIN teams tm ON t.team_id = tm.team_id
JOIN issue_types it ON t.issue_type_id = it.issue_type_id
JOIN cities c ON t.city_id = c.city_id
JOIN products p ON t.product_id = p.product_id
WHERE t.is_resolved = 0
  AND pr.priority_name IN ('Critical', 'High')
ORDER BY pr.severity_rank ASC, t.created_at ASC;

-- QUERY 14: Agents Slower Than Overall Average Resolution Time (Subquery)
SELECT
    agent_id,
    SUM(is_resolved) AS resolved_tickets,
    ROUND(AVG(resolution_hours), 2) AS agent_avg_resolution_hours,
    ROUND((SELECT AVG(resolution_hours) FROM tickets WHERE is_resolved = 1), 2) AS overall_avg_hours,
    ROUND(AVG(satisfaction_rating), 2) AS avg_csat
FROM tickets
WHERE is_resolved = 1
GROUP BY agent_id
HAVING AVG(resolution_hours) > (
    SELECT AVG(resolution_hours) FROM tickets WHERE is_resolved = 1
)
ORDER BY agent_avg_resolution_hours DESC;

-- QUERY 15: Cities Exceeding Overall SLA Breach Rate (Subquery)
SELECT
    c.city_name AS city,
    SUM(t.is_resolved) AS resolved_tickets,
    SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) AS sla_breaches,
    ROUND(
        SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(t.is_resolved), 0),
        2
    ) AS city_breach_pct
FROM tickets t
JOIN cities c ON t.city_id = c.city_id
GROUP BY c.city_name
HAVING (
    SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) * 100.0
    / NULLIF(SUM(t.is_resolved), 0)
) > (
    SELECT
        SUM(CASE WHEN sla_breached = 'Yes' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(is_resolved), 0)
    FROM tickets
)
ORDER BY city_breach_pct DESC;

-- QUERY 16: Month-over-Month Ticket Volume Change (CTE + LAG Window Function)
WITH monthly_counts AS (
    SELECT
        created_month,
        created_month_label,
        COUNT(*) AS ticket_count
    FROM tickets
    GROUP BY created_month, created_month_label
)
SELECT
    created_month,
    created_month_label,
    ticket_count,
    LAG(ticket_count) OVER (ORDER BY created_month) AS prev_month_count,
    ticket_count - LAG(ticket_count) OVER (ORDER BY created_month) AS mom_change,
    ROUND(
        (ticket_count - LAG(ticket_count) OVER (ORDER BY created_month)) * 100.0
        / NULLIF(LAG(ticket_count) OVER (ORDER BY created_month), 0),
        2
    ) AS mom_change_pct
FROM monthly_counts
ORDER BY created_month ASC;

-- QUERY 17: Top 2 Highest SLA-Breaching Issue Types per Category (CTE + DENSE_RANK)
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
    SELECT
        *,
        DENSE_RANK() OVER (
            PARTITION BY category
            ORDER BY sla_breach_pct DESC, sla_breaches DESC
        ) AS breach_rank
    FROM issue_sla_stats
)
SELECT
    category,
    issue_type,
    resolved_tickets,
    sla_breaches,
    sla_breach_pct,
    breach_rank
FROM ranked_issues
WHERE breach_rank <= 2
ORDER BY category ASC, breach_rank ASC;

-- QUERY 18: Agent Performance Tier Classification (CTE + CASE)
WITH agent_metrics AS (
    SELECT
        agent_id,
        COUNT(*) AS total_tickets,
        SUM(is_resolved) AS resolved_tickets,
        ROUND(AVG(resolution_hours), 2) AS avg_resolution_hours,
        ROUND(AVG(satisfaction_rating), 2) AS avg_csat,
        ROUND(
            SUM(CASE WHEN sla_breached = 'No' THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(is_resolved), 0),
            2
        ) AS sla_compliance_pct
    FROM tickets
    GROUP BY agent_id
)
SELECT
    agent_id,
    total_tickets,
    resolved_tickets,
    avg_resolution_hours,
    avg_csat,
    sla_compliance_pct,
    CASE
        WHEN sla_compliance_pct >= 70 AND avg_csat >= 3.3 THEN 'Top Performer'
        WHEN sla_compliance_pct >= 60 AND avg_csat >= 3.0 THEN 'Solid Performer'
        ELSE 'Needs Coaching'
    END AS performance_tier
FROM agent_metrics
ORDER BY sla_compliance_pct DESC, avg_csat DESC;

-- QUERY 19: First Response Time Bucket vs Customer Satisfaction
SELECT
    CASE
        WHEN first_response_minutes <= 15 THEN '0-15 min'
        WHEN first_response_minutes <= 30 THEN '16-30 min'
        WHEN first_response_minutes <= 60 THEN '31-60 min'
        ELSE '60+ min'
    END AS first_response_band,
    COUNT(*) AS total_tickets,
    ROUND(AVG(resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(satisfaction_rating), 2) AS avg_csat,
    ROUND(
        SUM(CASE WHEN sla_breached = 'No' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(is_resolved), 0),
        2
    ) AS sla_compliance_pct
FROM tickets
GROUP BY first_response_band
ORDER BY MIN(first_response_minutes) ASC;

-- QUERY 20: Day-of-Week Ticket Intake Pattern
SELECT
    DAYNAME(created_at) AS day_of_week,
    COUNT(*) AS total_tickets,
    ROUND(AVG(first_response_minutes), 2) AS avg_first_response_min,
    ROUND(AVG(resolution_hours), 2) AS avg_resolution_hours
FROM tickets
GROUP BY DAYNAME(created_at), DAYOFWEEK(created_at)
ORDER BY DAYOFWEEK(created_at) ASC;

-- QUERY 21: Peak Hour Ticket Intake Buckets (Shift Planning)
SELECT
    CASE
        WHEN HOUR(created_at) BETWEEN 0 AND 5 THEN 'Night (00-05)'
        WHEN HOUR(created_at) BETWEEN 6 AND 11 THEN 'Morning (06-11)'
        WHEN HOUR(created_at) BETWEEN 12 AND 17 THEN 'Afternoon (12-17)'
        ELSE 'Evening (18-23)'
    END AS time_window,
    COUNT(*) AS total_tickets,
    ROUND(AVG(first_response_minutes), 2) AS avg_first_response_min,
    ROUND(
        SUM(CASE WHEN sla_breached = 'Yes' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(is_resolved), 0),
        2
    ) AS sla_breach_pct
FROM tickets
GROUP BY time_window
ORDER BY total_tickets DESC;

-- QUERY 22: Product x Category Complaint Hotspots (HAVING Filter)
SELECT
    p.product_name AS product,
    tm.category_name AS category,
    COUNT(*) AS ticket_count,
    ROUND(AVG(t.resolution_hours), 2) AS avg_resolution_hours,
    ROUND(AVG(t.satisfaction_rating), 2) AS avg_csat,
    ROUND(
        SUM(CASE WHEN t.sla_breached = 'Yes' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(t.is_resolved), 0),
        2
    ) AS sla_breach_pct
FROM tickets t
JOIN products p ON t.product_id = p.product_id
JOIN teams tm ON t.team_id = tm.team_id
GROUP BY p.product_name, tm.category_name
HAVING COUNT(*) >= 15
ORDER BY ticket_count DESC, sla_breach_pct DESC;
