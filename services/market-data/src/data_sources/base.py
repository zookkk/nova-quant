from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict, Any
import pandas as pd


class BaseDataSource(ABC):
    """Abstract base class for market data sources"""

    @abstractmethod
    async def get_daily_ohlcv(
        self,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime,
        adjust_type: str = 'none'
    ) -> pd.DataFrame:
        """Get daily OHLCV data"""
        pass

    @abstractmethod
    async def get_minute_ohlcv(
        self,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime,
        frequency: str = '1m',
        adjust_type: str = 'none'
    ) -> pd.DataFrame:
        """Get minute-level OHLCV data"""
        pass

    @abstractmethod
    async def get_stock_list(self) -> List[Dict[str, Any]]:
        """Get list of all available stocks"""
        pass

    @abstractmethod
    async def get_adjustment_factors(
        self,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime
    ) -> pd.DataFrame:
        """Get adjustment factors for a stock"""
        pass

    @abstractmethod
    async def get_trading_calendar(
        self,
        exchange: str,
        start_date: datetime,
        end_date: datetime
    ) -> pd.DataFrame:
        """Get trading calendar"""
        pass
