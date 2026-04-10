-- Phase 9: AI Agent Decision Logging System
-- Database migration for pgvector extension and decision tables

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create schema for agent decisions
CREATE SCHEMA IF NOT EXISTS agent;

-- Grant permissions
GRANT ALL PRIVILEGES ON SCHEMA agent TO quant;

-- ============================================
-- Table: agent.prompt_versions
-- Purpose: Version control for LLM prompt templates
-- ============================================
CREATE TABLE IF NOT EXISTS agent.prompt_versions (
    version VARCHAR(20) PRIMARY KEY,
    system_prompt TEXT NOT NULL,
    context_template TEXT NOT NULL,
    few_shot_examples JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    is_active BOOLEAN DEFAULT FALSE,
    description TEXT,
    created_by VARCHAR(100) DEFAULT 'system'
);

-- ============================================
-- Table: agent.market_regimes
-- Purpose: Market regime detection records
-- ============================================
CREATE TABLE IF NOT EXISTS agent.market_regimes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    regime VARCHAR(30) NOT NULL,  -- trending_up, trending_down, ranging, high_volatility, low_volatility, transitioning
    confidence FLOAT NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    evidence JSONB NOT NULL,  -- Technical indicator values supporting the regime classification
    secondary_regime VARCHAR(30),  -- For transitioning states
    prompt_version VARCHAR(20) REFERENCES agent.prompt_versions(version),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_market_regimes_symbol_time ON agent.market_regimes (symbol, exchange, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_market_regimes_regime ON agent.market_regimes (regime);

-- ============================================
-- Table: agent.context_snapshots
-- Purpose: Compressed market context snapshots for decision-making
-- ============================================
CREATE TABLE IF NOT EXISTS agent.context_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    timeframe VARCHAR(10) NOT NULL DEFAULT '1d',

    -- Compressed key metrics (extracted from raw data)
    key_metrics JSONB NOT NULL,  -- {price, change_pct, volume, ma_20, ma_50, rsi_14, macd, atr_14, ...}

    -- Market state summary
    market_state TEXT,  -- Human-readable market state description
    risk_state TEXT,    -- Risk assessment summary

    -- Technical signals
    technical_signals JSONB,  -- {trend: 'up', momentum: 'strong', volatility: 'low', ...}

    -- Embedding for semantic search
    embedding VECTOR(768),  -- text-embedding-3-small dimensions
    embedding_quantized BYTEA,  -- int8 quantized version for storage efficiency

    -- Data quality indicators
    data_quality_score FLOAT CHECK (data_quality_score >= 0 AND data_quality_score <= 1),

    -- Metadata
    compression_ratio FLOAT,
    original_size_bytes INTEGER,
    compressed_size_bytes INTEGER,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_context_snapshots_symbol_time ON agent.context_snapshots (symbol, exchange, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_context_snapshots_embedding ON agent.context_snapshots USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 200);

-- ============================================
-- Table: agent.decisions
-- Purpose: Main decision records table
-- ============================================
CREATE TABLE IF NOT EXISTS agent.decisions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    strategy_id UUID NOT NULL,
    strategy_name VARCHAR(100) NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,

    -- Decision output
    action VARCHAR(20) NOT NULL,  -- buy, sell, hold
    quantity INTEGER,  -- Must be multiple of 100 for A-shares
    price_limit NUMERIC(12, 4),
    confidence FLOAT NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    stop_loss NUMERIC(12, 4),
    take_profit NUMERIC(12, 4),

    -- Reasoning
    reasoning TEXT NOT NULL,  -- Full decision reasoning (markdown)
    market_regime VARCHAR(30),
    regime_confidence FLOAT,

    -- Adjustments breakdown
    adjustments JSONB,  -- {regime: 1.2, volatility: 0.85, data_quality: 0.9, signal_strength: 1.1, llm_assessment: 1.0}

    -- Contributing strategies (for ensemble decisions)
    contributing_strategies JSONB,  -- [{name, action, confidence, weight}, ...]

    -- Execution status
    execution_status VARCHAR(20) DEFAULT 'pending',  -- pending, executing, completed, rejected, failed
    execution_price NUMERIC(12, 4),
    execution_timestamp TIMESTAMPTZ,
    execution_result JSONB,  -- {pnl, slippage, ...}

    -- Integrity and traceability
    checksum VARCHAR(64) NOT NULL,  -- SHA256 hash of decision data for integrity verification
    input_hash VARCHAR(64),  -- Hash of input features
    output_hash VARCHAR(64),  -- Hash of output for reproducibility verification

    -- Metadata
    model_version VARCHAR(50) NOT NULL,
    prompt_version VARCHAR(20) REFERENCES agent.prompt_versions(version),
    temperature FLOAT DEFAULT 0,
    seed INTEGER DEFAULT 42,
    inference_time_ms INTEGER,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_decisions_strategy_symbol_time ON agent.decisions (strategy_id, symbol, exchange, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_decisions_action ON agent.decisions (action);
CREATE INDEX IF NOT EXISTS idx_decisions_confidence ON agent.decisions (confidence DESC);
CREATE INDEX IF NOT EXISTS idx_decisions_regime ON agent.decisions (market_regime);
CREATE INDEX IF NOT EXISTS idx_decisions_execution_status ON agent.decisions (execution_status);

-- High confidence decisions index for quick filtering
CREATE INDEX IF NOT EXISTS idx_decisions_high_confidence ON agent.decisions (strategy_id, confidence DESC) WHERE confidence > 0.8;

-- ============================================
-- Table: agent.decision_events
-- Purpose: Decision event stream for real-time tracking
-- ============================================
CREATE TABLE IF NOT EXISTS agent.decision_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    decision_id UUID NOT NULL REFERENCES agent.decisions(id) ON DELETE CASCADE,
    event_type VARCHAR(30) NOT NULL,  -- context_collected, analyzing, decided, executing, completed, rejected, failed
    event_phase VARCHAR(30),  -- context_collecting, analyzing, decided, executing
    payload JSONB NOT NULL,
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_decision_events_decision_id ON agent.decision_events (decision_id);
CREATE INDEX IF NOT EXISTS idx_decision_events_type_time ON agent.decision_events (event_type, timestamp DESC);

-- ============================================
-- Table: agent.decision_audit_log
-- Purpose: Immutable audit log with Merkle tree verification
-- ============================================
CREATE TABLE IF NOT EXISTS agent.decision_audit_log (
    sequence_num BIGSERIAL PRIMARY KEY,
    decision_id UUID NOT NULL REFERENCES agent.decisions(id) ON DELETE CASCADE,
    action VARCHAR(20) NOT NULL,  -- created, updated, executed, verified, failed
    previous_state JSONB,
    new_state JSONB NOT NULL,
    merkle_root VARCHAR(64),  -- Merkle tree root hash
    proof_path JSONB,  -- Merkle proof path for verification
    signature VARCHAR(256),  -- Cryptographic signature
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(100) DEFAULT 'system'
);

CREATE INDEX IF NOT EXISTS idx_audit_log_decision_id ON agent.decision_audit_log (decision_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_sequence ON agent.decision_audit_log (sequence_num DESC);

-- ============================================
-- Table: agent.decision_lineage
-- Purpose: Complete decision lineage for reproducibility
-- ============================================
CREATE TABLE IF NOT EXISTS agent.decision_lineage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    decision_id UUID NOT NULL REFERENCES agent.decisions(id) ON DELETE CASCADE,

    -- Input traceability
    input_features JSONB NOT NULL,  -- Raw features used for decision
    feature_hash VARCHAR(64) NOT NULL,  -- SHA256 hash of input features

    -- Model traceability
    model_id VARCHAR(50) NOT NULL,
    model_version VARCHAR(20) NOT NULL,
    model_config_hash VARCHAR(64),  -- Hash of model configuration

    -- Inference traceability
    inference_timestamp TIMESTAMPTZ NOT NULL,
    inference_duration_ms INTEGER NOT NULL,
    hardware_id VARCHAR(50),  -- GPU/CPU identifier

    -- Output verification
    output_hash VARCHAR(64) NOT NULL,  -- Hash of decision output
    confidence_intervals JSONB,  -- Uncertainty quantification

    -- Reproduction verification
    reproduction_verified BOOLEAN DEFAULT FALSE,
    reproduction_timestamp TIMESTAMPTZ,
    reproduction_hash_match BOOLEAN,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_lineage_decision_id ON agent.decision_lineage (decision_id);
CREATE INDEX IF NOT EXISTS idx_lineage_feature_hash ON agent.decision_lineage (feature_hash);

-- ============================================
-- Table: agent.consistency_metrics
-- Purpose: Decision consistency tracking and verification
-- ============================================
CREATE TABLE IF NOT EXISTS agent.consistency_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    decision_id UUID NOT NULL REFERENCES agent.decisions(id) ON DELETE CASCADE,
    consensus_score FLOAT CHECK (consensus_score >= 0 AND consensus_score <= 1),
    reproducibility_hash VARCHAR(64),
    validation_stages_passed INTEGER[],  -- [1, 2, 3, 4] for schema, rules, confidence, consensus
    is_reproducible BOOLEAN DEFAULT FALSE,
    reproduction_attempts INTEGER DEFAULT 0,
    last_verification_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_consistency_decision_id ON agent.consistency_metrics (decision_id);
CREATE INDEX IF NOT EXISTS idx_consistency_score ON agent.consistency_metrics (consensus_score DESC);

-- ============================================
-- TimescaleDB compression for decision data
-- ============================================
-- Note: Hypertables are useful for time-series queries but decisions are more
-- query-intensive by strategy_id + symbol. Using regular tables with proper
-- indexes for now. Can convert to hypertables if time-based queries dominate.

-- ============================================
-- Materialized views for common aggregations
-- ============================================

-- Decision statistics by strategy and symbol
CREATE MATERIALIZED VIEW IF NOT EXISTS agent.mv_strategy_decision_stats AS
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
FROM agent.decisions
GROUP BY strategy_id, strategy_name, symbol, exchange, DATE(timestamp), market_regime;

CREATE UNIQUE INDEX IF NOT EXISTS ON agent.mv_strategy_decision_stats (strategy_id, symbol, decision_date, market_regime);

-- Decision metrics by hour (for real-time monitoring)
CREATE MATERIALIZED VIEW IF NOT EXISTS agent.mv_decision_metrics_hourly AS
SELECT
    DATE_TRUNC('hour', timestamp) as hour,
    strategy_id,
    COUNT(*) as total_decisions,
    COUNT(CASE WHEN confidence > 0.9 THEN 1 END) as high_confidence_count,
    COUNT(CASE WHEN confidence < 0.5 THEN 1 END) as low_confidence_count,
    AVG(confidence) as avg_confidence,
    AVG(inference_time_ms) as avg_inference_time,
    COUNT(CASE WHEN action = 'buy' THEN 1 END) as buy_ratio,
    COUNT(DISTINCT symbol) as unique_symbols
FROM agent.decisions
WHERE timestamp > NOW() - INTERVAL '24 hours'
GROUP BY DATE_TRUNC('hour', timestamp), strategy_id;

CREATE UNIQUE INDEX IF NOT EXISTS ON agent.mv_decision_metrics_hourly (hour, strategy_id);

-- ============================================
-- Functions
-- ============================================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION agent.update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Trigger for decisions table
DROP TRIGGER IF EXISTS update_decisions_updated_at ON agent.decisions;
CREATE TRIGGER update_decisions_updated_at
    BEFORE UPDATE ON agent.decisions
    FOR EACH ROW
    EXECUTE FUNCTION agent.update_updated_at_column();

-- Function to verify decision integrity
CREATE OR REPLACE FUNCTION agent.verify_decision_integrity(
    p_decision_id UUID,
    p_input_features JSONB,
    p_output_data JSONB
) RETURNS BOOLEAN AS $$
DECLARE
    v_input_hash VARCHAR(64);
    v_output_hash VARCHAR(64);
    v_stored_input_hash VARCHAR(64);
    v_stored_output_hash VARCHAR(64);
BEGIN
    -- Calculate hashes
    v_input_hash := encode(sha256(p_input_features::text::bytea), 'hex');
    v_output_hash := encode(sha256(p_output_data::text::bytea), 'hex');

    -- Retrieve stored hashes
    SELECT dl.feature_hash, d.output_hash
    INTO v_stored_input_hash, v_stored_output_hash
    FROM agent.decision_lineage dl
    JOIN agent.decisions d ON d.id = dl.decision_id
    WHERE dl.decision_id = p_decision_id;

    -- Verify
    RETURN v_input_hash = v_stored_input_hash AND v_output_hash = v_stored_output_hash;
END;
$$ LANGUAGE plpgsql;

-- Function to find similar historical decisions
CREATE OR REPLACE FUNCTION agent.find_similar_decisions(
    p_embedding VECTOR(768),
    p_symbol VARCHAR(20),
    p_limit INTEGER DEFAULT 10
) RETURNS SETOF agent.decisions AS $$
BEGIN
    RETURN QUERY
    SELECT d.*
    FROM agent.decisions d
    JOIN agent.context_snapshots cs ON cs.id = (
        SELECT id FROM agent.context_snapshots
        WHERE decision_id = d.id
        ORDER BY embedding <-> p_embedding
        LIMIT 1
    )
    WHERE d.symbol = p_symbol
      AND d.id != (SELECT id FROM agent.context_snapshots WHERE embedding = p_embedding LIMIT 1)
    ORDER BY cs.embedding <-> p_embedding
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

-- ============================================
-- Insert default prompt version
-- ============================================
INSERT INTO agent.prompt_versions (version, system_prompt, context_template, few_shot_examples, is_active, description)
VALUES (
    'v1.0',
    '你是一个专业的A股量化交易决策引擎。你的任务是基于提供的市场数据、技术指标、持仓状态和风险指标，做出确定性的交易决策。

重要原则：
1. 所有结论必须基于提供的事实数据，不得臆测
2. 输出必须严格遵循JSON Schema格式
3. 置信度必须基于可量化的因素计算
4. 如果数据不足或矛盾，选择"hold"并说明原因
5. 遵守A股交易规则：T+1、涨跌停限制、100股整数倍',
    '## 市场数据（{symbol}）
- 当前价格：{current_price}
- 涨跌幅：{change_pct}%
- 成交量：{volume}
- 时间：{timestamp}

## 技术指标
{technical_indicators}

## 持仓状态
{position_state}

## 风险指标
{risk_metrics}

## 历史相似场景（{similar_count}个）
{historical_similar}

## 决策要求
- 温度：0（确定性）
- 模型版本：{model_version}
- 提示版本：{prompt_version}',
    '[]'::jsonb,
    TRUE,
    'Initial prompt version for AI Agent decision logging system'
) ON CONFLICT (version) DO NOTHING;

-- ============================================
-- Final grants
-- ============================================
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA agent TO quant;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA agent TO quant;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA agent TO quant;
