import tushare as ts
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import asyncio
import time

from .base import BaseDataSource
from ..config import settings


class TushareDataSource(BaseDataSource):
    """Tushare Pro data source implementation"""

    def __init__(self):
        ts.set_token(settings.TUSHARE_TOKEN)
        self.pro = ts.pro_api()
        self._last_call_time = 0
        self._call_interval = 60 / settings.TUSHARE_API_CALLS_PER_MINUTE

    async def _rate_limit(self):
        """Implement rate limiting for API calls"""
        elapsed = time.time() - self._last_call_time
        if elapsed < self._call_interval:
            await asyncio.sleep(self._call_interval - elapsed)
        self._last_call_time = time.time()

    def _to_ts_symbol(self, symbol: str, exchange: str) -> str:
        """Convert symbol to tushare format (e.g., 000001.SZ)"""
        return f"{symbol}.{exchange}"

    async def get_daily_ohlcv(
        self,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime,
        adjust_type: str = 'none'
    ) -> pd.DataFrame:
        await self._rate_limit()

        ts_symbol = self._to_ts_symbol(symbol, exchange)

        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            self.pro.daily,
            ts_symbol,
            start_date.strftime('%Y%m%d'),
            end_date.strftime('%Y%m%d')
        )

        if df is None or df.empty:
            return pd.DataFrame()

        # Apply adjustments if needed
        if adjust_type != 'none':
            adj_df = await self.get_adjustment_factors(symbol, exchange, start_date, end_date)
            if not adj_df.empty:
                df = df.merge(adj_df, on='trade_date', how='left')
                for col in ['open', 'high', 'low', 'close']:
                    df[col] = df[col] * df['adj_factor']

        return df.rename(columns={
            'trade_date': 'time',
            'ts_code': 'symbol',
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'vol': 'volume',
            'amount': 'amount'
        })

    async def get_minute_ohlcv(
        self,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime,
        frequency: str = '1m',
        adjust_type: str = 'none'
    ) -> pd.DataFrame:
        await self._rate_limit()

        ts_symbol = self._to_ts_symbol(symbol, exchange)

        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            self.pro.expr,
            ts_symbol,
            start_date.strftime('%Y%m%d'),
            end_date.strftime('%Y%m%d'),
            frequency
        )

        if df is None or df.empty:
            return pd.DataFrame()

        return df.rename(columns={
            'trade_time': 'time',
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'vol': 'volume'
        })

    async def get_stock_list(self) -> List[Dict[str, Any]]:
        await self._rate_limit()

        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(None, self.pro.stock_basic)

        if df is None or df.empty:
            return []

        return df.to_dict('records')

    async def get_adjustment_factors(
        self,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime
    ) -> pd.DataFrame:
        await self._rate_limit()

        ts_symbol = self._to_ts_symbol(symbol, exchange)

        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            self.pro.adj_factor,
            ts_symbol,
            start_date.strftime('%Y%m%d'),
            end_date.strftime('%Y%m%d')
        )

        if df is None or df.empty:
            return pd.DataFrame()

        return df.rename(columns={
            'trade_date': 'time',
            'adj_factor': 'adj_factor'
        })

    async def get_trading_calendar(
        self,
        exchange: str,
        start_date: datetime,
        end_date: datetime
    ) -> pd.DataFrame:
        await self._rate_limit()

        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            self.pro.trade_cal,
            exchange,
            start_date.strftime('%Y%m%d'),
            end_date.strftime('%Y%m%d')
        )

        if df is None or df.empty:
            return pd.DataFrame()

        return df.rename(columns={
            'cal_date': 'date',
            'is_open': 'is_trading_day'
        })
