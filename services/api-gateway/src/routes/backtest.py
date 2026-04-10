from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/api/backtest", tags=["backtest"])


class BacktestRequest(BaseModel):
    strategy_name: str
    strategy_code: str
    symbol: str
    exchange: str
    start_date: datetime
    end_date: datetime
    initial_capital: float = 100000.0
    params: Optional[Dict[str, Any]] = None
    commission_rate: float = 0.0003
    stamp_duty_rate: float = 0.001


class ParamOptimizationRequest(BaseModel):
    strategy_name: str
    strategy_code: str
    symbol: str
    exchange: str
    start_date: datetime
    end_date: datetime
    initial_capital: float = 100000.0
    param_grid: Dict[str, List[Any]]


@router.post("/run")
async def run_backtest(request: BacktestRequest):
    """Run a single backtest"""
    from services.backtest.src.tasks import execute_backtest

    task = execute_backtest.delay(
        strategy_name=request.strategy_name,
        strategy_code=request.strategy_code,
        symbol=request.symbol,
        exchange=request.exchange,
        start_date=request.start_date.isoformat(),
        end_date=request.end_date.isoformat(),
        initial_capital=request.initial_capital,
        params=request.params,
        commission_rate=request.commission_rate,
        stamp_duty_rate=request.stamp_duty_rate,
    )

    return {"task_id": task.id, "status": "queued"}


@router.post("/optimize")
async def optimize_params(request: ParamOptimizationRequest):
    """Run parameter optimization (grid search)"""
    from services.backtest.src.tasks import execute_param_optimization

    task = execute_param_optimization.delay(
        strategy_name=request.strategy_name,
        symbol=request.symbol,
        exchange=request.exchange,
        start_date=request.start_date.isoformat(),
        end_date=request.end_date.isoformat(),
        initial_capital=request.initial_capital,
        param_grid=request.param_grid,
    )

    return {"task_id": task.id, "status": "queued"}


@router.get("/result/{task_id}")
async def get_backtest_result(task_id: str):
    """Get backtest result by task ID"""
    from celery.result import AsyncResult
    from services.backtest.src.celery_app import app

    result = AsyncResult(task_id, app=app)

    if result.state == "PENDING":
        return {"task_id": task_id, "status": "pending"}
    elif result.state == "STARTED":
        return {"task_id": task_id, "status": "running"}
    elif result.state == "SUCCESS":
        return {"task_id": task_id, "status": "completed", "result": result.result}
    elif result.state == "FAILURE":
        return {"task_id": task_id, "status": "failed", "error": str(result.info)}

    return {"task_id": task_id, "status": result.state}


@router.get("/runs")
async def list_backtest_runs(limit: int = 20):
    """List recent backtest runs"""
    return []


@router.get("/runs/{run_id}")
async def get_backtest_run(run_id: str):
    """Get details of a specific backtest run"""
    return {}
