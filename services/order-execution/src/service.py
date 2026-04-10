import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from .models import Order, Trade, Position, Account, OrderStatus, OrderSide
from .config import settings


class OrderExecutionService:
    """Handles order execution, position management, and account tracking"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.commission_rate = settings.COMMISSION_RATE
        self.stamp_duty_rate = settings.STAMP_DUTY_RATE

    async def submit_order(
        self,
        strategy_id: str,
        symbol: str,
        exchange: str,
        side: OrderSide,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        order_type: str = "limit",
    ) -> Order:
        """Submit a new order"""
        order = Order(
            id=str(uuid.uuid4()),
            strategy_id=strategy_id,
            symbol=symbol,
            exchange=exchange,
            side=side.value,
            order_type=order_type,
            quantity=quantity,
            price=price,
            status=OrderStatus.SUBMITTED,
        )
        self.db.add(order)
        await self.db.flush()

        # In simulation mode, immediately execute
        if settings.BROKER_SIMULATE:
            await self._simulate_execution(order)

        return order

    async def _simulate_execution(self, order: Order):
        """Simulate order execution (paper trading)"""
        # Get current price (in real system, this would come from market data)
        # For simulation, use the order price or last close
        exec_price = order.price or Decimal("10.0")  # Default placeholder

        commission = order.quantity * exec_price * Decimal(str(self.commission_rate))
        stamp_duty = Decimal(0)
        if order.side == OrderSide.SELL:
            stamp_duty = order.quantity * exec_price * Decimal(str(self.stamp_duty_rate))

        total_cost = order.quantity * exec_price + commission + stamp_duty

        # Update account cash
        account = await self._get_account(order.strategy_id)
        if account:
            if order.side == OrderSide.BUY:
                if account.cash < total_cost:
                    order.status = OrderStatus.REJECTED
                    order.error_message = "Insufficient cash"
                    return
                account.cash -= total_cost
            else:
                account.cash += order.quantity * exec_price - commission - stamp_duty

        # Update position
        position = await self._get_position(order.strategy_id, order.symbol, order.exchange)
        if not position:
            position = Position(
                id=str(uuid.uuid4()),
                strategy_id=order.strategy_id,
                symbol=order.symbol,
                exchange=order.exchange,
                quantity=Decimal(0),
                available_quantity=Decimal(0),
                average_cost=Decimal(0),
            )
            self.db.add(position)

        if order.side == OrderSide.BUY:
            new_qty = position.quantity + order.quantity
            new_cost = (position.average_cost * position.quantity + exec_price * order.quantity) / new_qty
            position.quantity = new_qty
            position.available_quantity += order.quantity  # T+0 for simulation; T+1 in production
            position.average_cost = new_cost
        else:
            if position.quantity < order.quantity:
                order.status = OrderStatus.REJECTED
                order.error_message = "Insufficient position"
                return
            position.quantity -= order.quantity
            position.available_quantity -= order.quantity

        # Create trade record
        trade = Trade(
            id=str(uuid.uuid4()),
            order_id=order.id,
            strategy_id=order.strategy_id,
            symbol=order.symbol,
            exchange=order.exchange,
            side=order.side,
            quantity=order.quantity,
            price=exec_price,
            commission=commission,
            timestamp=datetime.utcnow(),
        )
        self.db.add(trade)

        # Update order status
        order.status = OrderStatus.FILLED
        order.filled_quantity = order.quantity
        order.average_price = exec_price

    async def _get_account(self, strategy_id: str) -> Optional[Account]:
        result = await self.db.execute(
            select(Account).where(Account.strategy_id == strategy_id)
        )
        return result.scalar_one_or_none()

    async def _get_position(
        self, strategy_id: str, symbol: str, exchange: str
    ) -> Optional[Position]:
        result = await self.db.execute(
            select(Position).where(
                and_(
                    Position.strategy_id == strategy_id,
                    Position.symbol == symbol,
                    Position.exchange == exchange,
                )
            )
        )
        return result.scalar_one_or_none()

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an active order"""
        result = await self.db.execute(
            select(Order).where(Order.id == order_id)
        )
        order = result.scalar_one_or_none()
        if not order:
            return False
        if order.status not in (OrderStatus.PENDING, OrderStatus.SUBMITTED):
            return False
        order.status = OrderStatus.CANCELLED
        return True

    async def get_orders(
        self,
        strategy_id: Optional[str] = None,
        symbol: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
    ) -> List[Order]:
        """Query orders with filters"""
        query = select(Order)
        if strategy_id:
            query = query.where(Order.strategy_id == strategy_id)
        if symbol:
            query = query.where(Order.symbol == symbol)
        if status:
            query = query.where(Order.status == status)
        query = query.order_by(Order.created_at.desc()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_positions(self, strategy_id: str) -> List[Position]:
        """Get all positions for a strategy"""
        result = await self.db.execute(
            select(Position).where(Position.strategy_id == strategy_id)
        )
        return list(result.scalars().all())

    async def get_account(self, strategy_id: str) -> Optional[Account]:
        """Get account for a strategy"""
        return await self._get_account(strategy_id)

    async def init_account(self, strategy_id: str, initial_capital: Decimal) -> Account:
        """Initialize account with initial capital"""
        account = Account(
            id=str(uuid.uuid4()),
            strategy_id=strategy_id,
            initial_capital=initial_capital,
            cash=initial_capital,
            market_value=Decimal(0),
            total_value=initial_capital,
        )
        self.db.add(account)
        await self.db.flush()
        return account
