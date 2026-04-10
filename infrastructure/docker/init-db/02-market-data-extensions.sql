-- Market data extensions for Phase 2
-- Run after Phase 1 init.sql

-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- Market data schema
CREATE SCHEMA IF NOT EXISTS market_data;

-- Stock basic info table
CREATE TABLE IF NOT EXISTS market_data.stocks (
    symbol varchar(20) NOT NULL,
    exchange varchar(10) NOT NULL,
    name varchar(100) NOT NULL,
    list_date date,
    industry varchar(100),
    market_cap numeric(20, 2),
    outstanding_shares numeric(20, 2),
    created_at timestamptz DEFAULT NOW(),
    updated_at timestamptz DEFAULT NOW(),
    PRIMARY KEY (symbol, exchange)
);

-- Tick data hypertable
CREATE TABLE IF NOT EXISTS market_data.ticks (
    time timestamptz NOT NULL,
    symbol varchar(20) NOT NULL,
    exchange varchar(10) NOT NULL,
    price numeric(12, 4) NOT NULL,
    volume bigint NOT NULL,
    amount numeric(20, 4) DEFAULT 0,
    direction varchar(10) DEFAULT 'neutral',
    bid_price numeric(12, 4),
    ask_price numeric(12, 4),
    bid_volume bigint,
    ask_volume bigint
);

SELECT create_hypertable('market_data.ticks', 'time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_ticks_symbol_time ON market_data.ticks (symbol, exchange, time DESC);

-- Data quality tracking
CREATE TABLE IF NOT EXISTS market_data.data_quality (
    id SERIAL PRIMARY KEY,
    symbol varchar(20) NOT NULL,
    exchange varchar(10) NOT NULL,
    frequency varchar(10) NOT NULL,
    last_update timestamptz NOT NULL,
    next_update timestamptz,
    status varchar(20) DEFAULT 'active',
    error_count integer DEFAULT 0,
    last_error text,
    created_at timestamptz DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_quality_symbol_freq ON market_data.data_quality (symbol, exchange, frequency);

-- Trading calendar
CREATE TABLE IF NOT EXISTS market_data.trading_calendar (
    date date NOT NULL,
    exchange varchar(10) NOT NULL,
    is_trading_day boolean NOT NULL,
    is_half_day boolean DEFAULT false,
    notes varchar(200),
    PRIMARY KEY (date, exchange)
);

-- Grant permissions
GRANT ALL PRIVILEGES ON SCHEMA market_data TO quant;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA market_data TO quant;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA market_data TO quant;
