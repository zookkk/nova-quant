-- Agent Decision Logging Schema for MySQL
-- Converted from PostgreSQL/TimescaleDB to MySQL 8.0+
-- Note: pgvector removed - store embeddings as JSON until MySQL 8.4 vector support is stable

-- Create agent schema (database in MySQL)
CREATE DATABASE IF NOT EXISTS agent;
USE agent;

-- ============================================
-- Table: prompt_versions
-- Purpose: Version control for LLM prompt templates
-- ============================================
CREATE TABLE IF NOT EXISTS prompt_versions (
    version VARCHAR(20) PRIMARY KEY,
    system_prompt TEXT NOT NULL,
    context_template TEXT NOT NULL,
    few_shot_examples JSON NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_active TINYINT(1) DEFAULT 0,
    description TEXT,
    created_by VARCHAR(100) DEFAULT 'system'
);

-- ============================================
-- Table: market_regimes
-- Purpose: Market regime detection records
-- ============================================
CREATE TABLE IF NOT EXISTS market_regimes (
    id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    timestamp DATETIME NOT NULL,
    regime VARCHAR(30) NOT NULL,
    confidence DECIMAL(5, 4) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    evidence JSON NOT NULL,
    secondary_regime VARCHAR(30),
    prompt_version VARCHAR(20),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_prompt_version FOREIGN KEY (prompt_version) REFERENCES prompt_versions(version)
);

CREATE INDEX idx_market_regimes_symbol_time ON market_regimes(symbol, exchange, timestamp DESC);
CREATE INDEX idx_market_regimes_regime ON market_regimes(regime);

-- ============================================
-- Table: context_snapshots
-- Purpose: Compressed market context snapshots for decision-making
-- Note: embedding stored as JSON array until MySQL 8.4 vector support is stable
-- ============================================
CREATE TABLE IF NOT EXISTS context_snapshots (
    id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    timestamp DATETIME NOT NULL,
    timeframe VARCHAR(10) NOT NULL DEFAULT '1d',

    -- Compressed key metrics
    key_metrics JSON NOT NULL,

    -- Market state summary
    market_state TEXT,
    risk_state TEXT,

    -- Technical signals
    technical_signals JSON,

    -- Embedding stored as JSON (lossy but compatible)
    -- When MySQL 8.4 vector support is stable, convert to VECTOR(768)
    embedding JSON,
    embedding_quantized LONGBLOB,

    -- Data quality indicators
    data_quality_score DECIMAL(5, 4) CHECK (data_quality_score >= 0 AND data_quality_score <= 1),

    -- Metadata
    compression_ratio DECIMAL(10, 4),
    original_size_bytes INT,
    compressed_size_bytes INT,

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_context_snapshots_symbol_time ON context_snapshots(symbol, exchange, timestamp DESC);

-- ============================================
-- Table: decisions
-- Purpose: Main decision records table
-- ============================================
CREATE TABLE IF NOT EXISTS decisions (
    id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    strategy_id CHAR(36) NOT NULL,
    strategy_name VARCHAR(100) NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    timestamp DATETIME NOT NULL,

    -- Decision output
    action VARCHAR(20) NOT NULL,
    quantity INT,
    price_limit DECIMAL(12, 4),
    confidence DECIMAL(5, 4) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    stop_loss DECIMAL(12, 4),
    take_profit DECIMAL(12, 4),

    -- Reasoning
    reasoning TEXT NOT NULL,
    market_regime VARCHAR(30),
    regime_confidence DECIMAL(5, 4),

    -- Adjustments breakdown
    adjustments JSON,

    -- Contributing strategies
    contributing_strategies JSON,

    -- Execution status
    execution_status VARCHAR(20) DEFAULT 'pending',
    execution_price DECIMAL(12, 4),
    execution_timestamp DATETIME,
    execution_result JSON,

    -- Integrity and traceability
    checksum VARCHAR(64) NOT NULL,
    input_hash VARCHAR(64),
    output_hash VARCHAR(64),

    -- Metadata
    model_version VARCHAR(50) NOT NULL,
    prompt_version VARCHAR(20),
    temperature DECIMAL(5, 4) DEFAULT 0,
    seed INT DEFAULT 42,
    inference_time_ms INT,

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_decisions_prompt FOREIGN KEY (prompt_version) REFERENCES prompt_versions(version)
);

CREATE UNIQUE INDEX idx_decisions_strategy_symbol_time ON decisions(strategy_id, symbol, exchange, timestamp DESC);
CREATE INDEX idx_decisions_action ON decisions(action);
CREATE INDEX idx_decisions_confidence ON decisions(confidence DESC);
CREATE INDEX idx_decisions_regime ON decisions(market_regime);
CREATE INDEX idx_decisions_execution_status ON decisions(execution_status);
CREATE INDEX idx_decisions_high_confidence ON decisions(strategy_id, confidence DESC);

-- ============================================
-- Table: decision_events
-- Purpose: Decision event stream for real-time tracking
-- ============================================
CREATE TABLE IF NOT EXISTS decision_events (
    id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    decision_id CHAR(36) NOT NULL,
    event_type VARCHAR(30) NOT NULL,
    event_phase VARCHAR(30),
    payload JSON NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_events_decision FOREIGN KEY (decision_id) REFERENCES decisions(id) ON DELETE CASCADE
);

CREATE INDEX idx_decision_events_decision_id ON decision_events(decision_id);
CREATE INDEX idx_decision_events_type_time ON decision_events(event_type, timestamp DESC);

-- ============================================
-- Table: decision_audit_log
-- Purpose: Immutable audit log with Merkle tree verification
-- ============================================
CREATE TABLE IF NOT EXISTS decision_audit_log (
    sequence_num BIGINT AUTO_INCREMENT PRIMARY KEY,
    decision_id CHAR(36) NOT NULL,
    action VARCHAR(20) NOT NULL,
    previous_state JSON,
    new_state JSON NOT NULL,
    merkle_root VARCHAR(64),
    proof_path JSON,
    signature VARCHAR(256),
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100) DEFAULT 'system',
    CONSTRAINT fk_audit_decision FOREIGN KEY (decision_id) REFERENCES decisions(id) ON DELETE CASCADE
);

CREATE INDEX idx_audit_log_decision_id ON decision_audit_log(decision_id);
CREATE INDEX idx_audit_log_sequence ON decision_audit_log(sequence_num DESC);

-- ============================================
-- Table: decision_lineage
-- Purpose: Complete decision lineage for reproducibility
-- ============================================
CREATE TABLE IF NOT EXISTS decision_lineage (
    id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    decision_id CHAR(36) NOT NULL,
    input_features JSON NOT NULL,
    feature_hash VARCHAR(64) NOT NULL,
    model_id VARCHAR(50) NOT NULL,
    model_version VARCHAR(20) NOT NULL,
    model_config_hash VARCHAR(64),
    inference_timestamp DATETIME NOT NULL,
    inference_duration_ms INT NOT NULL,
    hardware_id VARCHAR(50),
    output_hash VARCHAR(64) NOT NULL,
    confidence_intervals JSON,
    reproduction_verified TINYINT(1) DEFAULT 0,
    reproduction_timestamp DATETIME,
    reproduction_hash_match TINYINT(1),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_lineage_decision FOREIGN KEY (decision_id) REFERENCES decisions(id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX idx_lineage_decision_id ON decision_lineage(decision_id);
CREATE INDEX idx_lineage_feature_hash ON decision_lineage(feature_hash);

-- ============================================
-- Table: consistency_metrics
-- Purpose: Decision consistency tracking and verification
-- Note: validation_stages_passed stored as JSON array (MySQL has no native array type)
-- ============================================
CREATE TABLE IF NOT EXISTS consistency_metrics (
    id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    decision_id CHAR(36) NOT NULL,
    consensus_score DECIMAL(5, 4) CHECK (consensus_score >= 0 AND consensus_score <= 1),
    reproducibility_hash VARCHAR(64),
    validation_stages_passed JSON,
    is_reproducible TINYINT(1) DEFAULT 0,
    reproduction_attempts INT DEFAULT 0,
    last_verification_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_consistency_decision FOREIGN KEY (decision_id) REFERENCES decisions(id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX idx_consistency_decision_id ON consistency_metrics(decision_id);
CREATE INDEX idx_consistency_score ON consistency_metrics(consensus_score DESC);

-- ============================================
-- Summary Tables (replacing PostgreSQL materialized views)
-- ============================================

-- Decision statistics by strategy and symbol
CREATE TABLE IF NOT EXISTS mv_strategy_decision_stats (
    strategy_id CHAR(36) NOT NULL,
    strategy_name VARCHAR(100) NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    decision_date DATE NOT NULL,
    market_regime VARCHAR(30),
    action VARCHAR(20) NOT NULL,
    decision_count INT NOT NULL,
    avg_confidence DECIMAL(5, 4),
    min_confidence DECIMAL(5, 4),
    max_confidence DECIMAL(5, 4),
    buy_count INT DEFAULT 0,
    sell_count INT DEFAULT 0,
    hold_count INT DEFAULT 0,
    completed_count INT DEFAULT 0,
    PRIMARY KEY (strategy_id, symbol, decision_date, market_regime)
);

-- Decision metrics by hour (for real-time monitoring)
CREATE TABLE IF NOT EXISTS mv_decision_metrics_hourly (
    hour DATETIME NOT NULL,
    strategy_id CHAR(36) NOT NULL,
    total_decisions INT NOT NULL,
    high_confidence_count INT DEFAULT 0,
    low_confidence_count INT DEFAULT 0,
    avg_confidence DECIMAL(5, 4),
    avg_inference_time DECIMAL(10, 2),
    buy_ratio DECIMAL(5, 4),
    unique_symbols INT,
    PRIMARY KEY (hour, strategy_id)
);

-- ============================================
-- Triggers
-- ============================================

DELIMITER //

-- Trigger to update updated_at timestamp on decisions
CREATE TRIGGER update_decisions_updated_at
BEFORE UPDATE ON decisions
FOR EACH ROW
BEGIN
    SET NEW.updated_at = NOW();
END//

DELIMITER ;

-- ============================================
-- Stored Procedures (replacing PostgreSQL functions)
-- ============================================

DELIMITER //

-- Procedure to verify decision integrity
CREATE PROCEDURE verify_decision_integrity(
    IN p_decision_id CHAR(36),
    IN p_input_features JSON,
    IN p_output_data JSON,
    OUT result BOOLEAN
)
BEGIN
    DECLARE v_input_hash VARCHAR(64);
    DECLARE v_output_hash VARCHAR(64);
    DECLARE v_stored_input_hash VARCHAR(64);
    DECLARE v_stored_output_hash VARCHAR(64);

    -- Calculate hashes
    SET v_input_hash = SHA2(p_input_features, 256);
    SET v_output_hash = SHA2(p_output_data, 256);

    -- Retrieve stored hashes
    SELECT dl.feature_hash, d.output_hash
    INTO v_stored_input_hash, v_stored_output_hash
    FROM decision_lineage dl
    JOIN decisions d ON d.id = dl.decision_id
    WHERE dl.decision_id = p_decision_id;

    -- Verify
    SET result = (v_input_hash = v_stored_input_hash AND v_output_hash = v_stored_output_hash);
END//

DELIMITER ;

-- ============================================
-- Event to refresh summary tables
-- ============================================

DELIMITER //

CREATE EVENT IF NOT EXISTS refresh_decision_stats
ON SCHEDULE EVERY 1 HOUR
STARTS '2024-01-01 00:00:00'
DO
BEGIN
    -- Refresh strategy decision stats
    TRUNCATE TABLE mv_strategy_decision_stats;

    INSERT INTO mv_strategy_decision_stats
    SELECT
        strategy_id,
        strategy_name,
        symbol,
        exchange,
        DATE(timestamp) as decision_date,
        market_regime,
        action,
        COUNT(*) as decision_count,
        AVG(confidence) as avg_confidence,
        MIN(confidence) as min_confidence,
        MAX(confidence) as max_confidence,
        COUNT(CASE WHEN action = 'buy' THEN 1 END) as buy_count,
        COUNT(CASE WHEN action = 'sell' THEN 1 END) as sell_count,
        COUNT(CASE WHEN action = 'hold' THEN 1 END) as hold_count,
        COUNT(CASE WHEN execution_status = 'completed' THEN 1 END) as completed_count
    FROM decisions
    GROUP BY strategy_id, strategy_name, symbol, exchange, DATE(timestamp), market_regime, action;

    -- Refresh hourly metrics
    TRUNCATE TABLE mv_decision_metrics_hourly;

    INSERT INTO mv_decision_metrics_hourly
    SELECT
        DATE_FORMAT(timestamp, '%Y-%m-%d %H:00:00') as hour,
        strategy_id,
        COUNT(*) as total_decisions,
        COUNT(CASE WHEN confidence > 0.9 THEN 1 END) as high_confidence_count,
        COUNT(CASE WHEN confidence < 0.5 THEN 1 END) as low_confidence_count,
        AVG(confidence) as avg_confidence,
        AVG(inference_time_ms) as avg_inference_time,
        COUNT(CASE WHEN action = 'buy' THEN 1 END) / COUNT(*) as buy_ratio,
        COUNT(DISTINCT symbol) as unique_symbols
    FROM decisions
    WHERE timestamp > DATE_SUB(NOW(), INTERVAL 24 HOUR)
    GROUP BY DATE_FORMAT(timestamp, '%Y-%m-%d %H:00:00'), strategy_id;
END//

DELIMITER ;

-- ============================================
-- Insert default prompt version
-- ============================================
INSERT IGNORE INTO prompt_versions (version, system_prompt, context_template, few_shot_examples, is_active, description)
VALUES (
    'v1.0',
    '你是一个专业的A股量化交易决策引擎。你的任务是基于提供的市场数据、技术指标、持仓状态和风险指标，做出确定性的交易决策。',
    '## 市场数据（{symbol}）',
    '[]',
    1,
    'Initial prompt version for AI Agent decision logging system'
);
