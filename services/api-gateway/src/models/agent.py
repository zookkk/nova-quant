from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any

from sqlalchemy import (
    Column, String, Integer, BigInteger, Numeric, Boolean, Text,
    DateTime, Float, ForeignKey, UniqueConstraint, CheckConstraint, func
)
from sqlalchemy.orm import relationship

from ..database import Base


class PromptVersion(Base):
    """LLM prompt template version control"""
    __tablename__ = "prompt_versions"
    __table_args__ = {"schema": "agent"}

    version = Column(String(20), primary_key=True)
    system_prompt = Column(Text, nullable=False)
    context_template = Column(Text, nullable=False)
    few_shot_examples = Column(Text, nullable=False, default="[]")  # JSON stored as text
    created_at = Column(DateTime, default=func.now)
    is_active = Column(Boolean, default=False)
    description = Column(Text)
    created_by = Column(String(100), default="system")


class MarketRegime(Base):
    """Market regime detection records"""
    __tablename__ = "market_regimes"
    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="check_confidence_range"),
        {"schema": "agent"}
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    regime = Column(String(30), nullable=False)
    confidence = Column(Float, nullable=False)
    evidence = Column(Text, nullable=False)  # JSON stored as text
    secondary_regime = Column(String(30))
    prompt_version = Column(String(20), ForeignKey("agent.prompt_versions.version"))
    created_at = Column(DateTime, default=func.now)


class ContextSnapshot(Base):
    """Compressed market context snapshots for decision-making"""
    __tablename__ = "context_snapshots"
    __table_args__ = (
        CheckConstraint("data_quality_score >= 0 AND data_quality_score <= 1",
                       name="check_data_quality_range"),
        {"schema": "agent"}
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    timeframe = Column(String(10), nullable=False, default="1d")
    key_metrics = Column(Text, nullable=False)  # JSON stored as text
    market_state = Column(Text)
    risk_state = Column(Text)
    technical_signals = Column(Text)  # JSON stored as text
    embedding = Column(Text)  # Vector stored as JSON text
    embedding_quantized = Column(Text)
    data_quality_score = Column(Float)
    compression_ratio = Column(Float)
    original_size_bytes = Column(Integer)
    compressed_size_bytes = Column(Integer)
    created_at = Column(DateTime, default=func.now)


class Decision(Base):
    """Main decision records table"""
    __tablename__ = "decisions"
    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="check_confidence_range"),
        UniqueConstraint("strategy_id", "symbol", "exchange", "timestamp",
                        name="uq_decision_strategy_symbol_time"),
        {"schema": "agent"}
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    strategy_id = Column(String(36), nullable=False)
    strategy_name = Column(String(100), nullable=False)
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    action = Column(String(20), nullable=False)
    quantity = Column(Integer)
    price_limit = Column(Numeric(12, 4))
    confidence = Column(Float, nullable=False)
    stop_loss = Column(Numeric(12, 4))
    take_profit = Column(Numeric(12, 4))
    reasoning = Column(Text, nullable=False)
    market_regime = Column(String(30))
    regime_confidence = Column(Float)
    adjustments = Column(Text)  # JSON stored as text
    contributing_strategies = Column(Text)  # JSON stored as text
    execution_status = Column(String(20), default="pending")
    execution_price = Column(Numeric(12, 4))
    execution_timestamp = Column(DateTime)
    execution_result = Column(Text)  # JSON stored as text
    checksum = Column(String(64), nullable=False)
    input_hash = Column(String(64))
    output_hash = Column(String(64))
    model_version = Column(String(50), nullable=False)
    prompt_version = Column(String(20), ForeignKey("agent.prompt_versions.version"))
    temperature = Column(Float, default=0)
    seed = Column(Integer, default=42)
    inference_time_ms = Column(Integer)
    created_at = Column(DateTime, default=func.now)
    updated_at = Column(DateTime, default=func.now, onupdate=func.now)

    events = relationship("DecisionEvent", back_populates="decision", cascade="all, delete-orphan")
    audit_logs = relationship("DecisionAuditLog", back_populates="decision", cascade="all, delete-orphan")
    lineage = relationship("DecisionLineage", back_populates="decision", uselist=False,
                          cascade="all, delete-orphan")
    consistency = relationship("ConsistencyMetric", back_populates="decision", uselist=False,
                              cascade="all, delete-orphan")


class DecisionEvent(Base):
    """Decision event stream for real-time tracking"""
    __tablename__ = "decision_events"
    __table_args__ = {"schema": "agent"}

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    decision_id = Column(String(36), ForeignKey("agent.decisions.id", ondelete="CASCADE"),
                        nullable=False)
    event_type = Column(String(30), nullable=False)
    event_phase = Column(String(30))
    payload = Column(Text, nullable=False)  # JSON stored as text
    timestamp = Column(DateTime, default=func.now)

    decision = relationship("Decision", back_populates="events")


class DecisionAuditLog(Base):
    """Immutable audit log with Merkle tree verification"""
    __tablename__ = "decision_audit_log"
    __table_args__ = {"schema": "agent"}

    sequence_num = Column(BigInteger, primary_key=True, autoincrement=True)
    decision_id = Column(String(36), ForeignKey("agent.decisions.id", ondelete="CASCADE"),
                        nullable=False)
    action = Column(String(20), nullable=False)
    previous_state = Column(Text)  # JSON stored as text
    new_state = Column(Text, nullable=False)  # JSON stored as text
    merkle_root = Column(String(64))
    proof_path = Column(Text)  # JSON stored as text
    signature = Column(String(256))
    timestamp = Column(DateTime, default=func.now)
    created_by = Column(String(100), default="system")

    decision = relationship("Decision", back_populates="audit_logs")


class DecisionLineage(Base):
    """Complete decision lineage for reproducibility"""
    __tablename__ = "decision_lineage"
    __table_args__ = (
        UniqueConstraint("decision_id", name="uq_lineage_decision"),
        {"schema": "agent"}
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    decision_id = Column(String(36), ForeignKey("agent.decisions.id", ondelete="CASCADE"),
                        nullable=False)
    input_features = Column(Text, nullable=False)  # JSON stored as text
    feature_hash = Column(String(64), nullable=False)
    model_id = Column(String(50), nullable=False)
    model_version = Column(String(20), nullable=False)
    model_config_hash = Column(String(64))
    inference_timestamp = Column(DateTime, nullable=False)
    inference_duration_ms = Column(Integer, nullable=False)
    hardware_id = Column(String(50))
    output_hash = Column(String(64), nullable=False)
    confidence_intervals = Column(Text)  # JSON stored as text
    reproduction_verified = Column(Boolean, default=False)
    reproduction_timestamp = Column(DateTime)
    reproduction_hash_match = Column(Boolean)
    created_at = Column(DateTime, default=func.now)

    decision = relationship("Decision", back_populates="lineage")


class ConsistencyMetric(Base):
    """Decision consistency tracking and verification"""
    __tablename__ = "consistency_metrics"
    __table_args__ = (
        CheckConstraint("consensus_score >= 0 AND consensus_score <= 1",
                       name="check_consensus_score_range"),
        UniqueConstraint("decision_id", name="uq_consistency_decision"),
        {"schema": "agent"}
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    decision_id = Column(String(36), ForeignKey("agent.decisions.id", ondelete="CASCADE"),
                        nullable=False)
    consensus_score = Column(Float)
    reproducibility_hash = Column(String(64))
    validation_stages_passed = Column(Text)  # JSON stored as text
    is_reproducible = Column(Boolean, default=False)
    reproduction_attempts = Column(Integer, default=0)
    last_verification_at = Column(DateTime)
    created_at = Column(DateTime, default=func.now)

    decision = relationship("Decision", back_populates="consistency")
