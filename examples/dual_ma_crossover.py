"""
Example: Dual Moving Average Crossover Strategy
"""
from strategy_sdk import BaseStrategy, Bar


class DualMaCrossover(BaseStrategy):
    """双均线交叉策略"""

    name = "DualMaCrossover"
    version = "1.0.0"
    description = "Short MA crosses above Long MA -> Buy; cross below -> Sell"

    # Default parameters
    params = {
        "short_period": 5,
        "long_period": 20,
    }

    def initialize(self):
        self.notify(f"Strategy initialized: short={self.params['short_period']}, long={self.params['long_period']}")

    def on_bar(self, bar: Bar):
        short_ma = self.data_feed.get_ma(self.context.symbol, self.context.exchange, self.params["short_period"])
        long_ma = self.data_feed.get_ma(self.context.symbol, self.context.exchange, self.params["long_period"])

        if short_ma is None or long_ma is None:
            return

        position = self.context.get_position(bar.symbol)

        # Buy signal: short MA crosses above long MA
        if short_ma > long_ma and position == 0:
            quantity = int(self.context.cash * 0.95 / bar.close / 100) * 100  # Round to 100 shares
            if quantity >= 100:
                order = self.context.buy(bar.symbol, self.context.exchange, quantity, bar.close * 1.01)
                self.notify(f"Buy signal: price={bar.close}, short_ma={short_ma:.2f}, long_ma={long_ma:.2f}")

        # Sell signal: short MA crosses below long MA
        elif short_ma < long_ma and position > 0:
            order = self.context.sell(bar.symbol, self.context.exchange, position, bar.close * 0.99)
            self.notify(f"Sell signal: price={bar.close}, short_ma={short_ma:.2f}, long_ma={long_ma:.2f}")
