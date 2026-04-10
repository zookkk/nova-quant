from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any

from sqlalchemy import Column, String, Numeric, BigInteger, DateTime, Boolean, Text, Integer, Float, JSON
from sqlalchemy.dialects.postgresql import TIMESTAMP

from ...apps.api.src.database import Base


class BacktestRun(Base):
    __tablename__ = "backtest_runs"
    __table_args__ = {"schema": "market_data"}

    id = Column(String(36), primary_key=True)
    strategy_name = Column(String(100), nullable=False)
    strategy_code = Column(Text, nullable=False)
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    initial_capital = Column(Numeric(20, 2), nullable=False)

    # Parameters
    params = Column(JSON, default=dict)

    # Results
    final_equity = Column(Numeric(20, 2))
    total_return = Column(Float)
    max_drawdown = Column(Float)
    sharpe_ratio = Column(Float)
    total_trades = Column(Integer)
    equity_curve = Column(JSON)
    trades = Column(JSON)

    # Status
    status = Column(String(20), default="pending")  # pending, running, completed, failed
    error_message = Column(Text)

    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class BacktestParamOptimization(Base):
    __tablename__ = "backtest_param_optimization"
    __table_args__ = {"schema": "market_data"}

    id = Column(String(36), primary_key=True)
    strategy_name = Column(String(100), nullable=False)
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    initial_capital = Column(Numeric(20, 2), nullable=False)

    # Parameter grid
    param_grid = Column(JSON, nullable=False)

    # Best result
    best_params = Column(JSON)
    best_return = Column(Float)
    best_sharpe = Column(Float)
    best_max_drawdown = Column(Float)

    # All results
    results = Column(JSON)

    status = Column(String(20), default="pending")
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
