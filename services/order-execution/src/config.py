from pydantic_settings import BaseSettings


class OrderExecutionSettings(BaseSettings):
    MYSQL_USER: str = "quant"
    MYSQL_PASSWORD: str = "quant_password"
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_DB: str = "quant_platform"

    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379

    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # Broker simulation mode
    BROKER_SIMULATE: bool = True

    # Default commission and fees
    COMMISSION_RATE: float = 0.0003
    STAMP_DUTY_RATE: float = 0.001
    TRANSFER_FEE_RATE: float = 0.00002

    @property
    def async_database_url(self) -> str:
        return f"mysql+aiomysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DB}"

    class Config:
        env_file = ".env"


settings = OrderExecutionSettings()
