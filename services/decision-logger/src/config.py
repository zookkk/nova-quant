from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Decision logger service configuration"""

    # Service
    service_name: str = "decision-logger"
    log_level: str = "INFO"
    debug: bool = False

    # Database
    database_url: str = "postgresql+asyncpg://quant:quant_password@localhost:5432/quant_platform"

    # Redis
    redis_url: str = "redis://localhost:6379/3"

    # LLM API
    llm_api_key: Optional[str] = None
    llm_api_base_url: Optional[str] = None
    llm_model: str = "claude-opus-4-6"

    # Decision parameters
    default_temperature: float = 0.0
    default_seed: int = 42
    default_max_tokens: int = 2048

    # Consistency check
    consensus_min_votes: int = 3
    consensus_threshold: float = 0.8

    # Confidence thresholds
    min_confidence_threshold: float = 0.4
    high_confidence_threshold: float = 0.8

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
