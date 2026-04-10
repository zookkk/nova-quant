import uuid
import json
import asyncio
from datetime import datetime
from typing import Dict, Any, List, Optional, Type
import pandas as pd

from .celery_app import app
from .config import settings
from .models import BacktestRun, BacktestParamOptimization
from .engine import run_backtest, run_param_optimization


@app.task(bind=True, max_retries=3)
def execute_backtest(
    self,
    strategy_name: str,
    strategy_code: str,
    symbol: str,
    exchange: str,
    start_date: str,
    end_date: str,
    initial_capital: float,
    params: Optional[Dict[str, Any]] = None,
    commission_rate: float = 0.0003,
    stamp_duty_rate: float = 0.001,
) -> Dict:
    """Execute a single backtest run"""
    run_id = str(uuid.uuid4())

    try:
        # Fetch data
        loop = asyncio.get_event_loop()
        df = loop.run_until_complete(
            fetch_ohlcv_data(symbol, exchange, start_date, end_date)
        )

        if df.empty:
            return {
                "run_id": run_id,
                "status": "failed",
                "error": "No data available for backtest",
            }

        # Run backtest
        result = loop.run_until_complete(
            run_backtest(
                strategy_name=strategy_name,
                strategy_code=strategy_code,
                df=df,
                symbol=symbol,
                exchange=exchange,
                initial_capital=initial_capital,
                params=params or {},
                commission_rate=commission_rate,
                stamp_duty_rate=stamp_duty_rate,
            )
        )

        # Store result
        loop.run_until_complete(
            store_backtest_result(run_id, strategy_name, strategy_code, symbol, exchange,
                                  start_date, end_date, initial_capital, params or {}, result)
        )

        return {
            "run_id": run_id,
            "status": "completed",
            "result": result,
        }

    except Exception as exc:
        # Store error
        loop = asyncio.get_event_loop()
        loop.run_until_complete(
            store_backtest_error(run_id, str(exc))
        )
        raise self.retry(exc=exc, countdown=60)


@app.task(bind=True, max_retries=1)
def execute_param_optimization(
    self,
    strategy_name: str,
    symbol: str,
    exchange: str,
    start_date: str,
    end_date: str,
    initial_capital: float,
    param_grid: Dict[str, List[Any]],
    commission_rate: float = 0.0003,
    stamp_duty_rate: float = 0.001,
) -> Dict:
    """Execute parameter optimization (grid search)"""
    opt_id = str(uuid.uuid4())

    try:
        loop = asyncio.get_event_loop()

        # Fetch data
        df = loop.run_until_complete(
            fetch_ohlcv_data(symbol, exchange, start_date, end_date)
        )

        if df.empty:
            return {
                "opt_id": opt_id,
                "status": "failed",
                "error": "No data available for optimization",
            }

        # Run optimization
        result = loop.run_until_complete(
            run_param_optimization(
                strategy_name=strategy_name,
                df=df,
                symbol=symbol,
                exchange=exchange,
                initial_capital=initial_capital,
                param_grid=param_grid,
                commission_rate=commission_rate,
                stamp_duty_rate=stamp_duty_rate,
            )
        )

        return {
            "opt_id": opt_id,
            "status": "completed",
            "result": result,
        }

    except Exception as exc:
        raise self.retry(exc=exc, countdown=120)


async def fetch_ohlcv_data(symbol: str, exchange: str,
                           start_date: str, end_date: str) -> pd.DataFrame:
    """Fetch OHLCV data from database"""
    # Simplified - would use actual DB connection
    return pd.DataFrame()


async def store_backtest_result(run_id: str, strategy_name: str, strategy_code: str,
                                symbol: str, exchange: str, start_date: str, end_date: str,
                                initial_capital: float, params: Dict, result: Dict):
    """Store backtest result to database"""
    pass


async def store_backtest_error(run_id: str, error: str):
    """Store backtest error to database"""
    pass
