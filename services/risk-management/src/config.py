from pydantic_settings import BaseSettings
from typing import Dict, List


class RiskManagementSettings(BaseSettings):
    # Default risk limits
    DEFAULT_MAX_POSITION_PCT: float = 0.20  # Max 20% in single stock
    DEFAULT_MAX_TOTAL_POSITION_PCT: float = 0.95  # Max 95% total position
    DEFAULT_STOP_LOSS_PCT: float = 0.08  # 8% stop loss
    DEFAULT_TAKE_PROFIT_PCT: float = 0.30  # 30% take profit
    DEFAULT_MAX_DAILY_LOSS_PCT: float = 0.05  # 5% max daily loss

    # Database
    POSTGRES_USER: str = "quant"
    POSTGRES_PASSWORD: str = "quant_password"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "quant_platform"

    class Config:
        env_file = ".env"


settings = RiskManagementSettings()
