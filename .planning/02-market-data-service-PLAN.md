Now I'll create the detailed implementation plan for Phase 2. Based on my exploration, I have a clear picture of the existing infrastructure from Phase 1.

# Phase 2: Market Data Service - Implementation Plan

## Overview

**目标**：实现A股行情数据的获取、存储和API服务

**预计工期**：5-7天（1人）

**前置条件**：
- Phase 1 基础设施已完成
- Docker Compose 环境运行正常（PostgreSQL + TimescaleDB + Redis）
- Python 3.10+ 环境
- Tushare Pro API token（需提前注册获取）

## Task Dependencies

```
Task 1 (数据模型设计) ──┬──> Task 3 (数据源集成)
Task 2 (服务结构搭建) ──┘
                          ├──> Task 4 (Celery定时任务)
                          ├──> Task 5 (REST API开发)
                          └──> Task 6 (WebSocket实时推送)
                          
Task 4 + Task 5 + Task 6 ──> Task 7 (集成测试与优化)
```

---

## Task 1: 设计 TimescaleDB 数据模型

### 1.1 扩展数据库Schema

**文件**：`infrastructure/docker/init-db/02-market-data-extensions.sql`

创建完整的市场数据表结构：

```sql
-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- Market data schema
CREATE SCHEMA IF NOT EXISTS market_data;

-- Stock basic info table
CREATE TABLE market_data.stocks (
    symbol varchar(20) NOT NULL,
    exchange varchar(10) NOT NULL,
    name varchar(100) NOT NULL,
    list_date date,
    industry varchar(100),
    market_cap numeric(20, 2),
    outstanding_shares numeric(20, 2),
    created_at timestamptz DEFAULT NOW(),
    updated_at timestamptz DEFAULT NOW(),
    PRIMARY KEY (symbol, exchange)
);

-- OHLCV hypertable (already exists, enhance with more fields)
ALTER TABLE market_data.ohlcv ADD COLUMN IF NOT EXISTS open_interest numeric(20, 2) DEFAULT 0;
ALTER TABLE market_data.ohlcv ADD COLUMN IF NOT EXISTS vwap numeric(12, 4) DEFAULT 0;
ALTER TABLE market_data.ohlcv ADD COLUMN IF NOT EXISTS count integer DEFAULT 0;

-- Tick data hypertable
CREATE TABLE market_data.ticks (
    time timestamptz NOT NULL,
    symbol varchar(20) NOT NULL,
    exchange varchar(10) NOT NULL,
    price numeric(12, 4) NOT NULL,
    volume bigint NOT NULL,
    amount numeric(20, 4) DEFAULT 0,
    direction varchar(10) DEFAULT 'neutral',
    bid_price numeric(12, 4),
    ask_price numeric(12, 4),
    bid_volume bigint,
    ask_volume bigint
);

SELECT create_hypertable('market_data.ticks', 'time');
CREATE INDEX idx_ticks_symbol_time ON market_data.ticks (symbol, exchange, time DESC);

-- Adjustment factors table (enhanced)
CREATE TABLE market_data.adjustment_factors (
    time timestamptz NOT NULL,
    symbol varchar(20) NOT NULL,
    exchange varchar(10) NOT NULL,
    adj_factor numeric(12, 8) NOT NULL,
    split_ratio numeric(12, 8) DEFAULT 1,
    bonus_ratio numeric(12, 8) DEFAULT 0,
    rights_issue_ratio numeric(12, 8) DEFAULT 0,
    rights_issue_price numeric(12, 4) DEFAULT 0,
    PRIMARY KEY (time, symbol, exchange)
);

-- Data quality tracking
CREATE TABLE market_data.data_quality (
    id SERIAL PRIMARY KEY,
    symbol varchar(20) NOT NULL,
    exchange varchar(10) NOT NULL,
    frequency varchar(10) NOT NULL,
    last_update timestamptz NOT NULL,
    next_update timestamptz,
    status varchar(20) DEFAULT 'active',
    error_count integer DEFAULT 0,
    last_error text,
    created_at timestamptz DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_quality_symbol_freq ON market_data.data_quality (symbol, exchange, frequency);

-- Trading calendar
CREATE TABLE market_data.trading_calendar (
    date date NOT NULL,
    exchange varchar(10) NOT NULL,
    is_trading_day boolean NOT NULL,
    is_half_day boolean DEFAULT false,
    notes varchar(200),
    PRIMARY KEY (date, exchange)
);

-- Grant permissions
GRANT ALL PRIVILEGES ON SCHEMA market_data TO quant;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA market_data TO quant;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA market_data TO quant;
```

**验证**：
- `docker compose -f infrastructure/docker/docker-compose.yml up -d` 重启数据库
- `docker exec quant-postgres psql -U quant -d quant_platform -c "\dt market_data.*"` 确认表创建成功
- `docker exec quant-postgres psql -U quant -d quant_platform -c "SELECT * FROM timescaledb_information.hypertables;"` 确认超表

### 1.2 创建数据库模型类（SQLAlchemy）

**文件**：`apps/api/src/models/market_data.py`

```python
from datetime import datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import Column, String, Numeric, BigInteger, DateTime, Boolean, Text, Integer, Date, Index
from sqlalchemy.dialects.postgresql import TIMESTAMP
from database import Base

class Stock(Base):
    __tablename__ = "stocks"
    __table_args__ = {"schema": "market_data"}
    
    symbol = Column(String(20), primary_key=True)
    exchange = Column(String(10), primary_key=True)
    name = Column(String(100), nullable=False)
    list_date = Column(Date)
    industry = Column(String(100))
    market_cap = Column(Numeric(20, 2))
    outstanding_shares = Column(Numeric(20, 2))
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

class OHLCV(Base):
    __tablename__ = "ohlcv"
    __table_args__ = {"schema": "market_data"}
    
    time = Column(TIMESTAMP(timezone=True), primary_key=True, nullable=False)
    symbol = Column(String(20), primary_key=True, nullable=False)
    exchange = Column(String(10), primary_key=True, nullable=False)
    open = Column(Numeric(12, 4), nullable=False)
    high = Column(Numeric(12, 4), nullable=False)
    low = Column(Numeric(12, 4), nullable=False)
    close = Column(Numeric(12, 4), nullable=False)
    volume = Column(BigInteger, nullable=False)
    amount = Column(Numeric(20, 4), default=0)
    open_interest = Column(Numeric(20, 2), default=0)
    vwap = Column(Numeric(12, 4), default=0)
    count = Column(Integer, default=0)

class Tick(Base):
    __tablename__ = "ticks"
    __table_args__ = {"schema": "market_data"}
    
    time = Column(TIMESTAMP(timezone=True), primary_key=True, nullable=False)
    symbol = Column(String(20), primary_key=True, nullable=False)
    exchange = Column(String(10), primary_key=True, nullable=False)
    price = Column(Numeric(12, 4), nullable=False)
    volume = Column(BigInteger, nullable=False)
    amount = Column(Numeric(20, 4), default=0)
    direction = Column(String(10), default='neutral')
    bid_price = Column(Numeric(12, 4))
    ask_price = Column(Numeric(12, 4))
    bid_volume = Column(BigInteger)
    ask_volume = Column(BigInteger)

class AdjustmentFactor(Base):
    __tablename__ = "adjustment_factors"
    __table_args__ = {"schema": "market_data"}
    
    time = Column(TIMESTAMP(timezone=True), primary_key=True, nullable=False)
    symbol = Column(String(20), primary_key=True, nullable=False)
    exchange = Column(String(10), primary_key=True, nullable=False)
    adj_factor = Column(Numeric(12, 8), nullable=False)
    split_ratio = Column(Numeric(12, 8), default=1)
    bonus_ratio = Column(Numeric(12, 8), default=0)
    rights_issue_ratio = Column(Numeric(12, 8), default=0)
    rights_issue_price = Column(Numeric(12, 4), default=0)

class DataQuality(Base):
    __tablename__ = "data_quality"
    __table_args__ = {"schema": "market_data"}
    
    id = Column(Integer, primary_key=True)
    symbol = Column(String(20), nullable=False)
    exchange = Column(String(10), nullable=False)
    frequency = Column(String(10), nullable=False)
    last_update = Column(TIMESTAMP(timezone=True), nullable=False)
    next_update = Column(TIMESTAMP(timezone=True))
    status = Column(String(20), default='active')
    error_count = Column(Integer, default=0)
    last_error = Column(Text)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.utcnow)

class TradingCalendar(Base):
    __tablename__ = "trading_calendar"
    __table_args__ = {"schema": "market_data"}
    
    date = Column(Date, primary_key=True)
    exchange = Column(String(10), primary_key=True)
    is_trading_day = Column(Boolean, nullable=False)
    is_half_day = Column(Boolean, default=False)
    notes = Column(String(200))
```

**验证**：
- `cd apps/api && python -c "from src.models.market_data import *; print('Models loaded successfully')"`

---

## Task 2: 搭建市场数据服务结构

### 2.1 创建服务目录结构

```bash
mkdir -p services/market-data/src/{data_sources,models,repositories,services,utils}
mkdir -p services/market-data/tests
touch services/market-data/src/__init__.py
touch services/market-data/src/data_sources/__init__.py
touch services/market-data/src/models/__init__.py
touch services/market-data/src/repositories/__init__.py
touch services/market-data/src/services/__init__.py
touch services/market-data/src/utils/__init__.py
```

### 2.2 创建服务配置文件

**文件**：`services/market-data/requirements.txt`

```
# Data sources
tushare==1.2.89
akshare==1.12.76

# Database
sqlalchemy[asyncio]==2.0.25
asyncpg==0.29.0
psycopg2-binary==2.9.9
alembic==1.13.1

# Task queue
celery==5.3.6
redis==5.0.1

# Utilities
pydantic==2.5.3
pydantic-settings==2.1.0
python-dotenv==1.0.0
pandas==2.1.4
numpy==1.26.2
httpx==0.26.0
aiohttp==3.9.1

# WebSocket
websockets==12.0
```

**文件**：`services/market-data/.env.example`

```
# Tushare Pro
TUSHARE_TOKEN=your_tushare_token_here

# Database
POSTGRES_USER=quant
POSTGRES_PASSWORD=quant_password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=quant_platform

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# Celery
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2

# Data Update Schedule
DAILY_UPDATE_TIME=18:00
MINUTE_UPDATE_INTERVAL=5
```

### 2.3 创建配置管理类

**文件**：`services/market-data/src/config.py`

```python
from pydantic_settings import BaseSettings
from typing import Optional

class MarketDataSettings(BaseSettings):
    # Tushare Pro
    TUSHARE_TOKEN: str = ""
    
    # Database
    POSTGRES_USER: str = "quant"
    POSTGRES_PASSWORD: str = "quant_password"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "quant_platform"
    
    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # Update schedule
    DAILY_UPDATE_TIME: str = "18:00"
    MINUTE_UPDATE_INTERVAL: int = 5
    
    # API rate limiting
    TUSHARE_API_CALLS_PER_MINUTE: int = 500
    AKSHARE_API_CALLS_PER_MINUTE: int = 100
    
    @property
    def database_url(self) -> str:
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
    
    @property
    def async_database_url(self) -> str:
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
    
    class Config:
        env_file = ".env"

settings = MarketDataSettings()
```

**验证**：
- `cd services/market-data && pip install -r requirements.txt`
- `python -c "from src.config import settings; print(settings.dict())"`

---

## Task 3: 集成数据源（Tushare Pro + AKShare）

### 3.1 创建数据源抽象层

**文件**：`services/market-data/src/data_sources/base.py`

```python
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict, Any, Optional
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
```

### 3.2 实现 Tushare Pro 数据源

**文件**：`services/market-data/src/data_sources/tushare_source.py`

```python
import tushare as ts
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from .base import BaseDataSource
from ..config import settings
import asyncio
import time

class TushareDataSource(BaseDataSource):
    def __init__(self):
        ts.set_token(settings.TUSHARE_TOKEN)
        self.pro = ts.pro_api()
        self._last_call_time = 0
        self._call_interval = 60 / settings.TUSHARE_API_CALLS_PER_MINUTE
    
    async def _rate_limit(self):
        """Implement rate limiting for API calls"""
        elapsed = time.time() - self._last_call_time
        if elapsed < self._call_interval:
            await asyncio.sleep(self._call_interval - elapsed)
        self._last_call_time = time.time()
    
    async def get_daily_ohlcv(
        self, 
        symbol: str, 
        exchange: str, 
        start_date: datetime, 
        end_date: datetime,
        adjust_type: str = 'none'
    ) -> pd.DataFrame:
        await self._rate_limit()
        
        # Convert symbol to tushare format (e.g., 000001.SZ)
        ts_symbol = f"{symbol}.{exchange}"
        
        # Map adjust_type to tushare parameters
        adj_map = {'qfq': '1', 'hfq': '2', 'none': '0'}
        adj_flag = adj_map.get(adjust_type, '0')
        
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None, 
            self.pro.daily,
            ts_symbol,
            start_date.strftime('%Y%m%d'),
            end_date.strftime('%Y%m%d')
        )
        
        if adjust_type != 'none':
            # Apply adjustment factors
            adj_df = await self.get_adjustment_factors(symbol, exchange, start_date, end_date)
            if not adj_df.empty:
                df = df.merge(adj_df, on='trade_date', how='left')
                df['open'] = df['open'] * df['adj_factor']
                df['high'] = df['high'] * df['adj_factor']
                df['low'] = df['low'] * df['adj_factor']
                df['close'] = df['close'] * df['adj_factor']
        
        # Rename and reorder columns
        df = df.rename(columns={
            'trade_date': 'time',
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'vol': 'volume',
            'amount': 'amount'
        })
        
        df['time'] = pd.to_datetime(df['time'])
        df['symbol'] = symbol
        df['exchange'] = exchange
        
        return df[['time', 'symbol', 'exchange', 'open', 'high', 'low', 'close', 'volume', 'amount']]
    
    async def get_minute_ohlcv(
        self, 
        symbol: str, 
        exchange: str, 
        start_date: datetime, 
        end_date: datetime,
        frequency: str = '1m',
        adjust_type: str = 'none'
    ) -> pd.DataFrame:
        await self._rate_limit()
        
        ts_symbol = f"{symbol}.{exchange}"
        
        # Tushare minute data API
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            self.pro.min,
            ts_symbol,
            start_date.strftime('%Y%m%d'),
            end_date.strftime('%Y%m%d')
        )
        
        # Process similar to daily data
        df = df.rename(columns={
            'trade_time': 'time',
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'vol': 'volume'
        })
        
        df['time'] = pd.to_datetime(df['time'])
        df['symbol'] = symbol
        df['exchange'] = exchange
        
        return df[['time', 'symbol', 'exchange', 'open', 'high', 'low', 'close', 'volume']]
    
    async def get_stock_list(self) -> List[Dict[str, Any]]:
        await self._rate_limit()
        
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(None, self.pro.stock_basic)
        
        stocks = []
        for _, row in df.iterrows():
            stocks.append({
                'symbol': row['symbol'],
                'exchange': row['exchange'],
                'name': row['name'],
                'list_date': row['list_date'],
                'industry': row.get('industry'),
                'market_cap': row.get('total_mv'),
                'outstanding_shares': row.get('circ_share')
            })
        
        return stocks
    
    async def get_adjustment_factors(
        self, 
        symbol: str, 
        exchange: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> pd.DataFrame:
        await self._rate_limit()
        
        ts_symbol = f"{symbol}.{exchange}"
        
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            self.pro.adj_factor,
            ts_symbol,
            start_date.strftime('%Y%m%d'),
            end_date.strftime('%Y%m%d')
        )
        
        df = df.rename(columns={
            'trade_date': 'time',
            'adj_factor': 'adj_factor'
        })
        
        df['time'] = pd.to_datetime(df['time'])
        df['symbol'] = symbol
        df['exchange'] = exchange
        
        return df[['time', 'symbol', 'exchange', 'adj_factor']]
    
    async def get_trading_calendar(
        self, 
        exchange: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> pd.DataFrame:
        await self._rate_limit()
        
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            self.pro.trade_cal,
            exchange=exchange,
            start_date=start_date.strftime('%Y%m%d'),
            end_date=end_date.strftime('%Y%m%d')
        )
        
        df = df.rename(columns={
            'cal_date': 'date',
            'is_open': 'is_trading_day'
        })
        
        df['date'] = pd.to_datetime(df['date'])
        df['exchange'] = exchange
        df['is_trading_day'] = df['is_trading_day'].astype(bool)
        
        return df[['date', 'exchange', 'is_trading_day']]
```

### 3.3 实现 AKShare 数据源（备用）

**文件**：`services/market-data/src/data_sources/akshare_source.py`

```python
import akshare as ak
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any
from .base import BaseDataSource
import asyncio

class AKShareDataSource(BaseDataSource):
    """AKShare data source as fallback/backup"""
    
    async def get_daily_ohlcv(
        self, 
        symbol: str, 
        exchange: str, 
        start_date: datetime, 
        end_date: datetime,
        adjust_type: str = 'none'
    ) -> pd.DataFrame:
        # AKShare implementation for Chinese A-shares
        loop = asyncio.get_event_loop()
        
        if exchange == 'SH' or exchange == 'SZ':
            df = await loop.run_in_executor(
                None,
                ak.stock_zh_a_hist,
                symbol=symbol,
                period="daily",
                start_date=start_date.strftime('%Y%m%d'),
                end_date=end_date.strftime('%Y%m%d'),
                adjust=adjust_type
            )
        
        # Process and standardize the data
        df = df.rename(columns={
            '日期': 'time',
            '开盘': 'open',
            '最高': 'high',
            '最低': 'low',
            '收盘': 'close',
            '成交量': 'volume',
            '成交额': 'amount'
        })
        
        df['time'] = pd.to_datetime(df['time'])
        df['symbol'] = symbol
        df['exchange'] = exchange
        
        return df[['time', 'symbol', 'exchange', 'open', 'high', 'low', 'close', 'volume', 'amount']]
    
    async def get_stock_list(self) -> List[Dict[str, Any]]:
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(None, ak.stock_info_a_code_name)
        
        stocks = []
        for _, row in df.iterrows():
            stocks.append({
                'symbol': row['code'],
                'name': row['name'],
                'exchange': 'SH' if row['code'].startswith('6') else 'SZ'
            })
        
        return stocks
    
    # Implement other abstract methods as needed...
```

### 3.4 创建数据源工厂

**文件**：`services/market-data/src/data_sources/factory.py`

```python
from typing import Optional
from .base import BaseDataSource
from .tushare_source import TushareDataSource
from .akshare_source import AKShareDataSource

class DataSourceFactory:
    _primary: Optional[BaseDataSource] = None
    _fallback: Optional[BaseDataSource] = None
    
    @classmethod
    def get_primary(cls) -> BaseDataSource:
        if cls._primary is None:
            cls._primary = TushareDataSource()
        return cls._primary
    
    @classmethod
    def get_fallback(cls) -> BaseDataSource:
        if cls._fallback is None:
            cls._fallback = AKShareDataSource()
        return cls._fallback
    
    @classmethod
    async def get_data_with_fallback(cls, method_name: str, *args, **kwargs):
        """Try primary source, fallback to secondary on failure"""
        try:
            source = cls.get_primary()
            method = getattr(source, method_name)
            return await method(*args, **kwargs)
        except Exception as e:
            print(f"Primary source failed: {e}, trying fallback...")
            try:
                source = cls.get_fallback()
                method = getattr(source, method_name)
                return await method(*args, **kwargs)
            except Exception as e2:
                raise RuntimeError(f"Both data sources failed: {e2}")
```

**验证**：
- `cd services/market-data && python -c "from src.data_sources.factory import DataSourceFactory; print('Data sources initialized')"`
- 测试 Tushare API 连接（需要有效的 token）

---

## Task 4: 实现 Celery 定时任务

### 4.1 创建 Celery 应用

**文件**：`apps/worker/src/celery_app.py`

```python
from celery import Celery
from datetime import timedelta
import os

# Celery configuration
CELERY_CONFIG = {
    'broker_url': os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/1'),
    'result_backend': os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/2'),
    'include': ['apps.worker.tasks'],
    'timezone': 'Asia/Shanghai',
    'enable_utc': True,
    'task_serializer': 'json',
    'result_serializer': 'json',
    'accept_content': ['json'],
    'worker_prefetch_multiplier': 1,
    'task_track_started': True,
    'task_time_limit': 3600,  # 1 hour max per task
}

app = Celery('quant_platform')
app.config_from_object(CELERY_CONFIG)

# Periodic task schedule
app.conf.beat_schedule = {
    'update-daily-data': {
        'task': 'apps.worker.tasks.update_all_daily_data',
        'schedule': timedelta(hours=1),  # Run every hour after market close
        'options': {'queue': 'market_data'}
    },
    'update-minute-data': {
        'task': 'apps.worker.tasks.update_minute_data',
        'schedule': timedelta(minutes=5),  # Run every 5 minutes during market hours
        'options': {'queue': 'market_data'}
    },
    'update-stock-list': {
        'task': 'apps.worker.tasks.update_stock_list',
        'schedule': timedelta(days=1),  # Run daily
        'options': {'queue': 'market_data'}
    },
    'cleanup-old-ticks': {
        'task': 'apps.worker.tasks.cleanup_old_tick_data',
        'schedule': timedelta(days=1),  # Run daily
        'options': {'queue': 'maintenance'}
    },
}

# Task routing
app.conf.task_routes = {
    'apps.worker.tasks.update_*': {'queue': 'market_data'},
    'apps.worker.tasks.cleanup_*': {'queue': 'maintenance'},
}
```

### 4.2 创建数据更新任务

**文件**：`apps/worker/tasks.py`

```python
from celery import Task
from datetime import datetime, timedelta
import pandas as pd
import asyncio
from typing import List, Dict
import sys
import os

# Add services/market-data to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'services', 'market-data'))

from src.data_sources.factory import DataSourceFactory
from src.repositories.market_data_repo import MarketDataRepository
from src.models.database import get_db_session
from src.utils.validators import validate_symbol, validate_date_range

from .celery_app import app

class DatabaseTask(Task):
    """Base task with database session management"""
    _db = None
    
    @property
    def db(self):
        if self._db is None:
            self._db = get_db_session()
        return self._db
    
    def after_return(self, *args, **kwargs):
        if self._db is not None:
            asyncio.run(self._db.close())

@app.task(base=DatabaseTask, bind=True)
def update_all_daily_data(self):
    """Update daily OHLCV data for all stocks"""
    try:
        repo = MarketDataRepository(self.db)
        data_source = DataSourceFactory.get_primary()
        
        # Get all active stocks
        stocks = asyncio.run(data_source.get_stock_list())
        
        # Calculate date range (last 30 days)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        updated_count = 0
        error_count = 0
        
        for stock in stocks:
            try:
                # Check if symbol is valid
                if not validate_symbol(stock['symbol']):
                    continue
                
                # Get data
                df = asyncio.run(data_source.get_daily_ohlcv(
                    stock['symbol'],
                    stock['exchange'],
                    start_date,
                    end_date
                ))
                
                if not df.empty:
                    # Save to database
                    asyncio.run(repo.save_ohlcv(df))
                    updated_count += len(df)
                
                # Rate limiting
                asyncio.run(asyncio.sleep(0.2))
                
            except Exception as e:
                error_count += 1
                print(f"Error updating {stock['symbol']}: {e}")
                continue
        
        return {
            'status': 'completed',
            'updated_records': updated_count,
            'errors': error_count,
            'total_stocks': len(stocks)
        }
        
    except Exception as e:
        return {
            'status': 'failed',
            'error': str(e)
        }

@app.task(base=DatabaseTask, bind=True)
def update_minute_data(self):
    """Update minute-level data for active stocks"""
    try:
        repo = MarketDataRepository(self.db)
        data_source = DataSourceFactory.get_primary()
        
        # Get only actively traded stocks (simplified: top 100 by market cap)
        stocks = asyncio.run(data_source.get_stock_list())
        active_stocks = sorted(stocks, key=lambda x: x.get('market_cap', 0), reverse=True)[:100]
        
        # Get last hour of data
        end_date = datetime.now()
        start_date = end_date - timedelta(hours=1)
        
        updated_count = 0
        
        for stock in active_stocks:
            try:
                df = asyncio.run(data_source.get_minute_ohlcv(
                    stock['symbol'],
                    stock['exchange'],
                    start_date,
                    end_date,
                    frequency='1m'
                ))
                
                if not df.empty:
                    asyncio.run(repo.save_ohlcv(df))
                    updated_count += len(df)
                
                asyncio.run(asyncio.sleep(0.1))
                
            except Exception as e:
                print(f"Error updating minute data for {stock['symbol']}: {e}")
                continue
        
        return {
            'status': 'completed',
            'updated_records': updated_count,
            'stocks_processed': len(active_stocks)
        }
        
    except Exception as e:
        return {
            'status': 'failed',
            'error': str(e)
        }

@app.task(base=DatabaseTask, bind=True)
def update_stock_list(self):
    """Update the list of available stocks"""
    try:
        repo = MarketDataRepository(self.db)
        data_source = DataSourceFactory.get_primary()
        
        stocks = asyncio.run(data_source.get_stock_list())
        asyncio.run(repo.save_stock_list(stocks))
        
        return {
            'status': 'completed',
            'total_stocks': len(stocks)
        }
        
    except Exception as e:
        return {
            'status': 'failed',
            'error': str(e)
        }

@app.task(base=DatabaseTask, bind=True)
def cleanup_old_tick_data(self, days_to_keep: int = 7):
    """Clean up old tick data to save storage"""
    try:
        repo = MarketDataRepository(self.db)
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        deleted_count = asyncio.run(repo.delete_ticks_before(cutoff_date))
        
        return {
            'status': 'completed',
            'deleted_records': deleted_count
        }
        
    except Exception as e:
        return {
            'status': 'failed',
            'error': str(e)
        }

@app.task
def health_check():
    """Simple health check task"""
    return {'status': 'healthy', 'timestamp': datetime.now().isoformat()}
```

### 4.3 创建数据仓库层

**文件**：`services/market-data/src/repositories/market_data_repo.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func
from sqlalchemy.dialects.postgresql import insert
import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime

from ..models.market_data import Stock, OHLCV, Tick, AdjustmentFactor, DataQuality, TradingCalendar

class MarketDataRepository:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def save_ohlcv(self, df: pd.DataFrame):
        """Save OHLCV data to database"""
        records = df.to_dict('records')
        
        for record in records:
            stmt = insert(OHLCV).values(
                time=record['time'],
                symbol=record['symbol'],
                exchange=record['exchange'],
                open=record['open'],
                high=record['high'],
                low=record['low'],
                close=record['close'],
                volume=record['volume'],
                amount=record.get('amount', 0)
            )
            # On conflict, update the record
            stmt = stmt.on_conflict_do_update(
                index_elements=['time', 'symbol', 'exchange'],
                set_=dict(
                    open=record['open'],
                    high=record['high'],
                    low=record['low'],
                    close=record['close'],
                    volume=record['volume'],
                    amount=record.get('amount', 0)
                )
            )
            await self.db.execute(stmt)
        
        await self.db.commit()
    
    async def save_stock_list(self, stocks: List[Dict]):
        """Save or update stock list"""
        for stock_data in stocks:
            stmt = insert(Stock).values(
                symbol=stock_data['symbol'],
                exchange=stock_data['exchange'],
                name=stock_data['name'],
                list_date=stock_data.get('list_date'),
                industry=stock_data.get('industry'),
                market_cap=stock_data.get('market_cap'),
                outstanding_shares=stock_data.get('outstanding_shares')
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=['symbol', 'exchange'],
                set_=dict(
                    name=stock_data['name'],
                    industry=stock_data.get('industry'),
                    market_cap=stock_data.get('market_cap'),
                    outstanding_shares=stock_data.get('outstanding_shares'),
                    updated_at=func.now()
                )
            )
            await self.db.execute(stmt)
        
        await self.db.commit()
    
    async def get_ohlcv(
        self, 
        symbol: str, 
        exchange: str, 
        start_date: datetime, 
        end_date: datetime,
        frequency: str = '1d'
    ) -> pd.DataFrame:
        """Query OHLCV data"""
        query = select(OHLCV).where(
            OHLCV.symbol == symbol,
            OHLCV.exchange == exchange,
            OHLCV.time >= start_date,
            OHLCV.time <= end_date
        ).order_by(OHLCV.time)
        
        result = await self.db.execute(query)
        rows = result.fetchall()
        
        if not rows:
            return pd.DataFrame()
        
        return pd.DataFrame([
            {
                'time': row.time,
                'open': float(row.open),
                'high': float(row.high),
                'low': float(row.low),
                'close': float(row.close),
                'volume': int(row.volume),
                'amount': float(row.amount) if row.amount else 0
            }
            for row in rows
        ])
    
    async def get_stocks(self, exchange: Optional[str] = None) -> List[Dict]:
        """Get list of stocks"""
        query = select(Stock)
        if exchange:
            query = query.where(Stock.exchange == exchange)
        
        result = await self.db.execute(query)
        rows = result.fetchall()
        
        return [
            {
                'symbol': row.symbol,
                'exchange': row.exchange,
                'name': row.name,
                'industry': row.industry,
                'list_date': row.list_date,
                'market_cap': float(row.market_cap) if row.market_cap else None,
                'outstanding_shares': float(row.outstanding_shares) if row.outstanding_shares else None
            }
            for row in rows
        ]
    
    async def delete_ticks_before(self, cutoff_date: datetime) -> int:
        """Delete tick data older than cutoff date"""
        stmt = delete(Tick).where(Tick.time < cutoff_date)
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount
```

**验证**：
- `cd apps/worker && pip install -r requirements.txt`
- `celery -A src.celery_app worker --loglevel=info -Q market_data` 启动worker
- `celery -A src.celery_app beat --loglevel=info` 启动定时任务调度器

---

## Task 5: 开发 REST API

### 5.1 创建市场数据路由

**文件**：`apps/api/src/routes/market_data.py`

```python
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from datetime import datetime, date
import pandas as pd

from ..database import get_db
from ..services.market_data_service import MarketDataService
from ...services.market_data.src.models.schemas import (
    OHLCVResponse, 
    StockResponse, 
    MarketDataQuery,
    PaginatedResponse
)

router = APIRouter(prefix="/api/v1/market-data", tags=["market-data"])

@router.get("/stocks", response_model=List[StockResponse])
async def get_stock_list(
    exchange: Optional[str] = Query(None, description="Exchange code (SH or SZ)"),
    db: AsyncSession = Depends(get_db)
):
    """Get list of all available stocks"""
    service = MarketDataService(db)
    stocks = await service.get_stock_list(exchange)
    return stocks

@router.get("/stocks/search", response_model=List[StockResponse])
async def search_stocks(
    keyword: str = Query(..., min_length=1, description="Search keyword (symbol or name)"),
    db: AsyncSession = Depends(get_db)
):
    """Search stocks by symbol or name"""
    service = MarketDataService(db)
    stocks = await service.search_stocks(keyword)
    return stocks

@router.get("/ohlcv", response_model=OHLCVResponse)
async def get_ohlcv(
    symbol: str = Query(..., description="Stock symbol"),
    exchange: str = Query(..., description="Exchange code (SH or SZ)"),
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
    frequency: str = Query("1d", description="Data frequency (1m, 5m, 15m, 30m, 60m, 1d, 1w, 1M)"),
    adjust_type: str = Query("none", description="Adjustment type (qfq, hfq, none)"),
    db: AsyncSession = Depends(get_db)
):
    """Get OHLCV data for a stock"""
    service = MarketDataService(db)
    
    # Validate parameters
    if frequency not in ['1m', '5m', '15m', '30m', '60m', '1d', '1w', '1M']:
        raise HTTPException(status_code=400, detail="Invalid frequency")
    
    if adjust_type not in ['qfq', 'hfq', 'none']:
        raise HTTPException(status_code=400, detail="Invalid adjust_type")
    
    try:
        df = await service.get_ohlcv(
            symbol=symbol,
            exchange=exchange,
            start_date=datetime.combine(start_date, datetime.min.time()),
            end_date=datetime.combine(end_date, datetime.max.time()),
            frequency=frequency,
            adjust_type=adjust_type
        )
        
        if df.empty:
            raise HTTPException(status_code=404, detail="No data found")
        
        # Convert to response format
        records = df.to_dict('records')
        return {
            'symbol': symbol,
            'exchange': exchange,
            'frequency': frequency,
            'data': records
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/adjustment-factors")
async def get_adjustment_factors(
    symbol: str = Query(..., description="Stock symbol"),
    exchange: str = Query(..., description="Exchange code (SH or SZ)"),
    start_date: date = Query(..., description="Start date"),
    end_date: date = Query(..., description="End date"),
    db: AsyncSession = Depends(get_db)
):
    """Get adjustment factors for a stock"""
    service = MarketDataService(db)
    
    factors = await service.get_adjustment_factors(
        symbol=symbol,
        exchange=exchange,
        start_date=datetime.combine(start_date, datetime.min.time()),
        end_date=datetime.combine(end_date, datetime.max.time())
    )
    
    return {
        'symbol': symbol,
        'exchange': exchange,
        'factors': factors.to_dict('records') if not factors.empty else []
    }

@router.get("/trading-calendar")
async def get_trading_calendar(
    exchange: str = Query(..., description="Exchange code (SH or SZ)"),
    start_date: date = Query(..., description="Start date"),
    end_date: date = Query(..., description="End date"),
    db: AsyncSession = Depends(get_db)
):
    """Get trading calendar"""
    service = MarketDataService(db)
    
    calendar = await service.get_trading_calendar(
        exchange=exchange,
        start_date=datetime.combine(start_date, datetime.min.time()),
        end_date=datetime.combine(end_date, datetime.max.time())
    )
    
    return {
        'exchange': exchange,
        'calendar': calendar.to_dict('records') if not calendar.empty else []
    }

@router.get("/data-quality")
async def get_data_quality(
    symbol: Optional[str] = Query(None, description="Filter by symbol"),
    exchange: Optional[str] = Query(None, description="Filter by exchange"),
    db: AsyncSession = Depends(get_db)
):
    """Get data quality information"""
    service = MarketDataService(db)
    quality_info = await service.get_data_quality(symbol, exchange)
    return quality_info
```

### 5.2 创建服务层

**文件**：`apps/api/src/services/market_data_service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
import sys
import os

# Add services/market-data to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'services', 'market-data'))

from src.repositories.market_data_repo import MarketDataRepository
from src.data_sources.factory import DataSourceFactory

class MarketDataService:
    def __init__(self, db: AsyncSession):
        self.repo = MarketDataRepository(db)
        self.data_source = DataSourceFactory.get_primary()
    
    async def get_ohlcv(
        self, 
        symbol: str, 
        exchange: str, 
        start_date: datetime, 
        end_date: datetime,
        frequency: str = '1d',
        adjust_type: str = 'none'
    ) -> pd.DataFrame:
        """Get OHLCV data from database or data source"""
        # First try to get from database
        df = await self.repo.get_ohlcv(symbol, exchange, start_date, end_date, frequency)
        
        if df.empty:
            # If not in database, fetch from data source
            df = await self.data_source.get_ohlcv(
                symbol, exchange, start_date, end_date, frequency, adjust_type
            )
            
            # Save to database for future queries
            if not df.empty:
                await self.repo.save_ohlcv(df)
        
        # Apply adjustment if needed
        if adjust_type != 'none' and not df.empty:
            df = await self._apply_adjustment(symbol, exchange, df, adjust_type)
        
        return df
    
    async def get_stock_list(self, exchange: Optional[str] = None) -> List[Dict]:
        """Get list of stocks"""
        return await self.repo.get_stocks(exchange)
    
    async def search_stocks(self, keyword: str) -> List[Dict]:
        """Search stocks by keyword"""
        stocks = await self.repo.get_stocks()
        keyword_lower = keyword.lower()
        return [
            stock for stock in stocks 
            if keyword_lower in stock['symbol'].lower() or 
               keyword_lower in stock['name'].lower()
        ]
    
    async def get_adjustment_factors(
        self, 
        symbol: str, 
        exchange: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> pd.DataFrame:
        """Get adjustment factors"""
        # Implementation depends on your data model
        return pd.DataFrame()
    
    async def get_trading_calendar(
        self, 
        exchange: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> pd.DataFrame:
        """Get trading calendar"""
        # Implementation depends on your data model
        return pd.DataFrame()
    
    async def get_data_quality(
        self, 
        symbol: Optional[str] = None, 
        exchange: Optional[str] = None
    ) -> List[Dict]:
        """Get data quality information"""
        # Implementation depends on your data model
        return []
    
    async def _apply_adjustment(
        self, 
        symbol: str, 
        exchange: str, 
        df: pd.DataFrame, 
        adjust_type: str
    ) -> pd.DataFrame:
        """Apply adjustment factors to OHLCV data"""
        # Get adjustment factors
        factors_df = await self.get_adjustment_factors(
            symbol, exchange, df['time'].min(), df['time'].max()
        )
        
        if not factors_df.empty:
            # Merge and apply factors
            df = df.merge(factors_df, on='time', how='left')
            
            if adjust_type == 'qfq':  # 前复权
                factor = df['adj_factor'].fillna(1)
            elif adjust_type == 'hfq':  # 后复权
                factor = df['adj_factor'].fillna(1).iloc[-1] / df['adj_factor'].fillna(1)
            else:
                factor = 1
            
            df['open'] = df['open'] * factor
            df['high'] = df['high'] * factor
            df['low'] = df['low'] * factor
            df['close'] = df['close'] * factor
            
            if 'adj_factor' in df.columns:
                df.drop('adj_factor', axis=1, inplace=True)
        
        return df
```

### 5.3 创建响应模型

**文件**：`services/market-data/src/models/schemas.py`

```python
from pydantic import BaseModel, Field
from typing import List, Optional, Any
from datetime import datetime, date

class OHLCVData(BaseModel):
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    amount: Optional[float] = 0

class OHLCVResponse(BaseModel):
    symbol: str
    exchange: str
    frequency: str
    data: List[OHLCVData]

class StockResponse(BaseModel):
    symbol: str
    exchange: str
    name: str
    industry: Optional[str] = None
    list_date: Optional[date] = None
    market_cap: Optional[float] = None
    outstanding_shares: Optional[float] = None

class MarketDataQuery(BaseModel):
    symbol: str
    exchange: str = Field(..., description="Exchange code (SH or SZ)")
    start_date: date
    end_date: date
    frequency: str = Field("1d", description="Data frequency")
    adjust_type: str = Field("none", description="Adjustment type")

class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    pageSize: int
    totalPages: int
```

**验证**：
- 将market_data路由注册到 `apps/api/src/main.py`
- `cd apps/api && uvicorn src.main:app --reload`
- 访问 `http://localhost:8000/api/v1/market-data/stocks` 测试API

---

## Task 6: 实现 WebSocket 实时行情推送

### 6.1 创建 WebSocket 管理器

**文件**：`apps/api/src/websocket/manager.py`

```python
from fastapi import WebSocket
from typing import Dict, List, Set
import asyncio
import json
from datetime import datetime

class ConnectionManager:
    def __init__(self):
        # Store active connections: {connection_id: websocket}
        self.active_connections: Dict[str, WebSocket] = {}
        # Store subscriptions: {symbol_exchange: set(connection_ids)}
        self.subscriptions: Dict[str, Set[str]] = {}
    
    async def connect(self, websocket: WebSocket, client_id: str):
        """Accept new WebSocket connection"""
        await websocket.accept()
        self.active_connections[client_id] = websocket
    
    def disconnect(self, client_id: str):
        """Remove disconnected client"""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
        
        # Remove from all subscriptions
        for subscribers in self.subscriptions.values():
            subscribers.discard(client_id)
    
    async def subscribe(self, client_id: str, symbol: str, exchange: str):
        """Subscribe client to a symbol"""
        key = f"{symbol}_{exchange}"
        if key not in self.subscriptions:
            self.subscriptions[key] = set()
        self.subscriptions[key].add(client_id)
    
    async def unsubscribe(self, client_id: str, symbol: str, exchange: str):
        """Unsubscribe client from a symbol"""
        key = f"{symbol}_{exchange}"
        if key in self.subscriptions:
            self.subscriptions[key].discard(client_id)
            if not self.subscriptions[key]:
                del self.subscriptions[key]
    
    async def broadcast(self, symbol: str, exchange: str, data: dict):
        """Broadcast data to all subscribers of a symbol"""
        key = f"{symbol}_{exchange}"
        if key not in self.subscriptions:
            return
        
        message = json.dumps({
            'type': 'market_data',
            'symbol': symbol,
            'exchange': exchange,
            'data': data,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        # Send to all subscribers
        disconnected = []
        for client_id in self.subscriptions[key]:
            if client_id in self.active_connections:
                try:
                    await self.active_connections[client_id].send_text(message)
                except:
                    disconnected.append(client_id)
        
        # Clean up disconnected clients
        for client_id in disconnected:
            self.disconnect(client_id)
    
    async def send_personal(self, client_id: str, message: dict):
        """Send message to specific client"""
        if client_id in self.active_connections:
            try:
                await self.active_connections[client_id].send_text(json.dumps(message))
            except:
                self.disconnect(client_id)

# Global manager instance
manager = ConnectionManager()
```

### 6.2 创建 WebSocket 路由

**文件**：`apps/api/src/routes/websocket.py`

```python
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from typing import Optional
import uuid
from ..websocket.manager import manager
from ..services.market_data_service import MarketDataService
from ..database import get_db
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()

@router.websocket("/ws/market-data")
async def market_data_websocket(
    websocket: WebSocket,
    symbol: Optional[str] = Query(None, description="Stock symbol to subscribe"),
    exchange: Optional[str] = Query(None, description="Exchange code"),
    db: AsyncSession = Depends(get_db)
):
    """WebSocket endpoint for real-time market data"""
    
    # Generate unique client ID
    client_id = str(uuid.uuid4())
    
    # Connect
    await manager.connect(websocket, client_id)
    
    # Subscribe to initial symbol if provided
    if symbol and exchange:
        await manager.subscribe(client_id, symbol, exchange)
        # Send initial data
        try:
            service = MarketDataService(db)
            df = await service.get_ohlcv(
                symbol=symbol,
                exchange=exchange,
                start_date=None,
                end_date=None,
                frequency='1d'
            )
            if not df.empty:
                latest = df.iloc[-1].to_dict()
                await manager.send_personal(client_id, {
                    'type': 'initial_data',
                    'symbol': symbol,
                    'exchange': exchange,
                    'data': latest
                })
        except Exception as e:
            await manager.send_personal(client_id, {
                'type': 'error',
                'message': str(e)
            })
    
    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                action = message.get('action')
                
                if action == 'subscribe':
                    # Subscribe to new symbol
                    sym = message.get('symbol')
                    exc = message.get('exchange')
                    if sym and exc:
                        await manager.subscribe(client_id, sym, exc)
                        await manager.send_personal(client_id, {
                            'type': 'subscribed',
                            'symbol': sym,
                            'exchange': exc
                        })
                
                elif action == 'unsubscribe':
                    # Unsubscribe from symbol
                    sym = message.get('symbol')
                    exc = message.get('exchange')
                    if sym and exc:
                        await manager.unsubscribe(client_id, sym, exc)
                        await manager.send_personal(client_id, {
                            'type': 'unsubscribed',
                            'symbol': sym,
                            'exchange': exc
                        })
                
                elif action == 'ping':
                    # Heartbeat
                    await manager.send_personal(client_id, {
                        'type': 'pong',
                        'timestamp': datetime.utcnow().isoformat()
                    })
                
            except json.JSONDecodeError:
                await manager.send_personal(client_id, {
                    'type': 'error',
                    'message': 'Invalid JSON'
                })
    
    except WebSocketDisconnect:
        manager.disconnect(client_id)
```

### 6.3 创建实时数据推送服务

**文件**：`apps/api/src/services/realtime_service.py`

```python
from ..websocket.manager import manager
import asyncio
from datetime import datetime
from typing import Dict, List
import pandas as pd

class RealtimeDataService:
    def __init__(self):
        self._running = False
        self._tasks: List[asyncio.Task] = []
    
    async def start(self):
        """Start real-time data push service"""
        self._running = True
        
        # Start background task to push updates
        self._tasks.append(asyncio.create_task(self._push_updates()))
    
    async def stop(self):
        """Stop real-time data push service"""
        self._running = False
        for task in self._tasks:
            task.cancel()
        self._tasks.clear()
    
    async def _push_updates(self):
        """Background task to push market data updates"""
        while self._running:
            try:
                # Get all subscribed symbols
                if manager.subscriptions:
                    # For each subscribed symbol, get latest data and broadcast
                    for symbol_exchange in list(manager.subscriptions.keys()):
                        symbol, exchange = symbol_exchange.rsplit('_', 1)
                        
                        # Simulate getting latest data (in production, this would come from data source)
                        # For now, we'll just send a heartbeat
                        await manager.broadcast(symbol, exchange, {
                            'type': 'heartbeat',
                            'timestamp': datetime.utcnow().isoformat()
                        })
                
                # Wait before next update (adjust based on frequency)
                await asyncio.sleep(5)  # 5 second interval
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in real-time push: {e}")
                await asyncio.sleep(1)
    
    async def push_ohlcv_update(self, symbol: str, exchange: str, ohlcv_data: Dict):
        """Push OHLCV update to subscribers"""
        await manager.broadcast(symbol, exchange, ohlcv_data)

# Global service instance
realtime_service = RealtimeDataService()
```

### 6.4 集成到 FastAPI 应用

**文件**：`apps/api/src/main.py` (更新)

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from .config import settings
from .database import init_db
from .routes.health import router as health_router
from .routes.market_data import router as market_data_router
from .routes.websocket import router as websocket_router
from .services.realtime_service import realtime_service

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    await realtime_service.start()
    yield
    # Shutdown
    await realtime_service.stop()

app = FastAPI(
    title="Quant Platform API",
    description="A-share quantitative trading platform backend",
    version="0.2.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health_router, prefix="/api/health", tags=["health"])
app.include_router(market_data_router, tags=["market-data"])
app.include_router(websocket_router, tags=["websocket"])

@app.get("/")
async def root():
    return {"message": "Quant Platform API", "version": "0.2.0"}
```

**验证**：
- 启动API：`cd apps/api && uvicorn src.main:app --reload`
- 使用WebSocket客户端连接 `ws://localhost:8000/ws/market-data?symbol=000001&exchange=SZ`
- 测试订阅/取消订阅功能
- 使用 `wscat` 或浏览器开发者工具测试

---

## Task 7: 集成测试与优化

### 7.1 创建端到端测试

**文件**：`services/market-data/tests/test_integration.py`

```python
import pytest
import asyncio
from datetime import datetime, timedelta
import pandas as pd

from src.data_sources.factory import DataSourceFactory
from src.repositories.market_data_repo import MarketDataRepository
from src.models.database import get_db_session

@pytest.fixture
def event_loop():
    loop = asyncio.get_event_loop()
    yield loop
    loop.close()

@pytest.fixture
async def db_session():
    session = get_db_session()
    yield session
    await session.close()

@pytest.mark.asyncio
async def test_tushare_daily_data(db_session):
    """Test fetching daily data from Tushare"""
    data_source = DataSourceFactory.get_primary()
    repo = MarketDataRepository(db_session)
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=10)
    
    # Fetch data
    df = await data_source.get_daily_ohlcv(
        symbol="000001",
        exchange="SZ",
        start_date=start_date,
        end_date=end_date
    )
    
    assert not df.empty
    assert len(df) > 0
    assert all(col in df.columns for col in ['time', 'open', 'high', 'low', 'close', 'volume'])
    
    # Save to database
    await repo.save_ohlcv(df)
    
    # Query back
    result_df = await repo.get_ohlcv("000001", "SZ", start_date, end_date)
    assert len(result_df) == len(df)

@pytest.mark.asyncio
async def test_stock_list(db_session):
    """Test fetching stock list"""
    data_source = DataSourceFactory.get_primary()
    
    stocks = await data_source.get_stock_list()
    
    assert len(stocks) > 0
    assert all('symbol' in stock and 'exchange' in stock for stock in stocks)

@pytest.mark.asyncio
async def test_api_ohlcv_endpoint():
    """Test REST API OHLCV endpoint"""
    import httpx
    
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "http://localhost:8000/api/v1/market-data/ohlcv",
            params={
                "symbol": "000001",
                "exchange": "SZ",
                "start_date": "2024-01-01",
                "end_date": "2024-01-31",
                "frequency": "1d"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert 'data' in data
        assert len(data['data']) > 0

@pytest.mark.asyncio
async def test_websocket_connection():
    """Test WebSocket connection"""
    import websockets
    
    uri = "ws://localhost:8000/ws/market-data?symbol=000001&exchange=SZ"
    async with websockets.connect(uri) as websocket:
        # Should receive initial data
        response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
        data = json.loads(response)
        assert data['type'] in ['initial_data', 'heartbeat']
```

### 7.2 性能优化

**文件**：`services/market-data/src/utils/optimization.py`

```python
from functools import lru_cache
import asyncio
from typing import Dict, List
import pandas as pd

class DataCache:
    """In-memory cache for frequently accessed data"""
    
    def __init__(self, max_size: int = 1000):
        self._cache: Dict[str, pd.DataFrame] = {}
        self._max_size = max_size
    
    def get(self, key: str) -> pd.DataFrame:
        return self._cache.get(key, pd.DataFrame())
    
    def set(self, key: str, df: pd.DataFrame):
        if len(self._cache) >= self._max_size:
            # Remove oldest entry
            oldest_key = next(iter(self._cache))
            del self._cache[oldest_key]
        self._cache[key] = df
    
    def invalidate(self, key: str):
        if key in self._cache:
            del self._cache[key]

# Global cache instance
cache = DataCache(max_size=1000)

async def get_cached_ohlcv(symbol: str, exchange: str, frequency: str, **kwargs) -> pd.DataFrame:
    """Get OHLCV data with caching"""
    cache_key = f"{symbol}_{exchange}_{frequency}_{kwargs.get('start_date')}_{kwargs.get('end_date')}"
    
    # Try cache first
    cached_df = cache.get(cache_key)
    if not cached_df.empty:
        return cached_df
    
    # Fetch from source (implement your fetching logic here)
    # df = await fetch_ohlcv(...)
    
    # Cache result
    if not df.empty:
        cache.set(cache_key, df)
    
    return df
```

### 7.3 监控和日志

**文件**：`services/market-data/src/utils/monitoring.py`

```python
import time
import logging
from functools import wraps
from typing import Callable
import asyncio

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('market_data')

def async_timed(func: Callable) -> Callable:
    """Decorator to measure async function execution time"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            duration = time.time() - start_time
            logger.info(f"{func.__name__} completed in {duration:.3f}s")
            return result
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"{func.__name__} failed after {duration:.3f}s: {e}")
            raise
    return wrapper

class PerformanceMonitor:
    def __init__(self):
        self.metrics = {}
    
    def record(self, metric_name: str, value: float):
        if metric_name not in self.metrics:
            self.metrics[metric_name] = []
        self.metrics[metric_name].append(value)
        
        # Keep only last 1000 values
        if len(self.metrics[metric_name]) > 1000:
            self.metrics[metric_name] = self.metrics[metric_name][-1000:]
    
    def get_stats(self, metric_name: str) -> dict:
        if metric_name not in self.metrics or not self.metrics[metric_name]:
            return {}
        
        values = self.metrics[metric_name]
        return {
            'count': len(values),
            'mean': sum(values) / len(values),
            'min': min(values),
            'max': max(values),
            'p95': sorted(values)[int(len(values) * 0.95)]
        }

# Global monitor instance
monitor = PerformanceMonitor()
```

**验证**：
- 运行测试：`cd services/market-data && pytest tests/ -v`
- 检查API响应时间：`curl -w "@curl-format.txt" -o /dev/null -s "http://localhost:8000/api/v1/market-data/ohlcv?symbol=000001&exchange=SZ&start_date=2024-01-01&end_date=2024-01-31"`
- 验证WebSocket延迟：使用 `wscat` 测试消息往返时间

---

## 验收标准清单

### 功能验收

- [ ] 可以通过REST API查询任意A股历史K线数据（日线、分钟线）
- [ ] 支持前复权、后复权、不复权三种复权方式
- [ ] 可以获取股票列表和基本信息
- [ ] 可以获取交易日历
- [ ] WebSocket实时推送延迟 < 200ms
- [ ] 数据自动更新任务稳定运行（无内存泄漏、错误恢复能力）

### 性能验收

- [ ] REST API 平均响应时间 < 100ms（缓存命中）
- [ ] REST API 平均响应时间 < 500ms（数据库查询）
- [ ] WebSocket 连接支持至少 1000 个并发客户端
- [ ] 数据库查询使用索引，无全表扫描
- [ ] Celery 任务队列无堆积

### 数据质量验收

- [ ] OHLCV 数据完整性 > 99%（对比Tushare源数据）
- [ ] 复权因子计算准确（抽样验证）
- [ ] 数据更新及时（每日收盘后1小时内完成）
- [ ] 错误数据有记录和告警

### 系统稳定性验收

- [ ] 数据源故障时自动切换到备用源
- [ ] 数据库连接失败时有重试机制
- [ ] 关键任务有监控和告警
- [ ] 日志记录完整，便于故障排查

---

## 部署配置

### Docker Compose 扩展

**文件**：`infrastructure/docker/docker-compose.yml` (扩展)

```yaml
version: '3.8'

services:
  # Existing services...
  
  # Celery Worker
  celery-worker:
    build:
      context: .
      dockerfile: apps/worker/Dockerfile
    container_name: quant-celery-worker
    environment:
      - CELERY_BROKER_URL=redis://redis:6379/1
      - CELERY_RESULT_BACKEND=redis://redis:6379/2
      - TUSHARE_TOKEN=${TUSHARE_TOKEN}
    depends_on:
      - postgres
      - redis
    volumes:
      - ./:/app
    networks:
      - quant-network

  # Celery Beat (scheduler)
  celery-beat:
    build:
      context: .
      dockerfile: apps/worker/Dockerfile
    container_name: quant-celery-beat
    command: celery -A apps.worker.src.celery_app beat --loglevel=info
    environment:
      - CELERY_BROKER_URL=redis://redis:6379/1
      - TUSHARE_TOKEN=${TUSHARE_TOKEN}
    depends_on:
      - redis
    volumes:
      - ./:/app
    networks:
      - quant-network

  # FastAPI (updated)
  api:
    build:
      context: .
      dockerfile: apps/api/Dockerfile
    container_name: quant-api
    ports:
      - "8000:8000"
    environment:
      - POSTGRES_HOST=postgres
      - REDIS_HOST=redis
      - TUSHARE_TOKEN=${TUSHARE_TOKEN}
    depends_on:
      - postgres
      - redis
    volumes:
      - ./:/app
    networks:
      - quant-network
```

### 环境变量配置

创建 `.env` 文件：

```bash
# Tushare Pro Token (需要注册获取)
TUSHARE_TOKEN=your_tushare_token_here

# Database
POSTGRES_USER=quant
POSTGRES_PASSWORD=quant_password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=quant_platform

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# Celery
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2

# Data Update
DAILY_UPDATE_TIME=18:00
MINUTE_UPDATE_INTERVAL=5
```

---

## 关键文件清单

### 核心实现文件
- `/Users/zookkk/_my/projects/quant-platform/services/market-data/src/data_sources/tushare_source.py` - Tushare数据源实现
- `/Users/zookkk/_my/projects/quant-platform/services/market-data/src/repositories/market_data_repo.py` - 数据仓库层
- `/Users/zookkk/_my/projects/quant-platform/apps/api/src/routes/market_data.py` - 市场数据REST API
- `/Users/zookkk/_my/projects/quant-platform/apps/api/src/websocket/manager.py` - WebSocket连接管理
- `/Users/zookkk/_my/projects/quant-platform/apps/worker/tasks.py` - Celery数据更新任务

### 配置和数据库文件
- `/Users/zookkk/_my/projects/quant-platform/infrastructure/docker/init-db/02-market-data-extensions.sql` - 数据库扩展脚本
- `/Users/zookkk/_my/projects/quant-platform/services/market-data/src/config.py` - 服务配置
- `/Users/zookkk/_my/projects/quant-platform/infrastructure/docker/docker-compose.yml` - Docker编排配置

### 测试文件
- `/Users/zookkk/_my/projects/quant-platform/services/market-data/tests/test_integration.py` - 集成测试

---

## 风险与缓解措施

1. **Tushare API限制**：实现速率限制和备用数据源（AKShare）
2. **数据延迟**：使用Redis缓存热点数据，优化数据库查询
3. **WebSocket连接数**：使用连接池和异步IO，支持水平扩展
4. **数据一致性**：实现数据质量监控和自动修复机制
5. **内存使用**：定期清理旧数据，使用分页查询

---

## 下一步行动

1. 获取Tushare Pro API token（需要注册账号）
2. 按照本计划逐步实现各模块
3. 每完成一个Task后执行验证步骤
4. 所有Task完成后执行集成测试
5. 编写部署文档和用户手册

---

**预计总工期**：5-7个工作日（1名全栈开发者）

**依赖外部资源**：
- Tushare Pro API token（免费版本有调用限制）
- 稳定的网络连接（访问Tushare和AKShare API）
- 足够的存储空间（历史数据可能需要数十GB）