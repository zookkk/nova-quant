from datetime import datetime
from decimal import Decimal
from typing import Optional
from enum import Enum

from sqlalchemy import Column, String, Numeric, BigInteger, DateTime, Boolean, Text, Integer, Float
from sqlalchemy.dialects.postgresql import TIMESTAMP

from ...apps.api.src.database import Base


class OrderStatus(str, Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIAL_FILLED = "partial_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    LIMIT = "limit"
    MARKET = "market"


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = {"schema": "market_data"}

    id = Column(String(36), primary_key=True)
    strategy_id = Column(String(36))
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    side = Column(String(10), nullable=False)  # buy, sell
    order_type = Column(String(10), nullable=False)  # limit, market
    quantity = Column(Numeric(20, 4), nullable=False)
    price = Column(Numeric(12, 4))
    status = Column(String(20), default="pending")
    filled_quantity = Column(Numeric(20, 4), default=0)
    average_price = Column(Numeric(12, 4))
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    error_message = Column(Text)


class Trade(Base):
    __tablename__ = "trades"
    __table_args__ = {"schema": "market_data"}

    id = Column(String(36), primary_key=True)
    order_id = Column(String(36), nullable=False, index=True)
    strategy_id = Column(String(36))
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    side = Column(String(10), nullable=False)
    quantity = Column(Numeric(20, 4), nullable=False)
    price = Column(Numeric(12, 4), nullable=False)
    commission = Column(Numeric(12, 4), default=0)
    timestamp = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)


class Position(Base):
    __tablename__ = "positions"
    __table_args__ = {"schema": "market_data", "unique_constraint": ("symbol", "exchange")}

    id = Column(String(36), primary_key=True)
    strategy_id = Column(String(36), nullable=False, index=True)
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    quantity = Column(Numeric(20, 4), default=0)
    available_quantity = Column(Numeric(20, 4), default=0)  # T+1: excludes today's buys
    average_cost = Column(Numeric(12, 4), default=0)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class Account(Base):
    __tablename__ = "accounts"
    __table_args__ = {"schema": "market_data"}

    id = Column(String(36), primary_key=True)
    strategy_id = Column(String(36), nullable=False, unique=True)
    initial_capital = Column(Numeric(20, 2), nullable=False)
    cash = Column(Numeric(20, 2), default=0)
    market_value = Column(Numeric(20, 2), default=0)
    total_value = Column(Numeric(20, 2), default=0)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
