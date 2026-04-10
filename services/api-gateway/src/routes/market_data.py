from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel

from ..database import get_db
from ..models.market_data import OHLCV, Stock, Tick, TradingCalendar


class OHLCVResponse(BaseModel):
    time: datetime
    symbol: str
    exchange: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    amount: Optional[float] = None

    class Config:
        from_attributes = True


class StockResponse(BaseModel):
    symbol: str
    exchange: str
    name: str
    list_date: Optional[datetime] = None
    industry: Optional[str] = None
    market_cap: Optional[float] = None

    class Config:
        from_attributes = True


router = APIRouter(prefix="/api/market", tags=["market-data"])


@router.get("/stocks", response_model=List[StockResponse])
async def list_stocks(
    exchange: Optional[str] = Query(None, description="Exchange: SH or SZ"),
    industry: Optional[str] = Query(None, description="Industry filter"),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """List all available stocks with optional filters"""
    query = select(Stock)

    if exchange:
        query = query.where(Stock.exchange == exchange)
    if industry:
        query = query.where(Stock.industry == industry)

    query = query.limit(limit)
    result = await db.execute(query)
    stocks = result.scalars().all()
    return stocks


@router.get("/stocks/{symbol}")
async def get_stock_info(
    symbol: str,
    exchange: str = Query(..., description="Exchange: SH or SZ"),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed info for a specific stock"""
    result = await db.execute(
        select(Stock).where(
            and_(Stock.symbol == symbol, Stock.exchange == exchange)
        )
    )
    stock = result.scalar_one_or_none()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    return stock


@router.get("/ohlcv")
async def get_ohlcv(
    symbol: str = Query(..., description="Stock symbol"),
    exchange: str = Query(..., description="Exchange: SH or SZ"),
    start_date: datetime = Query(..., description="Start date"),
    end_date: datetime = Query(..., description="End date"),
    limit: int = Query(1000, ge=1, le=10000),
    db: AsyncSession = Depends(get_db),
):
    """Get OHLCV data for a stock within date range"""
    query = (
        select(OHLCV)
        .where(
            and_(
                OHLCV.symbol == symbol,
                OHLCV.exchange == exchange,
                OHLCV.time >= start_date,
                OHLCV.time <= end_date,
            )
        )
        .order_by(OHLCV.time.desc())
        .limit(limit)
    )

    result = await db.execute(query)
    ohlcv_list = result.scalars().all()
    return ohlcv_list


@router.get("/ohlcv/latest")
async def get_latest_ohlcv(
    symbol: str = Query(...),
    exchange: str = Query(...),
    limit: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Get latest N OHLCV records for a stock"""
    query = (
        select(OHLCV)
        .where(
            and_(OHLCV.symbol == symbol, OHLCV.exchange == exchange)
        )
        .order_by(OHLCV.time.desc())
        .limit(limit)
    )

    result = await db.execute(query)
    return list(reversed(result.scalars().all()))


@router.get("/calendar")
async def get_trading_calendar(
    exchange: str = Query(...),
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get trading calendar for date range"""
    query = (
        select(TradingCalendar)
        .where(
            and_(
                TradingCalendar.exchange == exchange,
                TradingCalendar.date >= start_date.date(),
                TradingCalendar.date <= end_date.date(),
            )
        )
        .order_by(TradingCalendar.date)
    )

    result = await db.execute(query)
    return result.scalars().all()
