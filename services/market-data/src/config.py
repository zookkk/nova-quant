from pydantic_settings import BaseSettings


class MarketDataSettings(BaseSettings):
    DEBUG: bool = True

    # Tushare Pro
    TUSHARE_TOKEN: str = ""

    # Database
    MYSQL_USER: str = "quant"
    MYSQL_PASSWORD: str = "quant_password"
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_DB: str = "quant_platform"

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
        return f"mysql+aiomysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DB}"

    @property
    def sync_database_url(self) -> str:
        return f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DB}"

    class Config:
        env_file = ".env"


settings = MarketDataSettings()
