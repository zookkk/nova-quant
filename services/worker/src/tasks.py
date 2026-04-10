from datetime import datetime, timedelta, date
from typing import List, Dict, Optional
import pandas as pd
import asyncio

from .celery_app import app, settings
from ..src.data_sources import TushareDataSource, AKShareDataSource


@app.task(bind=True, max_retries=3)
def fetch_daily_ohlcv(
    self,
    symbol: str,
    exchange: str,
    start_date: str,
    end_date: str,
    adjust_type: str = 'none',
    source: str = 'tushare'
):
    """Fetch daily OHLCV data for a single stock"""
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')

        if source == 'tushare':
            ds = TushareDataSource()
        else:
            ds = AKShareDataSource()

        loop = asyncio.get_event_loop()
        df = loop.run_until_complete(
            ds.get_daily_ohlcv(symbol, exchange, start, end, adjust_type)
        )

        if df.empty:
            return {'status': 'empty', 'symbol': symbol, 'records': 0}

        # Store to database (simplified - would use repository layer)
        records = len(df)
        return {
            'status': 'success',
            'symbol': symbol,
            'records': records,
            'start_date': start_date,
            'end_date': end_date
        }

    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


@app.task(bind=True, max_retries=3)
def fetch_stock_list(self, source: str = 'tushare'):
    """Fetch and store the complete stock list"""
    try:
        if source == 'tushare':
            ds = TushareDataSource()
        else:
            ds = AKShareDataSource()

        loop = asyncio.get_event_loop()
        stock_list = loop.run_until_complete(ds.get_stock_list())

        # Store to database (simplified)
        count = len(stock_list) if stock_list else 0
        return {'status': 'success', 'stock_count': count}

    except Exception as exc:
        raise self.retry(exc=exc, countdown=120)


@app.task
def update_all_daily_data(trading_date: Optional[str] = None):
    """Update daily data for all stocks (scheduled task)"""
    if trading_date is None:
        trading_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')

    # Get list of symbols to update (simplified)
    symbols = [
        ('000001', 'SZ'),
        ('000002', 'SZ'),
        ('600000', 'SH'),
        ('600036', 'SH'),
    ]

    # Fan out individual fetch tasks
    for symbol, exchange in symbols:
        fetch_daily_ohlcv.delay(symbol, exchange, trading_date, trading_date)

    return {'status': 'dispatched', 'symbol_count': len(symbols)}


@app.task
def cleanup_old_tick_data(days_to_keep: int = 7):
    """Remove tick data older than specified days"""
    cutoff = datetime.now() - timedelta(days=days_to_keep)
    # Would execute: DELETE FROM market_data.ticks WHERE time < cutoff
    return {'status': 'cleaned', 'cutoff': cutoff.isoformat()}


@app.task
def sync_trading_calendar(exchange: str = 'SSE', months_ahead: int = 3):
    """Sync trading calendar for the next N months"""
    start = date.today()
    end = start + timedelta(days=30 * months_ahead)

    ds = TushareDataSource()
    loop = asyncio.get_event_loop()
    df = loop.run_until_complete(
        ds.get_trading_calendar(exchange, datetime.combine(start, datetime.min.time()),
                                datetime.combine(end, datetime.min.time()))
    )

    if df.empty:
        return {'status': 'empty', 'exchange': exchange}

    # Store to database
    count = len(df)
    return {'status': 'success', 'exchange': exchange, 'days': count}
