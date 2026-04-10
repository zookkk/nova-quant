Now I have all the context needed. Let me create the comprehensive implementation plan.

---

# Phase 3: Backtest Engine Integration - Implementation Plan (PLAN.md)

## Overview

**目标**：基于 Vn.py 构建可配置的回测系统，支持A股规则、策略SDK、参数优化和回测报告

**预计工期**：10-14天（1人）

**前置条件**：
- Phase 1 基础设施已完成
- Phase 2 行情数据服务已完成，历史K线数据可用
- Python 3.10+ 环境
- Vn.py 安装（`pip install vnpy`）

## Task Dependencies

```
Task 1 (Strategy SDK) ─────────────────────────────┐
                                                     ├──> Task 3 (A股规则引擎)
Task 2 (Vn.py 回测引擎封装) ────────────────────────┘
                                                     ├──> Task 4 (回测任务管理)
                                                     ──> Task 5 (参数优化)
                                                     ──> Task 6 (回测报告)
                                                     ──> Task 7 (API集成)

Task 3 + Task 4 + Task 5 + Task 6 + Task 7 ──> Task 8 (端到端测试)
```

---

## Task 1: 开发策略 SDK (packages/strategy-sdk)

### 1.1 创建 Strategy SDK 项目结构

**文件**：`packages/strategy-sdk/setup.py`

```python
from setuptools import setup, find_packages

setup(
    name="strategy-sdk",
    version="0.1.0",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=[
        "pandas>=2.0.0",
        "numpy>=1.24.0",
        "ta-lib>=0.4.24",
    ],
)
```

**文件**：`packages/strategy-sdk/src/strategy_sdk/__init__.py`

```python
from .base import BaseStrategy, StrategyContext
from .data import DataFeed, Bar
from .order import Order, OrderType, OrderDirection, OrderStatus
from .engine import StrategyEngine

__version__ = "0.1.0"
__all__ = [
    "BaseStrategy",
    "StrategyContext",
    "DataFeed",
    "Bar",
    "Order",
    "OrderType",
    "OrderDirection",
    "OrderStatus",
    "StrategyEngine",
]
```

### 1.2 实现 BaseStrategy 基类

**文件**：`packages/strategy-sdk/src/strategy_sdk/base.py`

```python
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class Position:
    """持仓信息"""
    symbol: str
    exchange: str
    volume: int = 0
    available_volume: int = 0  # T+1后可卖数量
    frozen_volume: int = 0
    avg_cost: float = 0.0
    today_volume: int = 0  # 今日买入，不可卖
    yesterday_volume: int = 0  # 昨日持仓，可卖

@dataclass
class StrategyContext:
    """策略运行时上下文"""
    strategy_name: str
    capital: float
    commission_rate: float = 0.0003  # 万三
    stamp_duty_rate: float = 0.001    # 印花税千一（卖出收取）
    slippage: float = 0.0             # 滑点
    start_date: datetime = None
    end_date: datetime = None
    
    # 运行时状态
    cash: float = 0.0
    positions: Dict[str, Position] = field(default_factory=dict)
    trades: list = field(default_factory=list)
    current_datetime: datetime = None

class BaseStrategy(ABC):
    """策略基类，用户策略需继承此类"""
    
    # 策略参数（子类可覆盖）
    parameters: Dict[str, Any] = {}
    
    def __init__(self, context: StrategyContext):
        self.context = context
        self._orders = []
        self._data_feed: Optional[DataFeed] = None
    
    def set_data_feed(self, data_feed: "DataFeed"):
        """注入数据源（由引擎调用）"""
        self._data_feed = data_feed
    
    @abstractmethod
    def initialize(self):
        """策略初始化，设置参数、指标等"""
        pass
    
    @abstractmethod
    def on_bar(self, bar: "Bar"):
        """每根K线完成时调用"""
        pass
    
    def on_order(self, order: "Order"):
        """订单状态更新时调用"""
        pass
    
    def on_trade(self, trade: dict):
        """成交时调用"""
        pass
    
    # --- 交易接口 ---
    
    def buy(self, symbol: str, exchange: str, price: float, volume: int, 
            order_type: "OrderType" = None) -> "Order":
        """买入"""
        pass
    
    def sell(self, symbol: str, exchange: str, price: float, volume: int,
             order_type: "OrderType" = None) -> "Order":
        """卖出"""
        pass
    
    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        pass
    
    # --- 查询接口 ---
    
    def get_position(self, symbol: str, exchange: str) -> Optional[Position]:
        """获取持仓"""
        key = f"{symbol}.{exchange}"
        return self.context.positions.get(key)
    
    def get_cash(self) -> float:
        """获取可用资金"""
        return self.context.cash
    
    def get_current_bar(self) -> Optional["Bar"]:
        """获取当前K线"""
        return self._data_feed.current_bar if self._data_feed else None
```

### 1.3 实现数据接口

**文件**：`packages/strategy-sdk/src/strategy_sdk/data.py`

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Iterator
import pandas as pd
import numpy as np

@dataclass
class Bar:
    """K线数据"""
    symbol: str
    exchange: str
    datetime: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    amount: float = 0.0
    open_interest: int = 0
    
    @property
    def key(self) -> str:
        return f"{self.symbol}.{self.exchange}"

class DataFeed:
    """数据供给器"""
    
    def __init__(self, data: pd.DataFrame, symbol: str, exchange: str):
        """
        Args:
            data: DataFrame with columns [open, high, low, close, volume, ...]
                  indexed by datetime
        """
        self.data = data.sort_index()
        self.symbol = symbol
        self.exchange = exchange
        self._index = 0
        self.current_bar: Optional[Bar] = None
    
    def reset(self):
        """重置到起始位置"""
        self._index = 0
        self.current_bar = None
    
    def has_next(self) -> bool:
        return self._index < len(self.data)
    
    def next(self) -> Bar:
        """获取下一根K线"""
        if not self.has_next():
            raise StopIteration
        
        row = self.data.iloc[self._index]
        self._index += 1
        
        self.current_bar = Bar(
            symbol=self.symbol,
            exchange=self.exchange,
            datetime=row.name if hasattr(row, 'name') else row['time'],
            open=float(row['open']),
            high=float(row['high']),
            low=float(row['low']),
            close=float(row['close']),
            volume=int(row['volume']),
            amount=float(row.get('amount', 0)),
        )
        return self.current_bar
    
    def get_history(self, count: int) -> pd.DataFrame:
        """获取最近N根K线"""
        if self._index < count:
            return self.data.iloc[:self._index]
        return self.data.iloc[self._index - count:self._index]
    
    def __iter__(self) -> Iterator[Bar]:
        self.reset()
        return self
    
    def __next__(self) -> Bar:
        if not self.has_next():
            raise StopIteration
        return self.next()
```

### 1.4 实现订单模块

**文件**：`packages/strategy-sdk/src/strategy_sdk/order.py`

```python
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
import uuid

class OrderType(Enum):
    LIMIT = "limit"
    MARKET = "market"

class OrderDirection(Enum):
    BUY = "buy"
    SELL = "sell"

class OrderStatus(Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"

@dataclass
class Order:
    """订单"""
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    symbol: str = ""
    exchange: str = ""
    direction: OrderDirection = OrderDirection.BUY
    order_type: OrderType = OrderType.LIMIT
    price: float = 0.0
    volume: int = 0
    traded_volume: int = 0
    traded_amount: float = 0.0
    status: OrderStatus = OrderStatus.PENDING
    submit_time: datetime = None
    trade_time: Optional[datetime] = None
    message: str = ""
    
    @property
    def key(self) -> str:
        return f"{self.symbol}.{self.exchange}"
    
    @property
    def remaining_volume(self) -> int:
        return self.volume - self.traded_volume
    
    @property
    def is_active(self) -> bool:
        return self.status in (OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIALLY_FILLED)
```

### 1.5 实现策略引擎

**文件**：`packages/strategy-sdk/src/strategy_sdk/engine.py`

```python
from typing import Dict, List, Optional
import pandas as pd
from .base import BaseStrategy, StrategyContext, Position
from .data import DataFeed, Bar
from .order import Order, OrderType, OrderDirection, OrderStatus

class StrategyEngine:
    """策略执行引擎"""
    
    def __init__(
        self,
        strategy_class: type,
        parameters: dict,
        capital: float,
        commission_rate: float = 0.0003,
        stamp_duty_rate: float = 0.001,
        slippage: float = 0.0,
    ):
        self.strategy_class = strategy_class
        self.parameters = parameters
        self.context = StrategyContext(
            strategy_name=strategy_class.__name__,
            capital=capital,
            commission_rate=commission_rate,
            stamp_duty_rate=stamp_duty_rate,
            slippage=slippage,
        )
        self.context.cash = capital
        
        self._data_feeds: Dict[str, DataFeed] = {}
        self._strategy: Optional[BaseStrategy] = None
        self._orders: Dict[str, Order] = {}
        self._trades: List[dict] = []
        self._equity_curve: List[dict] = []
    
    def add_data(self, symbol: str, exchange: str, data: pd.DataFrame):
        """添加数据源"""
        self._data_feeds[f"{symbol}.{exchange}"] = DataFeed(data, symbol, exchange)
    
    def run(self) -> dict:
        """运行回测"""
        # 创建策略实例
        self._strategy = self.strategy_class(self.context)
        self._strategy.parameters = self.parameters
        self._strategy.set_data_feed(next(iter(self._data_feeds.values())))
        self._strategy.initialize()
        
        # 主循环：遍历所有K线
        # 简化版：单标的回测
        primary_feed = next(iter(self._data_feeds.values()))
        
        while primary_feed.has_next():
            bar = primary_feed.next()
            self.context.current_datetime = bar.datetime
            
            # 处理到期订单（T+1检查等）
            self._process_orders(bar)
            
            # 调用策略
            self._strategy.on_bar(bar)
            
            # 处理策略生成的订单
            self._process_new_orders(bar)
            
            # 记录权益
            self._record_equity(bar)
        
        return self._generate_result()
    
    def _process_orders(self, bar: Bar):
        """处理订单（撮合、T+1、涨跌停检查）"""
        for order in list(self._orders.values()):
            if not order.is_active:
                continue
            
            # 检查涨跌停
            if self._is_limit_locked(bar):
                if order.direction == OrderDirection.BUY and bar.close >= bar.open * 1.1:
                    order.status = OrderStatus.REJECTED
                    order.message = "涨停，买入失败"
                    continue
                if order.direction == OrderDirection.SELL and bar.close <= bar.open * 0.9:
                    order.status = OrderStatus.REJECTED
                    order.message = "跌停，卖出失败"
                    continue
            
            # 撮合逻辑
            if order.order_type == OrderType.MARKET:
                trade_price = bar.open * (1 + self.context.slippage if order.direction == OrderDirection.BUY else 1 - self.context.slippage)
            else:
                trade_price = order.price
            
            # 检查T+1
            if order.direction == OrderDirection.SELL:
                pos = self.context.positions.get(order.key)
                if pos and pos.available_volume < order.volume:
                    order.status = OrderStatus.REJECTED
                    order.message = "T+1限制，无可卖持仓"
                    continue
            
            # 执行成交
            self._execute_trade(order, trade_price, bar.datetime)
    
    def _process_new_orders(self, bar: Bar):
        """处理策略新生成的订单"""
        for order in self._strategy._orders:
            if order.order_id not in self._orders:
                self._orders[order.order_id] = order
    
    def _execute_trade(self, order: Order, price: float, time: datetime):
        """执行成交"""
        cost = price * order.volume
        commission = cost * self.context.commission_rate
        stamp_duty = cost * self.context.stamp_duty_rate if order.direction == OrderDirection.SELL else 0
        
        total_cost = cost + commission + stamp_duty
        
        if order.direction == OrderDirection.BUY:
            if self.context.cash < total_cost:
                order.status = OrderStatus.REJECTED
                order.message = "资金不足"
                return
            
            self.context.cash -= total_cost
            
            # 更新持仓
            pos = self.context.positions.get(order.key)
            if not pos:
                pos = Position(symbol=order.symbol, exchange=order.exchange)
                self.context.positions[order.key] = pos
            
            pos.volume += order.volume
            pos.today_volume += order.volume
            pos.avg_cost = (pos.avg_cost * (pos.volume - order.volume) + cost) / pos.volume
        
        else:  # SELL
            pos = self.context.positions.get(order.key)
            if not pos or pos.available_volume < order.volume:
                order.status = OrderStatus.REJECTED
                order.message = "持仓不足"
                return
            
            self.context.cash += cost - commission - stamp_duty
            
            pos.volume -= order.volume
            pos.yesterday_volume = max(0, pos.yesterday_volume - order.volume)
            pos.today_volume = max(0, pos.today_volume - order.volume)
        
        order.traded_volume = order.volume
        order.traded_amount = cost
        order.status = OrderStatus.FILLED
        order.trade_time = time
        
        trade_record = {
            "time": time,
            "symbol": order.symbol,
            "exchange": order.exchange,
            "direction": order.direction.value,
            "price": price,
            "volume": order.volume,
            "amount": cost,
            "commission": commission,
            "stamp_duty": stamp_duty,
        }
        self._trades.append(trade_record)
        self._strategy.on_trade(trade_record)
    
    def _is_limit_locked(self, bar: Bar) -> bool:
        """检查是否涨跌停锁定"""
        # 简化实现：开盘即涨停/跌停
        if bar.open >= bar.open * 1.095:  # 涨停
            return True
        if bar.open <= bar.open * 0.905:  # 跌停
            return True
        return False
    
    def _record_equity(self, bar: Bar):
        """记录权益曲线"""
        total_value = self.context.cash
        for pos in self.context.positions.values():
            if pos.key == bar.key:
                total_value += pos.volume * bar.close
        
        self._equity_curve.append({
            "datetime": bar.datetime,
            "cash": self.context.cash,
            "total_value": total_value,
            "close": bar.close,
        })
    
    def _generate_result(self) -> dict:
        """生成回测结果"""
        if not self._equity_curve:
            return {}
        
        equity = pd.DataFrame(self._equity_curve)
        initial_capital = self.context.capital
        final_value = equity['total_value'].iloc[-1]
        
        # 计算绩效指标
        returns = equity['total_value'].pct_change().dropna()
        
        total_return = (final_value / initial_capital - 1) * 100
        annual_return = total_return  # 简化
        volatility = returns.std() * (252 ** 0.5) * 100
        sharpe_ratio = (annual_return / volatility) if volatility > 0 else 0
        max_drawdown = self._calculate_max_drawdown(equity['total_value'])
        
        return {
            "strategy_name": self.context.strategy_name,
            "parameters": self.parameters,
            "initial_capital": initial_capital,
            "final_value": final_value,
            "total_return": total_return,
            "annual_return": annual_return,
            "volatility": volatility,
            "sharpe_ratio": sharpe_ratio,
            "max_drawdown": max_drawdown,
            "total_trades": len(self._trades),
            "win_rate": self._calculate_win_rate(),
            "trades": self._trades,
            "equity_curve": equity.to_dict('records'),
        }
    
    def _calculate_max_drawdown(self, equity_series: pd.Series) -> float:
        """计算最大回撤"""
        rolling_max = equity_series.expanding().max()
        drawdowns = (rolling_max - equity_series) / rolling_max
        return float(drawdowns.max() * 100)
    
    def _calculate_win_rate(self) -> float:
        """计算胜率"""
        if not self._trades:
            return 0.0
        
        # 简化：按单笔交易盈亏计算
        winning_trades = sum(1 for t in self._trades if t['direction'] == 'sell')
        return winning_trades / len(self._trades) * 100 if self._trades else 0.0
```

### 1.6 添加技术指标工具

**文件**：`packages/strategy-sdk/src/strategy_sdk/indicators.py`

```python
import pandas as pd
import numpy as np

def SMA(series: pd.Series, period: int) -> pd.Series:
    """简单移动平均"""
    return series.rolling(window=period).mean()

def EMA(series: pd.Series, period: int) -> pd.Series:
    """指数移动平均"""
    return series.ewm(span=period, adjust=False).mean()

def RSI(series: pd.Series, period: int = 14) -> pd.Series:
    """相对强弱指标"""
    delta = series.diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def MACD(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    """MACD指标"""
    ema_fast = EMA(series, fast)
    ema_slow = EMA(series, slow)
    macd_line = ema_fast - ema_slow
    signal_line = EMA(macd_line, signal)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram

def BOLL(series: pd.Series, period: int = 20, std_dev: float = 2.0):
    """布林带"""
    middle = SMA(series, period)
    std = series.rolling(window=period).std()
    upper = middle + std_dev * std
    lower = middle - std_dev * std
    return upper, middle, lower
```

### 1.7 编写 SDK 单元测试

**文件**：`packages/strategy-sdk/tests/test_engine.py`

```python
import pytest
import pandas as pd
from datetime import datetime, timedelta
from strategy_sdk import BaseStrategy, StrategyEngine, Bar, OrderType

class TestStrategy(BaseStrategy):
    """简单双均线策略用于测试"""
    parameters = {"fast_period": 5, "slow_period": 20}
    
    def initialize(self):
        pass
    
    def on_bar(self, bar: Bar):
        # 简单逻辑：始终不操作
        pass

def test_strategy_engine_basic():
    """测试引擎基本运行"""
    # 生成模拟数据
    dates = pd.date_range("2024-01-01", periods=100, freq="D")
    data = pd.DataFrame({
        "open": 10.0 + (range(100)),
        "high": 10.5 + (range(100)),
        "low": 9.5 + (range(100)),
        "close": 10.0 + (range(100)),
        "volume": 1000000,
    }, index=dates)
    
    engine = StrategyEngine(
        strategy_class=TestStrategy,
        parameters={"fast_period": 5, "slow_period": 20},
        capital=100000,
    )
    engine.add_data("000001", "SZ", data)
    
    result = engine.run()
    
    assert result["initial_capital"] == 100000
    assert "total_return" in result
    assert "sharpe_ratio" in result
```

---

## Task 2: Vn.py 回测引擎封装 (services/backtest)

### 2.1 创建 Backtest 服务结构

**目录结构**：
```
services/backtest/
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── vn_engine.py       # Vn.py 封装
│   │   ├── gateway.py         # 自定义网关
│   │   └── optimizer.py       # 参数优化器
│   ├── models/
│   │   ├── __init__.py
│   │   └── backtest.py        # 回测任务模型
│   ├── repositories/
│   │   ├── __init__.py
│   │   └── backtest_repo.py   # 结果存储
│   └── services/
│       ├── __init__.py
│       └── backtest_service.py
├── tests/
│   └── test_engine.py
├── requirements.txt
└── setup.py
```

### 2.2 配置和依赖

**文件**：`services/backtest/requirements.txt`

```
fastapi>=0.109.0
sqlalchemy[asyncio]>=2.0.25
asyncpg>=0.29.0
pandas>=2.0.0
numpy>=1.24.0
vnpy>=6.0.0
celery>=5.3.0
redis>=5.0.0
psycopg2-binary>=2.9.9
```

**文件**：`services/backtest/src/config.py`

```python
from pydantic_settings import BaseSettings

class BacktestSettings(BaseSettings):
    DEBUG: bool = True
    
    # Database
    POSTGRES_USER: str = "quant"
    POSTGRES_PASSWORD: str = "quant_password"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "quant_platform"
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # Backtest defaults
    DEFAULT_COMMISSION_RATE: float = 0.0003
    DEFAULT_STAMP_DUTY_RATE: float = 0.001
    DEFAULT_SLIPPAGE: float = 0.0
    
    @property
    def database_url(self) -> str:
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
    
    class Config:
        env_file = ".env"

settings = BacktestSettings()
```

### 2.3 Vn.py 引擎封装

**文件**：`services/backtest/src/engine/vn_engine.py`

```python
from typing import Dict, Optional, Type
from datetime import datetime
import pandas as pd

from vnpy.trader.engine import MainEngine
from vnpy.trader.event import Event
from vnpy.event import EventEngine
from vnpy.chart import ChartWidget

from .gateway import BacktestGateway
from ..models.backtest import BacktestTask, BacktestResult

class VnBacktestEngine:
    """Vn.py 回测引擎封装"""
    
    def __init__(self):
        self.event_engine = EventEngine()
        self.main_engine = MainEngine(self.event_engine)
        self.gateway = BacktestGateway(self.event_engine)
        self.main_engine.add_gateway(self.gateway)
        
        self._task: Optional[BacktestTask] = None
        self._result: Optional[BacktestResult] = None
    
    def setup(
        self,
        task: BacktestTask,
        data: pd.DataFrame,
    ):
        """配置回测引擎"""
        self._task = task
        
        # 设置回测参数
        self.gateway.set_parameters(
            symbol=task.symbol,
            exchange=task.exchange,
            start_date=task.start_date,
            end_date=task.end_date,
            capital=task.capital,
            commission_rate=task.commission_rate,
            stamp_duty_rate=task.stamp_duty_rate,
            slippage=task.slippage,
            data=data,
        )
        
        # 设置A股规则
        self.gateway.set_a_share_rules(
            t_plus_1=True,
            price_limit=True,
            min_trade_volume=100,
        )
    
    def run_strategy(self, strategy_class: Type) -> BacktestResult:
        """运行策略回测"""
        # 加载策略
        self.main_engine.add_strategy(
            strategy_class,
            self.gateway.vt_symbol,
            self._task.parameters,
        )
        
        # 启动回测
        self.main_engine.start_backtest()
        
        # 等待回测完成
        self.main_engine.join()
        
        # 收集结果
        self._result = self.gateway.get_result()
        return self._result
    
    def close(self):
        """关闭引擎"""
        self.main_engine.close()
```

### 2.4 自定义回测网关（A股规则）

**文件**：`services/backtest/src/engine/gateway.py`

```python
from typing import Dict, Optional
from datetime import datetime
import pandas as pd
from dataclasses import dataclass, field

from vnpy.trader.gateway import BaseGateway
from vnpy.trader.object import (
    TickData,
    BarData,
    TradeData,
    OrderData,
    ContractData,
    HistoryRequest,
)
from vnpy.trader.constant import Exchange, Interval
from vnpy.trader.event import Event

from vnpy.event import EventEngine

@dataclass
class AShareRules:
    """A股规则配置"""
    t_plus_1: bool = True           # T+1交易
    price_limit: bool = True         # 涨跌停限制
    price_limit_ratio: float = 0.10  # 涨跌停幅度 10%
    min_trade_volume: int = 100      # 最小交易手数
    commission_rate: float = 0.0003  # 手续费率
    stamp_duty_rate: float = 0.001   # 印花税率（卖出）
    transfer_fee_rate: float = 0.00002  # 过户费率

class BacktestGateway(BaseGateway):
    """A股回测网关"""
    
    default_setting = {}
    
    def __init__(self, event_engine: EventEngine, gateway_name: str = "ASHARE_BACKTEST"):
        super().__init__(event_engine, gateway_name)
        
        self.vt_symbol: str = ""
        self.data: pd.DataFrame = None
        self.rules = AShareRules()
        
        self._orders: Dict[str, OrderData] = {}
        self._trades: list = []
        self._positions: Dict[str, dict] = {}
        
        self._current_datetime: datetime = None
        self._order_id: int = 1
        self._trade_id: int = 1
    
    def set_parameters(
        self,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime,
        capital: float,
        commission_rate: float,
        stamp_duty_rate: float,
        slippage: float,
        data: pd.DataFrame,
    ):
        """设置回测参数"""
        self.vt_symbol = f"{symbol}.{exchange}"
        self.data = data
        self.rules.commission_rate = commission_rate
        self.rules.stamp_duty_rate = stamp_duty_rate
        self._capital = capital
    
    def set_a_share_rules(self, **kwargs):
        """配置A股规则"""
        for key, value in kwargs.items():
            if hasattr(self.rules, key):
                setattr(self.rules, key, value)
    
    def connect(self, setting: dict):
        """连接网关"""
        self.write_log("A股回测网关已连接")
    
    def start(self):
        """启动回测"""
        for idx, row in enumerate(self.data.iterrows()):
            dt, data = row
            self._current_datetime = dt.to_pydatetime() if hasattr(dt, 'to_pydatetime') else dt
            
            # 生成Bar
            bar = self._create_bar(data)
            self.on_bar(bar)
            
            # 处理订单
            self._match_orders(bar)
            
            # 发送事件
            event = Event(Event.EVENT_BAR, bar)
            self.event_engine.put(event)
    
    def _create_bar(self, row) -> BarData:
        """从数据行创建Bar"""
        return BarData(
            symbol=self.vt_symbol.split(".")[0],
            exchange=Exchange(self.vt_symbol.split(".")[1]),
            datetime=self._current_datetime,
            interval=Interval.DAILY,
            open_price=float(row["open"]),
            high_price=float(row["high"]),
            low_price=float(row["low"]),
            close_price=float(row["close"]),
            volume=float(row["volume"]),
            gateway_name=self.gateway_name,
        )
    
    def _match_orders(self, bar: BarData):
        """撮合订单"""
        for order in list(self._orders.values()):
            if not order.is_active():
                continue
            
            # 检查涨跌停
            if self.rules.price_limit:
                if order.direction.value == "多" and bar.open_price >= bar.open_price * (1 + self.rules.price_limit_ratio):
                    order.status = Status.REJECTED
                    continue
                if order.direction.value == "空" and bar.open_price <= bar.open_price * (1 - self.rules.price_limit_ratio):
                    order.status = Status.REJECTED
                    continue
            
            # 检查T+1
            if self.rules.t_plus_1 and order.direction.value == "空":
                pos = self._positions.get(order.vt_symbol, {})
                available = pos.get("yesterday", 0)
                if available < order.volume:
                    order.status = Status.REJECTED
                    continue
            
            # 撮合
            if self._can_match(order, bar):
                self._execute_trade(order, bar)
    
    def _can_match(self, order: OrderData, bar: BarData) -> bool:
        """判断是否可以撮合"""
        if order.type == OrderType.LIMIT:
            if order.direction.value == "多":
                return bar.low_price <= order.price
            else:
                return bar.high_price >= order.price
        return True  # 市价单总是可以撮合
    
    def _execute_trade(self, order: OrderData, bar: BarData):
        """执行成交"""
        trade_price = order.price
        
        # 计算费用
        volume = order.volume
        turnover = trade_price * volume
        commission = turnover * self.rules.commission_rate
        stamp_duty = turnover * self.rules.stamp_duty_rate if order.direction.value == "空" else 0
        
        # 创建成交记录
        trade = TradeData(
            symbol=order.symbol,
            exchange=order.exchange,
            orderid=order.orderid,
            tradeid=str(self._trade_id),
            datetime=self._current_datetime,
            price=trade_price,
            volume=volume,
            amount=turnover,
            commission=commission,
            gateway_name=self.gateway_name,
        )
        
        self._trades.append(trade)
        self._trade_id += 1
        
        # 更新订单状态
        order.traded_volume = order.volume
        order.status = Status.ALL_TRADED
        order.price = trade_price
        
        # 更新持仓
        self._update_position(order, volume)
        
        # 发送事件
        event = Event(Event.EVENT_TRADE, trade)
        self.event_engine.put(event)
        
        event = Event(Event.EVENT_ORDER, order)
        self.event_engine.put(event)
    
    def _update_position(self, order: OrderData, volume: int):
        """更新持仓"""
        pos = self._positions.get(order.vt_symbol, {"today": 0, "yesterday": 0, "volume": 0})
        
        if order.direction.value == "多":
            pos["today"] += volume
            pos["volume"] += volume
        else:
            pos["yesterday"] -= volume
            pos["volume"] -= volume
        
        self._positions[order.vt_symbol] = pos
    
    def send_order(self, req) -> str:
        """发送订单"""
        order = OrderData(
            symbol=req.symbol,
            exchange=req.exchange,
            orderid=str(self._order_id),
            type=req.type,
            direction=req.direction,
            price=req.price,
            volume=req.volume,
            traded_volume=0,
            status=Status.SUBMITTING,
            datetime=self._current_datetime,
            gateway_name=self.gateway_name,
        )
        
        self._orders[order.orderid] = order
        self._order_id += 1
        
        event = Event(Event.EVENT_ORDER, order)
        self.event_engine.put(event)
        
        return order.orderid
    
    def cancel_order(self, req):
        """撤单"""
        order = self._orders.get(req.orderid)
        if order and order.is_active():
            order.status = Status.CANCELLED
            event = Event(Event.EVENT_ORDER, order)
            self.event_engine.put(event)
    
    def query_account(self):
        """查询账户"""
        pass
    
    def query_position(self):
        """查询持仓"""
        pass
    
    def close(self):
        """关闭网关"""
        pass
    
    def get_result(self) -> dict:
        """获取回测结果"""
        return {
            "trades": self._trades,
            "orders": self._orders,
            "positions": self._positions,
        }
    
    def write_log(self, msg: str):
        """写日志"""
        event = Event(Event.EVENT_LOG, {"msg": msg, "time": self._current_datetime})
        self.event_engine.put(event)
```

### 2.5 回测任务模型

**文件**：`services/backtest/src/models/backtest.py`

```python
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, JSON, Enum as SQLEnum, Numeric
from sqlalchemy.dialects.postgresql import TIMESTAMP
import enum

from ..database import Base

class BacktestStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    STOPPED = "stopped"

class BacktestTask(Base):
    """回测任务"""
    __tablename__ = "backtest_tasks"
    __table_args__ = {"schema": "backtest"}
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    
    # 策略信息
    strategy_class = Column(String(200), nullable=False)  # 策略类全路径
    strategy_file = Column(String(500))  # 策略文件路径
    parameters = Column(JSON, default=dict)  # 策略参数
    
    # 回测配置
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    capital = Column(Numeric(20, 2), nullable=False, default=100000)
    commission_rate = Column(Float, default=0.0003)
    stamp_duty_rate = Column(Float, default=0.001)
    slippage = Column(Float, default=0.0)
    
    # 状态
    status = Column(SQLEnum(BacktestStatus), default=BacktestStatus.PENDING)
    progress = Column(Float, default=0.0)
    
    # 结果
    result = Column(JSON)  # 回测结果
    metrics = Column(JSON)  # 绩效指标
    
    # 任务控制
    celery_task_id = Column(String(100))
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    error_message = Column(Text)
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

class BacktestResult(Base):
    """回测结果存储"""
    __tablename__ = "backtest_results"
    __table_args__ = {"schema": "backtest"}
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, nullable=False)  # 关联 backtest_tasks.id
    
    # 绩效指标
    total_return = Column(Float)
    annual_return = Column(Float)
    volatility = Column(Float)
    sharpe_ratio = Column(Float)
    max_drawdown = Column(Float)
    win_rate = Column(Float)
    total_trades = Column(Integer)
    winning_trades = Column(Integer)
    losing_trades = Column(Integer)
    avg_win = Column(Float)
    avg_loss = Column(Float)
    profit_factor = Column(Float)
    
    # 详细数据
    equity_curve = Column(JSON)  # 权益曲线
    trades = Column(JSON)        # 成交明细
    daily_returns = Column(JSON) # 每日收益
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
```

### 2.6 数据库初始化

**文件**：`infrastructure/docker/init-db/03-backtest-schema.sql`

```sql
-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Backtest schema
CREATE SCHEMA IF NOT EXISTS backtest;

-- Backtest tasks table
CREATE TABLE backtest.backtest_tasks (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    strategy_class VARCHAR(200) NOT NULL,
    strategy_file VARCHAR(500),
    parameters JSONB DEFAULT '{}',
    symbol VARCHAR(20) NOT NULL,
    exchange VARCHAR(10) NOT NULL,
    start_date TIMESTAMP NOT NULL,
    end_date TIMESTAMP NOT NULL,
    capital NUMERIC(20, 2) NOT NULL DEFAULT 100000,
    commission_rate FLOAT DEFAULT 0.0003,
    stamp_duty_rate FLOAT DEFAULT 0.001,
    slippage FLOAT DEFAULT 0.0,
    status VARCHAR(20) DEFAULT 'pending',
    progress FLOAT DEFAULT 0.0,
    result JSONB,
    metrics JSONB,
    celery_task_id VARCHAR(100),
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    error_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Backtest results table
CREATE TABLE backtest.backtest_results (
    id SERIAL PRIMARY KEY,
    task_id INTEGER NOT NULL REFERENCES backtest.backtest_tasks(id),
    total_return FLOAT,
    annual_return FLOAT,
    volatility FLOAT,
    sharpe_ratio FLOAT,
    max_drawdown FLOAT,
    win_rate FLOAT,
    total_trades INTEGER,
    winning_trades INTEGER,
    losing_trades INTEGER,
    avg_win FLOAT,
    avg_loss FLOAT,
    profit_factor FLOAT,
    equity_curve JSONB,
    trades JSONB,
    daily_returns JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_backtest_tasks_status ON backtest.backtest_tasks(status);
CREATE INDEX idx_backtest_results_task_id ON backtest.backtest_results(task_id);
```

---

## Task 3: 实现 A股规则引擎

### 3.1 创建规则引擎

**文件**：`services/backtest/src/engine/rules.py`

```python
from dataclasses import dataclass
from datetime import datetime, time
from typing import Optional, Tuple
import pandas as pd

@dataclass
class TradingLimit:
    """交易限制"""
    max_position_pct: float = 0.20      # 单股最大仓位 20%
    max_total_position_pct: float = 0.95 # 总仓位上限 95%
    min_cash_reserve: float = 0.05      # 最小现金保留 5%
    max_single_trade_volume: int = None # 单笔最大交易量

class AShareRuleEngine:
    """A股规则引擎"""
    
    def __init__(self):
        self.trading_hours = {
            "morning": (time(9, 30), time(11, 30)),
            "afternoon": (time(13, 0), time(15, 0)),
        }
        self.settlement_cycle = 1  # T+1
        self.price_limit_ratio = 0.10  # 10% 涨跌停
        self.min_trade_volume = 100  # 1手=100股
        self.tick_size = 0.01  # 最小价格变动
    
    def check_trading_time(self, dt: datetime) -> bool:
        """检查是否在交易时间内"""
        t = dt.time()
        return (
            (self.trading_hours["morning"][0] <= t <= self.trading_hours["morning"][1]) or
            (self.trading_hours["afternoon"][0] <= t <= self.trading_hours["afternoon"][1])
        )
    
    def check_price_limit(
        self, 
        price: float, 
        prev_close: float, 
        direction: str
    ) -> Tuple[bool, str]:
        """
        检查涨跌停限制
        Returns: (can_trade, reason)
        """
        limit_up = prev_close * (1 + self.price_limit_ratio)
        limit_down = prev_close * (1 - self.price_limit_ratio)
        
        if direction == "buy" and price >= limit_up:
            return False, "涨停，无法买入"
        if direction == "sell" and price <= limit_down:
            return False, "跌停，无法卖出"
        
        return True, ""
    
    def check_t_plus_1(
        self, 
        symbol: str, 
        volume: int, 
        position: dict
    ) -> Tuple[bool, str]:
        """
        检查T+1限制
        Returns: (can_sell, reason)
        """
        available = position.get("yesterday_volume", 0)
        if volume > available:
            return False, f"T+1限制：可卖{available}股，请求{volume}股"
        return True, ""
    
    def check_min_trade_volume(self, volume: int) -> Tuple[bool, str]:
        """检查最小交易量"""
        if volume <= 0:
            return False, "交易量必须大于0"
        if volume % self.min_trade_volume != 0:
            return False, f"交易量必须是{self.min_trade_volume}的整数倍"
        return True, ""
    
    def calculate_cost(
        self,
        price: float,
        volume: int,
        direction: str,
        commission_rate: float = 0.0003,
        stamp_duty_rate: float = 0.001,
        transfer_fee_rate: float = 0.00002,
        min_commission: float = 5.0,
    ) -> dict:
        """计算交易成本"""
        turnover = price * volume
        commission = max(turnover * commission_rate, min_commission)
        transfer_fee = turnover * transfer_fee_rate
        stamp_duty = turnover * stamp_duty_rate if direction == "sell" else 0
        
        total_cost = commission + transfer_fee + stamp_duty
        
        return {
            "turnover": turnover,
            "commission": commission,
            "transfer_fee": transfer_fee,
            "stamp_duty": stamp_duty,
            "total_cost": total_cost,
        }
    
    def apply_trading_limits(
        self,
        volume: int,
        price: float,
        cash: float,
        position_value: float,
        total_assets: float,
        limits: TradingLimit,
    ) -> Tuple[int, str]:
        """应用交易限制"""
        # 检查单股最大仓位
        proposed_position_value = volume * price
        if proposed_position_value / total_assets > limits.max_position_pct:
            max_volume = int(total_assets * limits.max_position_pct / price)
            return max_volume, f"超过单股最大仓位限制，调整为{max_volume}股"
        
        # 检查总仓位
        new_total_position = position_value + proposed_position_value
        if new_total_position / total_assets > limits.max_total_position_pct:
            max_volume = int((total_assets * limits.max_total_position_pct - position_value) / price)
            return max_volume, f"超过总仓位限制，调整为{max_volume}股"
        
        # 检查现金
        required_cash = price * volume * (1 + 0.001)  # 预留手续费
        if required_cash > cash:
            max_volume = int(cash / (price * 1.001))
            return max_volume, f"资金不足，调整为{max_volume}股"
        
        return volume, ""
    
    def get_valid_volume(self, volume: int) -> int:
        """获取合法的交易量"""
        # 向下取整到100的倍数
        return (volume // self.min_trade_volume) * self.min_trade_volume
```

---

## Task 4: 实现回测任务管理

### 4.1 Celery 回测任务

**文件**：`apps/worker/src/tasks.py` (追加)

```python
from .celery_app import app, settings
from services.backtest.src.engine import VnBacktestEngine
from services.backtest.src.models import BacktestTask, BacktestStatus
from services.backtest.src.repositories import BacktestRepository
import importlib
import traceback

@app.task(bind=True, max_retries=1)
def run_backtest(self, task_id: int):
    """执行回测任务"""
    try:
        # 更新状态
        repo = BacktestRepository()
        task = repo.get_task(task_id)
        task.status = BacktestStatus.RUNNING
        task.celery_task_id = self.request.id
        repo.save_task(task)
        
        # 加载策略类
        module = importlib.import_module(task.strategy_class.rsplit(".", 1)[0])
        strategy_class = getattr(module, task.strategy_class.rsplit(".", 1)[1])
        
        # 获取数据
        from services.market_data.src.services import MarketDataService
        market_service = MarketDataService()
        data = market_service.get_ohlcv(
            task.symbol, 
            task.exchange,
            task.start_date, 
            task.end_date,
        )
        
        # 运行回测
        engine = VnBacktestEngine()
        engine.setup(task, data)
        result = engine.run_strategy(strategy_class)
        engine.close()
        
        # 保存结果
        task.status = BacktestStatus.COMPLETED
        task.result = result
        task.metrics = calculate_metrics(result)
        repo.save_task(task)
        repo.save_result(task.id, task.metrics)
        
        return {"status": "completed", "task_id": task_id, "metrics": task.metrics}
        
    except Exception as exc:
        task.status = BacktestStatus.FAILED
        task.error_message = traceback.format_exc()
        repo.save_task(task)
        return {"status": "failed", "task_id": task_id, "error": str(exc)}

@app.task
def stop_backtest(task_id: int):
    """停止回测任务"""
    repo = BacktestRepository()
    task = repo.get_task(task_id)
    
    if task.celery_task_id:
        app.control.revoke(task.celery_task_id, terminate=True)
    
    task.status = BacktestStatus.STOPPED
    repo.save_task(task)
    return {"status": "stopped", "task_id": task_id}

def calculate_metrics(result: dict) -> dict:
    """计算绩效指标"""
    # ... 指标计算逻辑
    pass
```

### 4.2 回测服务层

**文件**：`services/backtest/src/services/backtest_service.py`

```python
from typing import List, Optional, Dict, Any
from datetime import datetime
import asyncio

from ..models.backtest import BacktestTask, BacktestStatus, BacktestResult
from ..repositories.backtest_repo import BacktestRepository
from ..engine.rules import AShareRuleEngine

class BacktestService:
    """回测业务服务"""
    
    def __init__(self):
        self.repo = BacktestRepository()
        self.rule_engine = AShareRuleEngine()
    
    async def create_task(
        self,
        name: str,
        strategy_class: str,
        symbol: str,
        exchange: str,
        start_date: datetime,
        end_date: datetime,
        capital: float,
        parameters: Optional[Dict] = None,
        commission_rate: float = 0.0003,
        stamp_duty_rate: float = 0.001,
        description: str = "",
    ) -> BacktestTask:
        """创建回测任务"""
        task = BacktestTask(
            name=name,
            description=description,
            strategy_class=strategy_class,
            symbol=symbol,
            exchange=exchange,
            start_date=start_date,
            end_date=end_date,
            capital=capital,
            parameters=parameters or {},
            commission_rate=commission_rate,
            stamp_duty_rate=stamp_duty_rate,
            status=BacktestStatus.PENDING,
        )
        return await self.repo.save_task(task)
    
    async def get_task(self, task_id: int) -> Optional[BacktestTask]:
        """获取任务"""
        return await self.repo.get_task(task_id)
    
    async def list_tasks(
        self,
        status: Optional[BacktestStatus] = None,
        limit: int = 50,
    ) -> List[BacktestTask]:
        """列出任务"""
        return await self.repo.list_tasks(status=status, limit=limit)
    
    async def delete_task(self, task_id: int) -> bool:
        """删除任务"""
        return await self.repo.delete_task(task_id)
    
    async def get_result(self, task_id: int) -> Optional[BacktestResult]:
        """获取回测结果"""
        return await self.repo.get_result(task_id)
    
    def validate_task_params(self, params: dict) -> Tuple[bool, str]:
        """验证任务参数"""
        if params.get("capital", 0) <= 0:
            return False, "资金必须大于0"
        if params.get("start_date") >= params.get("end_date"):
            return False, "开始时间必须早于结束时间"
        if params.get("commission_rate", 0) < 0:
            return False, "手续费率不能为负"
        return True, ""
```

### 4.3 回测仓库

**文件**：`services/backtest/src/repositories/backtest_repo.py`

```python
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from sqlalchemy.orm import selectinload

from ..models.backtest import BacktestTask, BacktestResult, BacktestStatus
from ..database import get_db

class BacktestRepository:
    """回测数据访问层"""
    
    def __init__(self):
        self.db = get_db()
    
    async def save_task(self, task: BacktestTask) -> BacktestTask:
        """保存任务"""
        async for session in self.db:
            if task.id:
                session.merge(task)
            else:
                session.add(task)
            await session.commit()
            await session.refresh(task)
            return task
    
    async def get_task(self, task_id: int) -> Optional[BacktestTask]:
        """获取任务"""
        async for session in self.db:
            result = await session.execute(
                select(BacktestTask).where(BacktestTask.id == task_id)
            )
            return result.scalar_one_or_none()
    
    async def list_tasks(
        self,
        status: Optional[BacktestStatus] = None,
        limit: int = 50,
    ) -> List[BacktestTask]:
        """列出任务"""
        async for session in self.db:
            query = select(BacktestTask).order_by(BacktestTask.created_at.desc()).limit(limit)
            if status:
                query = query.where(BacktestTask.status == status)
            result = await session.execute(query)
            return result.scalars().all()
    
    async def delete_task(self, task_id: int) -> bool:
        """删除任务"""
        async for session in self.db:
            await session.execute(
                delete(BacktestTask).where(BacktestTask.id == task_id)
            )
            await session.commit()
            return True
    
    async def save_result(self, task_id: int, metrics: dict):
        """保存回测结果"""
        result = BacktestResult(
            task_id=task_id,
            total_return=metrics.get("total_return"),
            annual_return=metrics.get("annual_return"),
            sharpe_ratio=metrics.get("sharpe_ratio"),
            max_drawdown=metrics.get("max_drawdown"),
            win_rate=metrics.get("win_rate"),
            total_trades=metrics.get("total_trades"),
            equity_curve=metrics.get("equity_curve"),
            trades=metrics.get("trades"),
        )
        async for session in self.db:
            session.add(result)
            await session.commit()
            return result
```

---

## Task 5: 实现参数优化（网格搜索）

### 5.1 参数优化器

**文件**：`services/backtest/src/engine/optimizer.py`

```python
from typing import Dict, List, Tuple, Type, Any
from itertools import product
from concurrent.futures import ProcessPoolExecutor, as_completed
import pandas as pd
from dataclasses import dataclass

@dataclass
class OptimizationResult:
    """优化结果"""
    params: Dict[str, Any]
    metrics: Dict[str, float]
    rank: int

class GridSearchOptimizer:
    """网格搜索参数优化器"""
    
    def __init__(
        self,
        strategy_class: Type,
        param_grid: Dict[str, List[Any]],
        engine_factory,
        metric: str = "sharpe_ratio",
        maximize: bool = True,
        n_jobs: int = 4,
    ):
        self.strategy_class = strategy_class
        self.param_grid = param_grid
        self.engine_factory = engine_factory
        self.metric = metric
        self.maximize = maximize
        self.n_jobs = n_jobs
        
        self._results: List[OptimizationResult] = []
    
    def run(self, data: pd.DataFrame, task_config: dict) -> List[OptimizationResult]:
        """运行网格搜索"""
        # 生成参数组合
        param_combinations = list(self._generate_combinations())
        
        if self.n_jobs > 1:
            return self._run_parallel(param_combinations, data, task_config)
        else:
            return self._run_sequential(param_combinations, data, task_config)
    
    def _generate_combinations(self):
        """生成参数组合"""
        keys = list(self.param_grid.keys())
        values = list(self.param_grid.values())
        
        for combination in product(*values):
            yield dict(zip(keys, combination))
    
    def _run_sequential(
        self, 
        combinations: List[dict], 
        data: pd.DataFrame, 
        task_config: dict
    ) -> List[OptimizationResult]:
        """顺序执行"""
        results = []
        for i, params in enumerate(combinations):
            print(f"Running {i+1}/{len(combinations)}: {params}")
            
            try:
                engine = self.engine_factory()
                engine.setup(task_config, data.copy())
                result = engine.run_strategy(self.strategy_class)
                
                opt_result = OptimizationResult(
                    params=params,
                    metrics=result,
                    rank=0,
                )
                results.append(opt_result)
            except Exception as e:
                print(f"Failed with params {params}: {e}")
        
        return self._rank_results(results)
    
    def _run_parallel(
        self, 
        combinations: List[dict], 
        data: pd.DataFrame, 
        task_config: dict
    ) -> List[OptimizationResult]:
        """并行执行"""
        results = []
        
        with ProcessPoolExecutor(max_workers=self.n_jobs) as executor:
            futures = {
                executor.submit(
                    self._run_single, 
                    params, 
                    data.copy(), 
                    task_config
                ): params 
                for params in combinations
            }
            
            for i, future in enumerate(as_completed(futures)):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    params = futures[future]
                    print(f"Failed with params {params}: {e}")
        
        return self._rank_results(results)
    
    def _run_single(
        self, 
        params: dict, 
        data: pd.DataFrame, 
        task_config: dict
    ) -> OptimizationResult:
        """运行单个参数组合"""
        engine = self.engine_factory()
        engine.setup(task_config, data)
        result = engine.run_strategy(self.strategy_class)
        
        return OptimizationResult(
            params=params,
            metrics=result,
            rank=0,
        )
    
    def _rank_results(self, results: List[OptimizationResult]) -> List[OptimizationResult]:
        """排序结果"""
        # 提取指标值
        for r in results:
            value = r.metrics.get(self.metric, 0)
            r._sort_value = value if self.maximize else -value
        
        results.sort(key=lambda r: getattr(r, "_sort_value", 0), reverse=True)
        
        # 设置排名
        for i, r in enumerate(results):
            r.rank = i + 1
        
        return results
    
    def get_best(self) -> OptimizationResult:
        """获取最优结果"""
        if not self._results:
            return None
        return self._results[0]
    
    def get_top_n(self, n: int = 10) -> List[OptimizationResult]:
        """获取前N个结果"""
        return self._results[:n]
    
    def to_dataframe(self) -> pd.DataFrame:
        """转换为DataFrame"""
        rows = []
        for r in self._results:
            row = {**r.params, **r.metrics}
            row["rank"] = r.rank
            rows.append(row)
        return pd.DataFrame(rows)
```

### 5.2 Celery 优化任务

**文件**：`apps/worker/src/tasks.py` (追加)

```python
@app.task(bind=True)
def optimize_strategy(
    self,
    task_id: int,
    param_grid: dict,
    metric: str = "sharpe_ratio",
    n_jobs: int = 4,
):
    """参数优化任务"""
    try:
        from services.backtest.src.engine import VnBacktestEngine, GridSearchOptimizer
        from services.backtest.src.services import BacktestService
        
        service = BacktestService()
        task = service.get_task(task_id)
        
        # 加载策略类
        module = importlib.import_module(task.strategy_class.rsplit(".", 1)[0])
        strategy_class = getattr(module, task.strategy_class.rsplit(".", 1)[1])
        
        # 获取数据
        market_service = MarketDataService()
        data = market_service.get_ohlcv(
            task.symbol, task.exchange, task.start_date, task.end_date
        )
        
        # 运行优化
        optimizer = GridSearchOptimizer(
            strategy_class=strategy_class,
            param_grid=param_grid,
            engine_factory=lambda: VnBacktestEngine(),
            metric=metric,
            n_jobs=n_jobs,
        )
        
        results = optimizer.run(data, task.__dict__)
        
        # 保存最优结果
        best = optimizer.get_best()
        task.parameters = best.params
        task.metrics = {**task.metrics, "optimization_best": best.metrics}
        service.save_task(task)
        
        return {
            "status": "completed",
            "task_id": task_id,
            "best_params": best.params,
            "best_metrics": best.metrics,
            "total_combinations": len(results),
        }
        
    except Exception as exc:
        return {"status": "failed", "task_id": task_id, "error": str(exc)}
```

---

## Task 6: 生成回测报告

### 6.1 报告生成器

**文件**：`services/backtest/src/services/report_generator.py`

```python
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from datetime import datetime
import json

class ReportGenerator:
    """回测报告生成器"""
    
    def __init__(self, result: dict):
        self.result = result
        self.equity = pd.DataFrame(result.get("equity_curve", []))
        self.trades = pd.DataFrame(result.get("trades", []))
    
    def generate_summary(self) -> dict:
        """生成报告摘要"""
        return {
            "strategy_name": self.result.get("strategy_name"),
            "parameters": self.result.get("parameters"),
            "period": {
                "start": self.result.get("start_date"),
                "end": self.result.get("end_date"),
            },
            "capital": self.result.get("initial_capital"),
            "final_value": self.result.get("final_value"),
            "metrics": self._calculate_metrics(),
        }
    
    def _calculate_metrics(self) -> dict:
        """计算详细绩效指标"""
        if self.equity.empty:
            return {}
        
        initial = self.equity["total_value"].iloc[0]
        final = self.equity["total_value"].iloc[-1]
        
        # 基础收益
        total_return = (final / initial - 1) * 100
        
        # 年化收益
        days = (self.equity["datetime"].iloc[-1] - self.equity["datetime"].iloc[0]).days
        annual_return = ((final / initial) ** (365 / max(days, 1)) - 1) * 100
        
        # 波动率
        daily_returns = self.equity["total_value"].pct_change().dropna()
        volatility = daily_returns.std() * np.sqrt(252) * 100
        
        # 夏普比率
        sharpe = (annual_return - 2.0) / volatility if volatility > 0 else 0  # 2% 无风险利率
        
        # 最大回撤
        rolling_max = self.equity["total_value"].expanding().max()
        drawdown = (rolling_max - self.equity["total_value"]) / rolling_max
        max_drawdown = drawdown.max() * 100
        
        # 交易统计
        total_trades = len(self.trades)
        if total_trades > 0:
            buy_trades = self.trades[self.trades["direction"] == "buy"]
            sell_trades = self.trades[self.trades["direction"] == "sell"]
            winning_trades = len(sell_trades[sell_trades["amount"] > 0])  # 简化
            win_rate = winning_trades / total_trades * 100
        else:
            win_rate = 0
        
        return {
            "total_return": round(total_return, 2),
            "annual_return": round(annual_return, 2),
            "volatility": round(volatility, 2),
            "sharpe_ratio": round(sharpe, 2),
            "max_drawdown": round(max_drawdown, 2),
            "total_trades": total_trades,
            "win_rate": round(win_rate, 2),
            "avg_daily_return": round(daily_returns.mean() * 100, 4) if not daily_returns.empty else 0,
        }
    
    def generate_equity_chart_data(self) -> List[dict]:
        """生成权益曲线图表数据"""
        if self.equity.empty:
            return []
        
        chart_data = []
        for _, row in self.equity.iterrows():
            chart_data.append({
                "datetime": row["datetime"].isoformat(),
                "equity": round(row["total_value"], 2),
                "cash": round(row["cash"], 2),
                "close": round(row["close"], 4),
            })
        return chart_data
    
    def generate_trade_details(self) -> List[dict]:
        """生成成交明细"""
        if self.trades.empty:
            return []
        
        details = []
        for _, trade in self.trades.iterrows():
            details.append({
                "time": trade["time"].isoformat() if isinstance(trade["time"], datetime) else str(trade["time"]),
                "symbol": trade["symbol"],
                "direction": trade["direction"],
                "price": round(trade["price"], 4),
                "volume": trade["volume"],
                "amount": round(trade["amount"], 2),
                "commission": round(trade.get("commission", 0), 2),
                "stamp_duty": round(trade.get("stamp_duty", 0), 2),
            })
        return details
    
    def generate_drawdown_chart_data(self) -> List[dict]:
        """生成回撤曲线数据"""
        if self.equity.empty:
            return []
        
        rolling_max = self.equity["total_value"].expanding().max()
        drawdown = (rolling_max - self.equity["total_value"]) / rolling_max * 100
        
        chart_data = []
        for i, row in self.equity.iterrows():
            chart_data.append({
                "datetime": row["datetime"].isoformat(),
                "drawdown": round(drawdown.iloc[i], 4),
            })
        return chart_data
    
    def generate_monthly_returns(self) -> List[dict]:
        """生成月度收益"""
        if self.equity.empty:
            return []
        
        self.equity["month"] = self.equity["datetime"].dt.to_period("M")
        monthly = self.equity.groupby("month")["total_value"].agg(["first", "last"])
        monthly["return"] = (monthly["last"] / monthly["first"] - 1) * 100
        
        result = []
        for period, row in monthly.iterrows():
            result.append({
                "month": str(period),
                "return": round(row["return"], 2),
            })
        return result
    
    def export_json(self) -> str:
        """导出JSON格式报告"""
        report = {
            "summary": self.generate_summary(),
            "metrics": self._calculate_metrics(),
            "equity_curve": self.generate_equity_chart_data(),
            "trades": self.generate_trade_details(),
            "drawdown": self.generate_drawdown_chart_data(),
            "monthly_returns": self.generate_monthly_returns(),
        }
        return json.dumps(report, indent=2, ensure_ascii=False)
```

---

## Task 7: API 集成

### 7.1 FastAPI 回测路由

**文件**：`apps/api/src/routes/backtest.py`

```python
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from datetime import datetime

from ..database import get_db
from ..services.backtest import BacktestService
from ..models.backtest import BacktestTask, BacktestStatus

router = APIRouter(prefix="/api/backtest", tags=["backtest"])

class CreateBacktestRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    strategy_class: str  # 策略类全路径，如 "strategies.ma_cross.MaCrossStrategy"
    strategy_file: Optional[str] = None
    parameters: dict = Field(default_factory=dict)
    symbol: str = Field(..., min_length=5, max_length=20)
    exchange: str = Field(..., pattern="^(SH|SZ)$")
    start_date: datetime
    end_date: datetime
    capital: float = Field(..., gt=0)
    commission_rate: float = Field(default=0.0003, ge=0)
    stamp_duty_rate: float = Field(default=0.001, ge=0)
    slippage: float = Field(default=0.0, ge=0)

class BacktestResponse(BaseModel):
    id: int
    name: str
    status: str
    progress: float
    created_at: datetime
    completed_at: Optional[datetime] = None
    metrics: Optional[dict] = None

    class Config:
        from_attributes = True

@router.post("/tasks", response_model=BacktestResponse)
async def create_backtest(
    request: CreateBacktestRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """创建回测任务"""
    service = BacktestService()
    
    # 验证参数
    is_valid, message = service.validate_task_params(request.dict())
    if not is_valid:
        raise HTTPException(status_code=400, detail=message)
    
    # 创建任务
    task = await service.create_task(
        name=request.name,
        description=request.description,
        strategy_class=request.strategy_class,
        symbol=request.symbol,
        exchange=request.exchange,
        start_date=request.start_date,
        end_date=request.end_date,
        capital=request.capital,
        parameters=request.parameters,
        commission_rate=request.commission_rate,
        stamp_duty_rate=request.stamp_duty_rate,
    )
    
    # 异步执行回测
    from apps.worker.src.tasks import run_backtest
    background_tasks.add_task(run_backtest.delay, task.id)
    
    return task

@router.get("/tasks", response_model=List[BacktestResponse])
async def list_backtests(
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """列出回测任务"""
    service = BacktestService()
    status_enum = BacktestStatus(status) if status else None
    tasks = await service.list_tasks(status=status_enum, limit=limit)
    return tasks

@router.get("/tasks/{task_id}", response_model=BacktestResponse)
async def get_backtest(
    task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """获取回测任务详情"""
    service = BacktestService()
    task = await service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.post("/tasks/{task_id}/stop")
async def stop_backtest(
    task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """停止回测任务"""
    from apps.worker.src.tasks import stop_backtest
    stop_backtest.delay(task_id)
    return {"status": "stopping", "task_id": task_id}

@router.get("/tasks/{task_id}/result")
async def get_backtest_result(
    task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """获取回测结果"""
    service = BacktestService()
    result = await service.get_result(task_id)
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    
    # 生成报告
    from services.backtest.src.services import ReportGenerator
    generator = ReportGenerator(result)
    return generator.export_json()

class OptimizeRequest(BaseModel):
    param_grid: dict  # {"fast_period": [5, 10, 20], "slow_period": [20, 30, 60]}
    metric: str = "sharpe_ratio"
    n_jobs: int = 4

@router.post("/tasks/{task_id}/optimize")
async def optimize_backtest(
    task_id: int,
    request: OptimizeRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """参数优化"""
    from apps.worker.src.tasks import optimize_strategy
    background_tasks.add_task(optimize_strategy.delay, task_id, request.param_grid, request.metric, request.n_jobs)
    return {"status": "optimizing", "task_id": task_id}
```

### 7.2 注册路由

**文件**：`apps/api/src/main.py` (修改)

```python
from .routes.backtest import router as backtest_router

app.include_router(backtest_router, tags=["backtest"])
```

### 7.3 更新 requirements.txt

**文件**：`apps/api/requirements.txt` (追加)

```
# Backtest
vnpy>=6.0.0
celery>=5.3.0
```

---

## Task 8: 端到端测试与验证

### 8.1 创建示例策略

**文件**：`services/backtest/examples/strategies/ma_cross.py`

```python
from strategy_sdk import BaseStrategy, Bar
from strategy_sdk.indicators import SMA

class MaCrossStrategy(BaseStrategy):
    """双均线交叉策略"""
    parameters = {
        "fast_period": 5,
        "slow_period": 20,
    }
    
    def initialize(self):
        self.fast_ma = None
        self.slow_ma = None
        self.last_fast_ma = None
        self.last_slow_ma = None
    
    def on_bar(self, bar: Bar):
        # 获取历史数据
        history = self._data_feed.get_history(self.slow_period + 1)
        if len(history) < self.slow_period:
            return
        
        close = history["close"]
        self.fast_ma = SMA(close, self.parameters["fast_period"]).iloc[-1]
        self.slow_ma = SMA(close, self.parameters["slow_period"]).iloc[-1]
        
        # 金叉买入
        if self.last_fast_ma and self.last_slow_ma:
            if self.last_fast_ma <= self.last_slow_ma and self.fast_ma > self.slow_ma:
                # 全仓买入
                cash = self.get_cash()
                volume = int(cash * 0.95 / bar.close / 100) * 100
                if volume >= 100:
                    self.buy(bar.symbol, bar.exchange, bar.close, volume)
            
            # 死叉卖出
            elif self.last_fast_ma >= self.last_slow_ma and self.fast_ma < self.slow_ma:
                pos = self.get_position(bar.symbol, bar.exchange)
                if pos and pos.available_volume > 0:
                    self.sell(bar.symbol, bar.exchange, bar.close, pos.available_volume)
        
        self.last_fast_ma = self.fast_ma
        self.last_slow_ma = self.slow_ma
```

### 8.2 集成测试

**文件**：`services/backtest/tests/test_integration.py`

```python
import pytest
import pandas as pd
from datetime import datetime
from services.backtest.src.engine import VnBacktestEngine
from services.backtest.examples.strategies.ma_cross import MaCrossStrategy

def test_full_backtest_flow():
    """测试完整回测流程"""
    # 生成测试数据
    dates = pd.date_range("2024-01-01", periods=100, freq="D")
    data = pd.DataFrame({
        "open": 10.0 + (range(100)),
        "high": 10.5 + (range(100)),
        "low": 9.5 + (range(100)),
        "close": 10.0 + (range(100)),
        "volume": 1000000,
    }, index=dates)
    
    # 配置任务
    from services.backtest.src.models import BacktestTask
    task = BacktestTask(
        name="Test Backtest",
        strategy_class="MaCrossStrategy",
        symbol="000001",
        exchange="SZ",
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 4, 10),
        capital=100000,
        parameters={"fast_period": 5, "slow_period": 20},
    )
    
    # 运行回测
    engine = VnBacktestEngine()
    engine.setup(task, data)
    result = engine.run_strategy(MaCrossStrategy)
    engine.close()
    
    # 验证结果
    assert result is not None
    assert "total_return" in result
    assert "sharpe_ratio" in result
    assert "trades" in result

def test_api_create_backtest():
    """测试API创建回测"""
    from fastapi.testclient import TestClient
    from apps.api.src.main import app
    
    client = TestClient(app)
    
    response = client.post("/api/backtest/tasks", json={
        "name": "Test",
        "strategy_class": "MaCrossStrategy",
        "symbol": "000001",
        "exchange": "SZ",
        "start_date": "2024-01-01T00:00:00",
        "end_date": "2024-04-10T00:00:00",
        "capital": 100000,
        "parameters": {"fast_period": 5, "slow_period": 20},
    })
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test"
    assert data["status"] == "pending"
```

### 8.3 验证步骤清单

**验收检查表**：

- [ ] **策略SDK验证**
  - [ ] 可以继承 `BaseStrategy` 创建自定义策略
  - [ ] `on_bar` 回调正确触发
  - [ ] `buy`/`sell` 接口正常工作
  - [ ] 技术指标计算准确（SMA、MACD、RSI）

- [ ] **回测引擎验证**
  - [ ] Vn.py 引擎正常启动
  - [ ] A股规则正确应用（T+1、涨跌停、手续费）
  - [ ] 订单撮合逻辑正确
  - [ ] 权益曲线计算准确

- [ ] **任务管理验证**
  - [ ] 可以创建回测任务
  - [ ] Celery 异步执行正常
  - [ ] 任务状态正确更新
  - [ ] 结果正确存储到数据库

- [ ] **参数优化验证**
  - [ ] 网格搜索遍历所有参数组合
  - [ ] 并行执行正常工作
  - [ ] 最优参数正确识别

- [ ] **回测报告验证**
  - [ ] 绩效指标计算准确
  - [ ] 权益曲线数据完整
  - [ ] 成交明细记录完整
  - [ ] JSON导出格式正确

- [ ] **API验证**
  - [ ] POST `/api/backtest/tasks` 创建任务
  - [ ] GET `/api/backtest/tasks` 列出任务
  - [ ] GET `/api/backtest/tasks/{id}` 获取详情
  - [ ] GET `/api/backtest/tasks/{id}/result` 获取结果
  - [ ] POST `/api/backtest/tasks/{id}/optimize` 参数优化

---

## 文件清单

### 新建文件

| 文件路径 | 说明 |
|---------|------|
| `packages/strategy-sdk/setup.py` | SDK包配置 |
| `packages/strategy-sdk/src/strategy_sdk/__init__.py` | SDK入口 |
| `packages/strategy-sdk/src/strategy_sdk/base.py` | 策略基类 |
| `packages/strategy-sdk/src/strategy_sdk/data.py` | 数据接口 |
| `packages/strategy-sdk/src/strategy_sdk/order.py` | 订单模块 |
| `packages/strategy-sdk/src/strategy_sdk/engine.py` | 策略引擎 |
| `packages/strategy-sdk/src/strategy_sdk/indicators.py` | 技术指标 |
| `packages/strategy-sdk/tests/test_engine.py` | SDK测试 |
| `services/backtest/setup.py` | 回测服务配置 |
| `services/backtest/src/__init__.py` | 服务入口 |
| `services/backtest/src/config.py` | 配置 |
| `services/backtest/src/engine/__init__.py` | 引擎入口 |
| `services/backtest/src/engine/vn_engine.py` | Vn.py封装 |
| `services/backtest/src/engine/gateway.py` | 自定义网关 |
| `services/backtest/src/engine/rules.py` | A股规则引擎 |
| `services/backtest/src/engine/optimizer.py` | 参数优化器 |
| `services/backtest/src/models/__init__.py` | 模型入口 |
| `services/backtest/src/models/backtest.py` | 回测任务模型 |
| `services/backtest/src/repositories/__init__.py` | 仓库入口 |
| `services/backtest/src/repositories/backtest_repo.py` | 数据访问层 |
| `services/backtest/src/services/__init__.py` | 服务入口 |
| `services/backtest/src/services/backtest_service.py` | 回测服务 |
| `services/backtest/src/services/report_generator.py` | 报告生成器 |
| `services/backtest/src/database.py` | 数据库连接 |
| `services/backtest/tests/test_integration.py` | 集成测试 |
| `services/backtest/examples/strategies/ma_cross.py` | 示例策略 |
| `services/backtest/requirements.txt` | 依赖 |
| `infrastructure/docker/init-db/03-backtest-schema.sql` | 数据库初始化 |
| `apps/api/src/routes/backtest.py` | 回测API路由 |

### 修改文件

| 文件路径 | 修改说明 |
|---------|---------|
| `apps/api/src/main.py` | 注册回测路由 |
| `apps/api/requirements.txt` | 添加Vn.py、Celery依赖 |
| `apps/worker/src/tasks.py` | 添加回测和优化任务 |
| `apps/api/.env` | 添加回测相关配置 |

---

## 依赖与前置条件

1. **Phase 2 完成**：市场数据服务可用，历史K线数据可查询
2. **Vn.py 安装**：`pip install vnpy`
3. **数据库初始化**：执行 `03-backtest-schema.sql`
4. **Celery Worker**：确保 Celery worker 正在运行

## 配置说明

### 环境变量 (`.env`)

```bash
# Backtest
BACKTEST_DEFAULT_CAPITAL=100000
BACKTEST_COMMISSION_RATE=0.0003
BACKTEST_STAMP_DUTY_RATE=0.001
BACKTEST_SLIPPAGE=0.0

# Celery
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2
```

### 策略文件存放路径

```
services/backtest/strategies/
├── __init__.py
├── ma_cross.py          # 双均线策略
├── mean_reversion.py    # 均值回归策略
└── ...
```

---

## 风险与注意事项

1. **Vn.py 版本兼容性**：不同版本 API 可能有差异，需锁定版本
2. **数据质量**：回测结果高度依赖数据准确性，需确保数据完整
3. **性能**：参数优化可能耗时较长，建议使用并行执行
4. **内存**：长周期高频数据回测可能消耗大量内存
5. **T+1 规则**：需仔细验证 T+1 逻辑在边界情况下的正确性

---

### Critical Files for Implementation

- `/Users/zookkk/_my/projects/quant-platform/packages/strategy-sdk/src/strategy_sdk/base.py`
- `/Users/zookkk/_my/projects/quant-platform/services/backtest/src/engine/vn_engine.py`
- `/Users/zookkk/_my/projects/quant-platform/services/backtest/src/engine/gateway.py`
- `/Users/zookkk/_my/projects/quant-platform/services/backtest/src/models/backtest.py`
- `/Users/zookkk/_my/projects/quant-platform/apps/api/src/routes/backtest.py`