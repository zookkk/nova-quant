from datetime import date
from typing import Dict, List


class AShareRules:
    """A-share specific trading rules"""

    def can_sell(self, symbol: str, trade_date: date, quantity: float,
                 t1_positions: Dict[str, List[tuple]]) -> bool:
        """Check T+1 rule: shares bought today cannot be sold today"""
        if symbol not in t1_positions:
            return True

        # Check if there are enough shares that were bought before today
        available_qty = 0
        for buy_date, qty in t1_positions[symbol]:
            if buy_date < trade_date:
                available_qty += qty

        return available_qty >= quantity

    def check_price_limit(self, prev_close: float, price: float,
                          limit_pct: float = 0.10) -> bool:
        """Check if price is within daily limit (10% for most A-shares, 20% for STAR/ChiNext)"""
        upper_limit = prev_close * (1 + limit_pct)
        lower_limit = prev_close * (1 - limit_pct)
        return lower_limit <= price <= upper_limit

    def get_limit_pct(self, exchange: str, board: str = "main") -> float:
        """Get price limit percentage based on board"""
        if board == "main":
            return 0.10
        elif board in ("star", "chi_next"):
            return 0.20
        return 0.10
