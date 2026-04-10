import importlib.util
import sys
from typing import Dict, Any, Optional, Type
import pandas as pd

from strategy_sdk import BaseStrategy, StrategyEngine, StrategyContext


def load_strategy_module(strategy_code: str, strategy_name: str) -> Type[BaseStrategy]:
    """Dynamically load a strategy from Python source code"""
    spec = importlib.util.spec_from_loader(
        strategy_name,
        loader=importlib.util.SourcelessFileLoader(strategy_name, strategy_code)
    )
    if spec is None:
        raise ValueError(f"Could not load strategy: {strategy_name}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[strategy_name] = module
    spec.loader.exec_module(module)

    if not hasattr(module, strategy_name):
        raise ValueError(f"Strategy class '{strategy_name}' not found in code")

    strategy_class = getattr(module, strategy_name)
    if not issubclass(strategy_class, BaseStrategy):
        raise ValueError(f"Class '{strategy_name}' must inherit from BaseStrategy")

    return strategy_class


async def run_backtest(
    strategy_name: str,
    strategy_code: str,
    df: pd.DataFrame,
    symbol: str,
    exchange: str,
    initial_capital: float,
    params: Dict[str, Any],
    commission_rate: float = 0.0003,
    stamp_duty_rate: float = 0.001,
    slippage: float = 0.0,
) -> Dict:
    """Run a single backtest"""
    strategy_class = load_strategy_module(strategy_code, strategy_name)

    engine = StrategyEngine(
        strategy_class=strategy_class,
        symbol=symbol,
        exchange=exchange,
        initial_capital=initial_capital,
        commission_rate=commission_rate,
        stamp_duty_rate=stamp_duty_rate,
        slippage=slippage,
    )

    engine.context.strategy_id = strategy_name
    for key, value in params.items():
        strategy_class.params[key] = value

    engine.load_data(df)
    result = engine.run()

    return result


async def run_param_optimization(
    strategy_name: str,
    df: pd.DataFrame,
    symbol: str,
    exchange: str,
    initial_capital: float,
    param_grid: Dict[str, list],
    commission_rate: float = 0.0003,
    stamp_duty_rate: float = 0.001,
) -> Dict:
    """Run parameter optimization (grid search)"""
    strategy_code = f"""
from strategy_sdk import BaseStrategy, Bar

class {strategy_name}(BaseStrategy):
    def on_bar(self, bar: Bar):
        pass
"""
    strategy_class = load_strategy_module(strategy_code, strategy_name)

    # Generate all parameter combinations
    from itertools import product
    keys = list(param_grid.keys())
    values = [param_grid[k] for k in keys]
    combinations = list(product(*values))

    results = []
    for combo in combinations:
        params = dict(zip(keys, combo))

        engine = StrategyEngine(
            strategy_class=strategy_class,
            symbol=symbol,
            exchange=exchange,
            initial_capital=initial_capital,
            commission_rate=commission_rate,
            stamp_duty_rate=stamp_duty_rate,
        )

        engine.context.strategy_id = f"{strategy_name}_{params}"
        for k, v in params.items():
            strategy_class.params[k] = v

        engine.load_data(df)
        result = engine.run()
        result['params'] = params
        results.append(result)

    # Find best by Sharpe ratio
    best = max(results, key=lambda r: r.get('sharpe_ratio', 0))

    return {
        "best_params": best['params'],
        "best_return": best.get('total_return', 0),
        "best_sharpe": best.get('sharpe_ratio', 0),
        "best_max_drawdown": best.get('max_drawdown', 0),
        "total_combinations": len(combinations),
        "all_results": results,
    }
