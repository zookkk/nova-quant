from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, List
from enum import Enum
import uuid

from sqlalchemy import Column, String, Numeric, DateTime, Boolean, Text, Integer, Float
from sqlalchemy.dialects.postgresql import TIMESTAMP
from pydantic import BaseModel, Field


class RiskRuleType(str, Enum):
    POSITION_LIMIT = "position_limit"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"
    DAILY_LOSS_LIMIT = "daily_loss_limit"
    PRICE_ALERT = "price_alert"
    VOLUME_ALERT = "volume_alert"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskRule(BaseModel):
    """Risk rule configuration"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    strategy_id: str
    rule_type: RiskRuleType
    enabled: bool = True

    # Position limit rules
    max_position_pct: Optional[float] = None  # Max % in single stock
    max_total_position_pct: Optional[float] = None  # Max total position %

    # Stop loss / take profit
    stop_loss_pct: Optional[float] = None
    take_profit_pct: Optional[float] = None
    trailing_stop_pct: Optional[float] = None

    # Daily loss limit
    max_daily_loss_pct: Optional[float] = None

    # Price/volume alerts
    alert_price_above: Optional[float] = None
    alert_price_below: Optional[float] = None
    alert_volume_above: Optional[float] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None


class RiskEvent(BaseModel):
    """Recorded risk event"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    strategy_id: str
    rule_id: str
    rule_type: RiskRuleType
    level: RiskLevel
    symbol: Optional[str] = None
    message: str
    data: Optional[Dict] = None
    action_taken: Optional[str] = None  # e.g., "order_rejected", "position_closed"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RiskManager:
    """Core risk management engine"""

    def __init__(self):
        self.rules: Dict[str, RiskRule] = {}
        self.events: List[RiskEvent] = []
        self.daily_pnl: Dict[str, Decimal] = {}  # strategy_id -> daily PnL

    def add_rule(self, rule: RiskRule):
        """Add a risk rule"""
        self.rules[rule.id] = rule

    def remove_rule(self, rule_id: str):
        """Remove a risk rule"""
        if rule_id in self.rules:
            del self.rules[rule_id]

    def check_order(
        self,
        strategy_id: str,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Decimal,
        current_position: Decimal,
        current_cash: Decimal,
        total_value: Decimal,
    ) -> tuple[bool, Optional[str]]:
        """Check if an order passes all risk checks. Returns (approved, reason)"""
        applicable_rules = [
            r for r in self.rules.values()
            if r.strategy_id == strategy_id and r.enabled
        ]

        for rule in applicable_rules:
            passed, reason = self._check_rule(rule, symbol, side, quantity, price,
                                              current_position, current_cash, total_value)
            if not passed:
                self._record_event(strategy_id, rule.id, rule.rule_type,
                                   RiskLevel.HIGH, symbol, reason, "order_rejected")
                return False, reason

        return True, None

    def _check_rule(
        self,
        rule: RiskRule,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Decimal,
        current_position: Decimal,
        current_cash: Decimal,
        total_value: Decimal,
    ) -> tuple[bool, Optional[str]]:
        """Check a single rule"""
        if rule.rule_type == RiskRuleType.POSITION_LIMIT:
            if side == "buy":
                # Check single stock position limit
                if rule.max_position_pct is not None:
                    new_position_value = (current_position + quantity) * price
                    if total_value > 0:
                        position_pct = new_position_value / total_value
                        if position_pct > rule.max_position_pct:
                            return False, f"Position limit exceeded: {position_pct:.1%} > {rule.max_position_pct:.1%}"

                # Check total position limit
                if rule.max_total_position_pct is not None:
                    new_total = total_value - current_cash + (current_position + quantity) * price
                    if new_total / total_value > rule.max_total_position_pct:
                        return False, f"Total position limit exceeded"

        elif rule.rule_type == RiskRuleType.STOP_LOSS:
            if side == "sell" and rule.stop_loss_pct is not None:
                # This would need average cost to check
                pass

        elif rule.rule_type == RiskRuleType.DAILY_LOSS_LIMIT:
            if rule.max_daily_loss_pct is not None:
                daily_loss = self.daily_pnl.get(strategy_id, Decimal(0))
                if daily_loss < 0:
                    loss_pct = abs(daily_loss) / total_value
                    if loss_pct > rule.max_daily_loss_pct:
                        return False, f"Daily loss limit exceeded: {loss_pct:.1%} > {rule.max_daily_loss_pct:.1%}"

        return True, None

    def check_position(
        self,
        strategy_id: str,
        symbol: str,
        current_price: Decimal,
        average_cost: Decimal,
        quantity: Decimal,
    ) -> List[RiskEvent]:
        """Check existing positions for stop loss / take profit"""
        events = []
        applicable_rules = [
            r for r in self.rules.values()
            if r.strategy_id == strategy_id and r.enabled
        ]

        pnl_pct = (current_price - average_cost) / average_cost

        for rule in applicable_rules:
            if rule.rule_type == RiskRuleType.STOP_LOSS and rule.stop_loss_pct is not None:
                if pnl_pct < -rule.stop_loss_pct:
                    event = self._record_event(
                        strategy_id, rule.id, rule.rule_type,
                        RiskLevel.CRITICAL, symbol,
                        f"Stop loss triggered: {pnl_pct:.1%} < -{rule.stop_loss_pct:.1%}",
                        "position_close_recommended"
                    )
                    events.append(event)

            elif rule.rule_type == RiskRuleType.TAKE_PROFIT and rule.take_profit_pct is not None:
                if pnl_pct > rule.take_profit_pct:
                    event = self._record_event(
                        strategy_id, rule.id, rule.rule_type,
                        RiskLevel.MEDIUM, symbol,
                        f"Take profit triggered: {pnl_pct:.1%} > {rule.take_profit_pct:.1%}",
                        "position_close_recommended"
                    )
                    events.append(event)

        return events

    def _record_event(
        self,
        strategy_id: str,
        rule_id: str,
        rule_type: RiskRuleType,
        level: RiskLevel,
        symbol: Optional[str],
        message: str,
        action_taken: Optional[str],
    ) -> RiskEvent:
        event = RiskEvent(
            strategy_id=strategy_id,
            rule_id=rule_id,
            rule_type=rule_type,
            level=level,
            symbol=symbol,
            message=message,
            action_taken=action_taken,
        )
        self.events.append(event)
        return event

    def get_events(self, strategy_id: Optional[str] = None, limit: int = 100) -> List[RiskEvent]:
        """Get risk events"""
        events = self.events
        if strategy_id:
            events = [e for e in events if e.strategy_id == strategy_id]
        return events[-limit:]


# Global risk manager instance
risk_manager = RiskManager()
