from pydantic_settings import BaseSettings


class MarketDataSettings(BaseSettings):
    DEBUG: bool = True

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
