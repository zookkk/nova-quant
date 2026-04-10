from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid

from .order import Order, OrderType, OrderDirection, OrderStatus
from .data import DataFeed


@dataclass
class StrategyContext:
    """Context provided to strategies during execution"""
    strategy_id: str
    symbol: str
    exchange: str
    initial_capital: float
    commission_rate: float = 0.0003
    stamp_duty_rate: float = 0.001
    slippage: float = 0.0

    # Runtime state
    cash: float = field(default=0.0, init=False)
    positions: Dict[str, float] = field(default_factory=dict, init=False)
    orders: List[Order] = field(default_factory=list, init=False)
    trades: List[Dict] = field(default_factory=list, init=False)
    current_time: Optional[datetime] = field(default=None, init=False)

    # T+1 tracking: {symbol: [(buy_date, quantity)]}
    t1_positions: Dict[str, List[tuple]] = field(default_factory=dict, init=False)

    def __post_init__(self):
        self.cash = self.initial_capital

    def buy(self, symbol: str, exchange: str, quantity: float, price: Optional[float] = None,
            order_type: OrderType = OrderType.LIMIT) -> Order:
        """Place a buy order"""
        order = Order(
            id=str(uuid.uuid4()),
            strategy_id=self.strategy_id,
            symbol=symbol,
            exchange=exchange,
            direction=OrderDirection.BUY,
            order_type=order_type,
            quantity=quantity,
            price=price,
            created_at=self.current_time,
        )
        self.orders.append(order)
        return order

    def sell(self, symbol: str, exchange: str, quantity: float, price: Optional[float] = None,
             order_type: OrderType = OrderType.LIMIT) -> Order:
        """Place a sell order"""
        order = Order(
            id=str(uuid.uuid4()),
            strategy_id=self.strategy_id,
            symbol=symbol,
            exchange=exchange,
            direction=OrderDirection.SELL,
            order_type=order_type,
            quantity=quantity,
            price=price,
            created_at=self.current_time,
        )
        self.orders.append(order)
        return order

    def cancel_order(self, order: Order):
        """Cancel an active order"""
        if order.is_active:
            order.status = OrderStatus.CANCELLED

    def get_position(self, symbol: str) -> float:
        """Get current position for a symbol"""
        return self.positions.get(symbol, 0.0)

    def get_total_value(self, prices: Dict[str, float]) -> float:
        """Calculate total portfolio value"""
        value = self.cash
        for symbol, qty in self.positions.items():
            value += qty * prices.get(symbol, 0)
        return value
