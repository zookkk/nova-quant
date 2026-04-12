-- Market Data Schema for MySQL
-- Converted from PostgreSQL/TimescaleDB to MySQL 8.0+
-- Combines init.sql and 02-market-data-extensions.sql

-- Create market_data schema (database in MySQL)
CREATE DATABASE IF NOT EXISTS market_data;
USE market_data;

-- ============================================
-- OHLCV Table with Range Partitioning
-- Replaces TimescaleDB hypertable
-- ============================================
CREATE TABLE ohlcv (
    time DATETIME(6) NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    open DECIMAL(12, 4) NOT NULL,
    high DECIMAL(12, 4) NOT NULL,
    low DECIMAL(12, 4) NOT NULL,
    close DECIMAL(12, 4) NOT NULL,
    volume BIGINT NOT NULL,
    amount DECIMAL(20, 4) DEFAULT 0,
    PRIMARY KEY (time, symbol, exchange)
)
PARTITION BY RANGE (YEAR(time) * 100 + MONTH(time)) (
    PARTITION p202401 VALUES LESS THAN (202402),
    PARTITION p202402 VALUES LESS THAN (202403),
    PARTITION p202403 VALUES LESS THAN (202404),
    PARTITION p202404 VALUES LESS THAN (202405),
    PARTITION p202405 VALUES LESS THAN (202406),
    PARTITION p202406 VALUES LESS THAN (202407),
    PARTITION p202407 VALUES LESS THAN (202408),
    PARTITION p202408 VALUES LESS THAN (202409),
    PARTITION p202409 VALUES LESS THAN (202410),
    PARTITION p202410 VALUES LESS THAN (202411),
    PARTITION p202411 VALUES LESS THAN (202412),
    PARTITION p202412 VALUES LESS THAN (202501),
    PARTITION p_future VALUES LESS THAN MAXVALUE
);

-- Index for common queries
CREATE INDEX idx_ohlcv_symbol_time ON ohlcv(symbol, exchange, time DESC);

-- ============================================
-- Tick Data Table with Range Partitioning
-- Replaces TimescaleDB hypertable
-- ============================================
CREATE TABLE ticks (
    time DATETIME(6) NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    price DECIMAL(12, 4) NOT NULL,
    volume BIGINT NOT NULL,
    amount DECIMAL(20, 4) DEFAULT 0,
    direction VARCHAR(10) DEFAULT 'neutral',
    bid_price DECIMAL(12, 4),
    ask_price DECIMAL(12, 4),
    bid_volume BIGINT,
    ask_volume BIGINT,
    PRIMARY KEY (time, symbol, exchange)
)
PARTITION BY RANGE (YEAR(time) * 100 + MONTH(time)) (
    PARTITION pt202401 VALUES LESS THAN (202402),
    PARTITION pt202402 VALUES LESS THAN (202403),
    PARTITION pt202403 VALUES LESS THAN (202404),
    PARTITION pt202404 VALUES LESS THAN (202405),
    PARTITION pt202405 VALUES LESS THAN (202406),
    PARTITION pt202406 VALUES LESS THAN (202407),
    PARTITION pt202407 VALUES LESS THAN (202408),
    PARTITION pt202408 VALUES LESS THAN (202409),
    PARTITION pt202409 VALUES LESS THAN (202410),
    PARTITION pt202410 VALUES LESS THAN (202411),
    PARTITION pt202411 VALUES LESS THAN (202412),
    PARTITION pt202412 VALUES LESS THAN (202501),
    PARTITION pt_future VALUES LESS THAN MAXVALUE
);

CREATE INDEX idx_ticks_symbol_time ON ticks(symbol, exchange, time DESC);

-- ============================================
-- Adjustment Factors Table
-- ============================================
CREATE TABLE adjustment_factors (
    time DATETIME(6) NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    adj_factor DECIMAL(12, 8) NOT NULL,
    PRIMARY KEY (time, symbol, exchange)
);

-- ============================================
-- Stock Basic Info Table
-- ============================================
CREATE TABLE stocks (
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    name VARCHAR(100) NOT NULL,
    list_date DATE,
    industry VARCHAR(100),
    market_cap DECIMAL(20, 2),
    outstanding_shares DECIMAL(20, 2),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (symbol, exchange)
);

-- ============================================
-- Data Quality Tracking Table
-- ============================================
CREATE TABLE data_quality (
    id INT AUTO_INCREMENT PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    frequency VARCHAR(10) NOT NULL,
    last_update DATETIME NOT NULL,
    next_update DATETIME,
    status VARCHAR(20) DEFAULT 'active',
    error_count INT DEFAULT 0,
    last_error TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY idx_quality_symbol_freq (symbol, exchange, frequency)
);

-- ============================================
-- Trading Calendar Table
-- ============================================
CREATE TABLE trading_calendar (
    date DATE NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    is_trading_day TINYINT(1) NOT NULL COMMENT '1=trading day, 0=non-trading day',
    is_half_day TINYINT(1) DEFAULT 0,
    notes VARCHAR(200),
    PRIMARY KEY (date, exchange)
);

-- ============================================
-- Basic User Table
-- ============================================
CREATE TABLE app_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ============================================
-- Event to auto-create monthly partitions
-- Run this periodically to add new partitions
-- ============================================
DELIMITER //

CREATE EVENT IF NOT EXISTS add_monthly_partitions
ON SCHEDULE EVERY 1 MONTH
STARTS '2024-12-01 00:00:00'
DO
BEGIN
    DECLARE next_year_month INT;
    DECLARE partition_name VARCHAR(20);

    -- Calculate next month's partition
    SET next_year_month = YEAR(CURRENT_DATE + INTERVAL 1 MONTH) * 100 + MONTH(CURRENT_DATE + INTERVAL 1 MONTH);
    SET partition_name = CONCAT('p', next_year_month);

    -- Add partition to ohlcv table if it doesn't exist
    SET @sql = CONCAT(
        'ALTER TABLE ohlcv REORGANIZE PARTITION p_future INTO (',
        'PARTITION ', partition_name, ' VALUES LESS THAN (', next_year_month, '),',
        'PARTITION p_future VALUES LESS THAN MAXVALUE)'
    );
    PREPARE stmt FROM @sql;
    EXECUTE stmt;
    DEALLOCATE PREPARE stmt;

    -- Add partition to ticks table if it doesn't exist
    SET @sql = CONCAT(
        'ALTER TABLE ticks REORGANIZE PARTITION pt_future INTO (',
        'PARTITION pt', next_year_month, ' VALUES LESS THAN (', next_year_month, '),',
        'PARTITION pt_future VALUES LESS THAN MAXVALUE)'
    );
    PREPARE stmt FROM @sql;
    EXECUTE stmt;
    DEALLOCATE PREPARE stmt;
END//

DELIMITER ;
