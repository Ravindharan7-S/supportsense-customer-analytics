-- ============================================================================
-- SupportSense – Customer Complaint Intelligence System
-- File: sql/01_schema.sql
-- Purpose: Normalized MySQL 8.0 schema with primary keys, foreign keys,
--          indexes, and an enriched reporting view.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS supportsense_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE supportsense_db;

-- Drop dependent view and tables in reverse FK order for clean re-runs
DROP VIEW IF EXISTS vw_tickets_enriched;
DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS issue_types;
DROP TABLE IF EXISTS agents;
DROP TABLE IF EXISTS cities;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS priorities;
DROP TABLE IF EXISTS teams;

-- 1. Teams & Complaint Categories (1:1 mapping in SupportSense operations)
CREATE TABLE teams (
    team_id INT AUTO_INCREMENT PRIMARY KEY,
    team_name VARCHAR(60) NOT NULL UNIQUE,
    category_name VARCHAR(60) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 2. Ticket Priorities & SLA Targets
CREATE TABLE priorities (
    priority_id INT AUTO_INCREMENT PRIMARY KEY,
    priority_name VARCHAR(20) NOT NULL UNIQUE,
    sla_target_hours INT NOT NULL,
    severity_rank TINYINT NOT NULL
) ENGINE=InnoDB;

-- 3. Support Products / Services
CREATE TABLE products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(60) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 4. Customer Cities
CREATE TABLE cities (
    city_id INT AUTO_INCREMENT PRIMARY KEY,
    city_name VARCHAR(60) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 5. Support Agents
CREATE TABLE agents (
    agent_id VARCHAR(10) PRIMARY KEY,
    primary_team_id INT NULL,
    CONSTRAINT fk_agents_primary_team
        FOREIGN KEY (primary_team_id) REFERENCES teams(team_id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

-- 6. Specific Issue Types linked to Responsible Team/Category
CREATE TABLE issue_types (
    issue_type_id INT AUTO_INCREMENT PRIMARY KEY,
    issue_type_name VARCHAR(80) NOT NULL UNIQUE,
    team_id INT NOT NULL,
    CONSTRAINT fk_issue_types_team
        FOREIGN KEY (team_id) REFERENCES teams(team_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 7. Core Fact Table: Customer Support Tickets
CREATE TABLE tickets (
    ticket_id VARCHAR(20) PRIMARY KEY,
    created_at DATETIME NOT NULL,
    resolved_at DATETIME NULL,
    customer_type VARCHAR(20) NOT NULL,
    channel VARCHAR(20) NOT NULL,
    issue_type_id INT NOT NULL,
    priority_id INT NOT NULL,
    team_id INT NOT NULL,
    agent_id VARCHAR(10) NOT NULL,
    city_id INT NOT NULL,
    product_id INT NOT NULL,
    first_response_minutes INT NOT NULL,
    resolution_hours DECIMAL(6, 2) NULL,
    status VARCHAR(30) NOT NULL,
    satisfaction_rating TINYINT NULL,
    reopened VARCHAR(5) NOT NULL,
    sla_breached VARCHAR(20) NOT NULL,
    is_resolved TINYINT(1) NOT NULL,
    is_reopened TINYINT(1) NOT NULL,
    created_month CHAR(7) NOT NULL,
    created_month_label VARCHAR(15) NOT NULL,

    CONSTRAINT fk_tickets_issue_type
        FOREIGN KEY (issue_type_id) REFERENCES issue_types(issue_type_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_tickets_priority
        FOREIGN KEY (priority_id) REFERENCES priorities(priority_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_tickets_team
        FOREIGN KEY (team_id) REFERENCES teams(team_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_tickets_agent
        FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_tickets_city
        FOREIGN KEY (city_id) REFERENCES cities(city_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_tickets_product
        FOREIGN KEY (product_id) REFERENCES products(product_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,

    CONSTRAINT chk_first_response_nonneg CHECK (first_response_minutes >= 0),
    CONSTRAINT chk_satisfaction_range CHECK (
        satisfaction_rating IS NULL OR (satisfaction_rating BETWEEN 1 AND 5)
    ),

    INDEX idx_tickets_created_at (created_at),
    INDEX idx_tickets_created_month (created_month),
    INDEX idx_tickets_status (status),
    INDEX idx_tickets_sla_breached (sla_breached),
    INDEX idx_tickets_agent (agent_id),
    INDEX idx_tickets_team (team_id),
    INDEX idx_tickets_priority (priority_id)
) ENGINE=InnoDB;

-- 8. Enriched View for Simplified Analyst Reporting
CREATE VIEW vw_tickets_enriched AS
SELECT
    t.ticket_id,
    t.created_at,
    t.resolved_at,
    t.created_month,
    t.created_month_label,
    t.customer_type,
    t.channel,
    tm.category_name AS category,
    it.issue_type_name AS issue_type,
    pr.priority_name AS priority,
    pr.sla_target_hours,
    pr.severity_rank,
    tm.team_name AS assigned_team,
    t.agent_id,
    c.city_name AS city,
    p.product_name AS product,
    t.first_response_minutes,
    t.resolution_hours,
    t.status,
    t.satisfaction_rating,
    t.reopened,
    t.sla_breached,
    t.is_resolved,
    t.is_reopened
FROM tickets t
JOIN issue_types it ON t.issue_type_id = it.issue_type_id
JOIN teams tm ON t.team_id = tm.team_id
JOIN priorities pr ON t.priority_id = pr.priority_id
JOIN cities c ON t.city_id = c.city_id
JOIN products p ON t.product_id = p.product_id;
