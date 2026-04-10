from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

from .data import DataFeed, Bar
from .base import StrategyContext
from .order import Order


class BaseStrategy(ABC):
    """Abstract base class for trading strategies"""

    # Strategy metadata
    name: str = ""
    version: str = "1.0.0"
    author: str = ""
    description: str = ""

    # Parameters (overridable by subclass)
    params: Dict[str, Any] = {}

    def __init__(self, context: StrategyContext):
        self.context = context
        self.data_feed: Optional[DataFeed] = None
        self._initialized = False

    def initialize(self):
        """Called once at strategy start. Override to set up indicators, etc."""
        self._initialized = True

    @abstractmethod
    def on_bar(self, bar: Bar):
        """Called for each new bar. Implement trading logic here."""
        pass

    def on_order(self, order: Order):
        """Called when an order status changes"""
        pass

    def on_trade(self, trade: Dict):
        """Called when a trade is executed"""
        pass

    def finalize(self):
        """Called at strategy end. Override for cleanup."""
        pass

    def notify(self, message: str):
        """Send a notification/log message"""
        print(f"[{self.name}] {message}")
