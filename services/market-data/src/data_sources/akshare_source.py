import akshare as ak
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any
import asyncio

from .base import BaseDataSource


class AKShareDataSource(BaseDataSource):
    """AKShare data source implementation (free, no token required)"""

    def __init__(self):
        pass

    async def get_daily_ohlcv(
        self,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime,
        adjust_type: str = 'none'
    ) -> pd.DataFrame:
        """Get daily OHLCV from AKShare using sinopac interface"""
        ts_code = f"{exchange.lower()}{symbol}"

        loop = asyncio.get_event_loop()
        try:
            df = await loop.run_in_executor(
                None,
                lambda: ak.stock_zh_a_hist(
                    symbol=symbol,
                    period="daily",
                    start_date=start_date.strftime('%Y%m%d'),
                    end_date=end_date.strftime('%Y%m%d'),
                    adjust=adjust_type
                )
            )

            if df is None or df.empty:
                return pd.DataFrame()

            return df.rename(columns={
                '日期': 'time',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume',
                '成交额': 'amount'
            })
        except Exception as e:
            print(f"AKShare error: {e}")
            return pd.DataFrame()

    async def get_minute_ohlcv(
        self,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime,
        frequency: str = '1m',
        adjust_type: str = 'none'
    ) -> pd.DataFrame:
        """Get minute OHLCV from AKShare"""
        ts_code = f"{exchange.lower()}{symbol}"

        loop = asyncio.get_event_loop()
        try:
            df = await loop.run_in_executor(
                None,
                lambda: ak.stock_zh_a_minute(
                    symbol=ts_code,
                    period=frequency
                )
            )

            if df is None or df.empty:
                return pd.DataFrame()

            return df.rename(columns={
                'date': 'time',
                'open': 'open',
                'close': 'close',
                'high': 'high',
                'low': 'low',
                'volume': 'volume'
            })
        except Exception as e:
            print(f"AKShare minute error: {e}")
            return pd.DataFrame()

    async def get_stock_list(self) -> List[Dict[str, Any]]:
        """Get A-share stock list from AKShare"""
        loop = asyncio.get_event_loop()
        try:
            df = await loop.run_in_executor(
                None,
                lambda: ak.stock_info_a_code_name()
            )

            if df is None or df.empty:
                return []

            return df.to_dict('records')
        except Exception as e:
            print(f"AKShare stock list error: {e}")
            return []

    async def get_adjustment_factors(
        self,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime
    ) -> pd.DataFrame:
        """Get adjustment factors from AKShare"""
        loop = asyncio.get_event_loop()
        try:
            df = await loop.run_in_executor(
                None,
                lambda: ak.stock_zh_a_hist(
                    symbol=symbol,
                    period="daily",
                    start_date=start_date.strftime('%Y%m%d'),
                    end_date=end_date.strftime('%Y%m%d'),
                    adjust="hfq"
                )
            )

            if df is None or df.empty:
                return pd.DataFrame()

            # AKShare doesn't directly provide adj_factor, calculate from hfq vs original
            return pd.DataFrame()
        except Exception as e:
            print(f"AKShare adj factor error: {e}")
            return pd.DataFrame()

    async def get_trading_calendar(
        self,
        exchange: str,
        start_date: datetime,
        end_date: datetime
    ) -> pd.DataFrame:
        """Get trading calendar from AKShare"""
        loop = asyncio.get_event_loop()
        try:
            df = await loop.run_in_executor(
                None,
                lambda: ak.tool_trade()
            )

            if df is None or df.empty:
                return pd.DataFrame()

            return df.rename(columns={
                'calendar_date': 'date',
                'trading_day': 'is_trading_day'
            })
        except Exception as e:
            print(f"AKShare calendar error: {e}")
            return pd.DataFrame()
