-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- Create schema for market data
CREATE SCHEMA IF NOT EXISTS market_data;

-- Create hypertable for OHLCV data
CREATE TABLE market_data.ohlcv (
    time timestamptz NOT NULL,
    symbol varchar(20) NOT NULL,
    exchange varchar(10) NOT NULL,
    open numeric(12, 4) NOT NULL,
    high numeric(12, 4) NOT NULL,
    low numeric(12, 4) NOT NULL,
    close numeric(12, 4) NOT NULL,
    volume bigint NOT NULL,
    amount numeric(20, 4) DEFAULT 0
);

SELECT create_hypertable('market_data.ohlcv', 'time');

-- Create index for common queries
CREATE INDEX idx_ohlcv_symbol_time ON market_data.ohlcv (symbol, exchange, time DESC);

-- Create table for adjusted factors
CREATE TABLE market_data.adjustment_factors (
    time timestamptz NOT NULL,
    symbol varchar(20) NOT NULL,
    exchange varchar(10) NOT NULL,
    adj_factor numeric(12, 8) NOT NULL,
    PRIMARY KEY (time, symbol, exchange)
);

-- Create basic user table
CREATE TABLE app_users (
    id SERIAL PRIMARY KEY,
    username varchar(50) UNIQUE NOT NULL,
    email varchar(100) UNIQUE NOT NULL,
    password_hash varchar(255) NOT NULL,
    created_at timestamptz DEFAULT NOW(),
    updated_at timestamptz DEFAULT NOW()
);

-- Grant permissions
GRANT ALL PRIVILEGES ON SCHEMA market_data TO quant;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA market_data TO quant;
