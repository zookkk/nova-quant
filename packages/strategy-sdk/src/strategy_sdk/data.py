from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from datetime import datetime
import numpy as np
import pandas as pd


@dataclass
class Bar:
    """OHLCV bar data"""
    symbol: str
    exchange: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: Optional[float] = None
    open_interest: Optional[float] = None

    @property
    def typical_price(self) -> float:
        return (self.high + self.low + self.close) / 3.0


class DataFeed:
    """Provides market data to strategies"""

    def __init__(self):
        self._data: Dict[str, pd.DataFrame] = {}
        self._current_index: Dict[str, int] = {}
        self._callbacks: List = []

    def load_data(self, symbol: str, exchange: str, df: pd.DataFrame):
        """Load historical data for a symbol"""
        key = f"{symbol}.{exchange}"
        self._data[key] = df.sort_index()
        self._current_index[key] = 0

    def get_current_bar(self, symbol: str, exchange: str) -> Optional[Bar]:
        """Get current bar for a symbol"""
        key = f"{symbol}.{exchange}"
        if key not in self._data:
            return None

        df = self._data[key]
        idx = self._current_index.get(key, 0)
        if idx >= len(df):
            return None

        row = df.iloc[idx]
        return Bar(
            symbol=symbol,
            exchange=exchange,
            timestamp=row.name if isinstance(row.name, datetime) else pd.Timestamp(row.name),
            open=float(row['open']),
            high=float(row['high']),
            low=float(row['low']),
            close=float(row['close']),
            volume=float(row['volume']),
            amount=float(row.get('amount', 0)),
        )

    def get_history(self, symbol: str, exchange: str, n: int = 100) -> pd.DataFrame:
        """Get last N bars for a symbol"""
        key = f"{symbol}.{exchange}"
        if key not in self._data:
            return pd.DataFrame()

        df = self._data[key]
        idx = self._current_index.get(key, 0)
        return df.iloc[max(0, idx - n):idx + 1]

    def get_ma(self, symbol: str, exchange: str, period: int) -> Optional[float]:
        """Get moving average"""
        df = self.get_history(symbol, exchange, period)
        if df.empty or len(df) < period:
            return None
        return float(df['close'].iloc[-period:].mean())

    def advance(self):
        """Advance all symbols to next bar"""
        for key in self._current_index:
            self._current_index[key] = self._current_index.get(key, 0) + 1

    @property
    def is_complete(self) -> bool:
        """Check if all symbols have reached end of data"""
        for key, df in self._data.items():
            if self._current_index.get(key, 0) < len(df):
                return False
        return True
