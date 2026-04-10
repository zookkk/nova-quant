from typing import Dict, List, Optional, Type
import pandas as pd
from datetime import datetime

from .base import BaseStrategy, StrategyContext
from .data import DataFeed
from .order import Order, OrderStatus, OrderDirection
from .rules import AShareRules


class StrategyEngine:
    """Executes strategies with backtesting support"""

    def __init__(
        self,
        strategy_class: Type[BaseStrategy],
        symbol: str,
        exchange: str,
        initial_capital: float,
        commission_rate: float = 0.0003,
        stamp_duty_rate: float = 0.001,
        slippage: float = 0.0,
    ):
        self.strategy_class = strategy_class
        self.symbol = symbol
        self.exchange = exchange
        self.initial_capital = initial_capital

        self.context = StrategyContext(
            strategy_id="",
            symbol=symbol,
            exchange=exchange,
            initial_capital=initial_capital,
            commission_rate=commission_rate,
            stamp_duty_rate=stamp_duty_rate,
            slippage=slippage,
        )

        self.data_feed = DataFeed()
        self.rules = AShareRules()
        self._strategy: Optional[BaseStrategy] = None
        self._equity_curve: List[float] = []
        self._timestamps: List[datetime] = []

    def load_data(self, df: pd.DataFrame):
        """Load OHLCV data for backtesting"""
        self.data_feed.load_data(self.symbol, self.exchange, df)

    def run(self) -> Dict:
        """Run the backtest"""
        self._strategy = self.strategy_class(self.context)
        self._strategy.data_feed = self.data_feed
        self._strategy.initialize()

        while not self.data_feed.is_complete:
            bar = self.data_feed.get_current_bar(self.symbol, self.exchange)
            if bar is None:
                self.data_feed.advance()
                continue

            self.context.current_time = bar.timestamp

            # Clear previous orders
            self.context.orders = []

            # Call strategy logic
            self._strategy.on_bar(bar)

            # Process orders
            self._process_orders(bar)

            # Record equity
            self._equity_curve.append(self._calculate_equity(bar))
            self._timestamps.append(bar.timestamp)

            self.data_feed.advance()

        self._strategy.finalize()

        return self._generate_report()

    def _process_orders(self, bar: Bar):
        """Process pending orders against current bar"""
        for order in list(self.context.orders):
            if not order.is_active:
                continue

            # Check if order can be filled
            can_fill = self._check_order_fill(order, bar)
            if not can_fill:
                continue

            # Execute order
            fill_price = self._get_fill_price(order, bar)
            self._execute_order(order, fill_price, bar.timestamp)

    def _check_order_fill(self, order: Order, bar: Bar) -> bool:
        """Check if an order can be filled at current bar"""
        if order.order_type == OrderStatus.MARKET:
            return True

        if order.direction == OrderDirection.BUY:
            # Buy limit: bar low <= limit price
            return bar.low <= (order.price or bar.close)
        else:
            # Sell limit: bar high >= limit price
            return bar.high >= (order.price or bar.close)

    def _get_fill_price(self, order: Order, bar: Bar) -> float:
        """Calculate fill price with slippage"""
        base_price = order.price or bar.close
        if order.direction == OrderDirection.BUY:
            return base_price * (1 + self.context.slippage)
        else:
            return base_price * (1 - self.context.slippage)

    def _execute_order(self, order: Order, price: float, timestamp: datetime):
        """Execute an order and update positions"""
        cost = order.quantity * price
        commission = cost * self.context.commission_rate

        if order.direction == OrderDirection.BUY:
            total_cost = cost + commission
            if total_cost > self.context.cash:
                order.status = OrderStatus.REJECTED
                return

            self.context.cash -= total_cost
            self.context.positions[order.symbol] = (
                self.context.positions.get(order.symbol, 0) + order.quantity
            )

            # T+1 tracking
            if order.symbol not in self.context.t1_positions:
                self.context.t1_positions[order.symbol] = []
            self.context.t1_positions[order.symbol].append((timestamp.date(), order.quantity))

        else:
            # Check T+1 rule
            if not self.rules.can_sell(order.symbol, timestamp.date(), order.quantity,
                                       self.context.t1_positions):
                order.status = OrderStatus.REJECTED
                return

            stamp_duty = cost * self.context.stamp_duty_rate
            total_proceeds = cost - commission - stamp_duty
            self.context.cash += total_proceeds
            self.context.positions[order.symbol] = max(
                0, self.context.positions.get(order.symbol, 0) - order.quantity
            )

        order.filled_quantity = order.quantity
        order.average_price = price
        order.status = OrderStatus.FILLED
        order.updated_at = timestamp

        trade = {
            "order_id": order.id,
            "symbol": order.symbol,
            "direction": order.direction.value,
            "quantity": order.quantity,
            "price": price,
            "commission": commission,
            "timestamp": timestamp,
        }
        self.context.trades.append(trade)
        self._strategy.on_trade(trade)

    def _calculate_equity(self, bar: Bar) -> float:
        """Calculate total equity at current bar"""
        position_value = 0
        for symbol, qty in self.context.positions.items():
            if symbol == bar.symbol:
                position_value += qty * bar.close
        return self.context.cash + position_value

    def _generate_report(self) -> Dict:
        """Generate backtest report"""
        if not self._equity_curve:
            return {}

        final_equity = self._equity_curve[-1]
        total_return = (final_equity - self.initial_capital) / self.initial_capital

        # Calculate max drawdown
        running_max = self._equity_curve[0]
        max_drawdown = 0
        for equity in self._equity_curve:
            if equity > running_max:
                running_max = equity
            drawdown = (running_max - equity) / running_max
            if drawdown > max_drawdown:
                max_drawdown = drawdown

        # Calculate Sharpe ratio (simplified)
        if len(self._equity_curve) > 1:
            returns = [
                (self._equity_curve[i] - self._equity_curve[i - 1]) / self._equity_curve[i - 1]
                for i in range(1, len(self._equity_curve))
            ]
            import numpy as np
            avg_return = np.mean(returns)
            std_return = np.std(returns)
            sharpe_ratio = (avg_return / std_return) * np.sqrt(252) if std_return > 0 else 0
        else:
            sharpe_ratio = 0

        return {
            "initial_capital": self.initial_capital,
            "final_equity": final_equity,
            "total_return": total_return,
            "max_drawdown": max_drawdown,
            "sharpe_ratio": sharpe_ratio,
            "total_trades": len(self.context.trades),
            "equity_curve": self._equity_curve,
            "timestamps": [t.isoformat() for t in self._timestamps],
            "trades": self.context.trades,
        }
