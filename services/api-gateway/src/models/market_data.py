from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import Column, String, Numeric, BigInteger, DateTime, Boolean, Text, Integer, Date, Float
from sqlalchemy.dialects.postgresql import TIMESTAMP

from ..database import Base


class Stock(Base):
    __tablename__ = "stocks"
    __table_args__ = {"schema": "market_data"}

    symbol = Column(String(20), primary_key=True)
    exchange = Column(String(10), primary_key=True)
    name = Column(String(100), nullable=False)
    list_date = Column(Date)
    industry = Column(String(100))
    market_cap = Column(Numeric(20, 2))
    outstanding_shares = Column(Numeric(20, 2))
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class OHLCV(Base):
    __tablename__ = "ohlcv"
    __table_args__ = {"schema": "market_data"}

    time = Column(TIMESTAMP(timezone=True), primary_key=True, nullable=False)
    symbol = Column(String(20), primary_key=True, nullable=False)
    exchange = Column(String(10), primary_key=True, nullable=False)
    open = Column(Numeric(12, 4), nullable=False)
    high = Column(Numeric(12, 4), nullable=False)
    low = Column(Numeric(12, 4), nullable=False)
    close = Column(Numeric(12, 4), nullable=False)
    volume = Column(BigInteger, nullable=False)
    amount = Column(Numeric(20, 4), default=0)
    open_interest = Column(Numeric(20, 2), default=0)
    vwap = Column(Numeric(12, 4), default=0)
    count = Column(Integer, default=0)


class Tick(Base):
    __tablename__ = "ticks"
    __table_args__ = {"schema": "market_data"}

    time = Column(TIMESTAMP(timezone=True), primary_key=True, nullable=False)
    symbol = Column(String(20), primary_key=True, nullable=False)
    exchange = Column(String(10), primary_key=True, nullable=False)
    price = Column(Numeric(12, 4), nullable=False)
    volume = Column(BigInteger, nullable=False)
    amount = Column(Numeric(20, 4), default=0)
    direction = Column(String(10), default='neutral')
    bid_price = Column(Numeric(12, 4))
    ask_price = Column(Numeric(12, 4))
    bid_volume = Column(BigInteger)
    ask_volume = Column(BigInteger)


class AdjustmentFactor(Base):
    __tablename__ = "adjustment_factors"
    __table_args__ = {"schema": "market_data"}

    time = Column(TIMESTAMP(timezone=True), primary_key=True, nullable=False)
    symbol = Column(String(20), primary_key=True, nullable=False)
    exchange = Column(String(10), primary_key=True, nullable=False)
    adj_factor = Column(Numeric(12, 8), nullable=False)
    split_ratio = Column(Numeric(12, 8), default=1)
    bonus_ratio = Column(Numeric(12, 8), default=0)
    rights_issue_ratio = Column(Numeric(12, 8), default=0)
    rights_issue_price = Column(Numeric(12, 4), default=0)


class DataQuality(Base):
    __tablename__ = "data_quality"
    __table_args__ = {"schema": "market_data"}

    id = Column(Integer, primary_key=True)
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    frequency = Column(String(10), nullable=False)
    last_update = Column(TIMESTAMP(timezone=True), nullable=False)
    next_update = Column(TIMESTAMP(timezone=True))
    status = Column(String(20), default='active')
    error_count = Column(Integer, default=0)
    last_error = Column(Text)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)


class TradingCalendar(Base):
    __tablename__ = "trading_calendar"
    __table_args__ = {"schema": "market_data"}

    date = Column(Date, primary_key=True)
    exchange = Column(String(10), primary_key=True)
    is_trading_day = Column(Boolean, nullable=False)
    is_half_day = Column(Boolean, default=False)
    notes = Column(String(200))
