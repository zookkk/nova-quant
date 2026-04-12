"""
知识图谱服务配置模块
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """服务配置"""

    # 基础配置
    APP_NAME: str = "Knowledge Graph Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # MySQL 配置
    MYSQL_USER: str
    MYSQL_PASSWORD: str
    MYSQL_HOST: str = "mysql"
    MYSQL_PORT: int = 3306
    MYSQL_DATABASE: str = "quant_platform"

    # Neo4j 配置
    NEO4J_URI: str = "neo4j://neo4j:7687"
    NEO4J_USER: str
    NEO4J_PASSWORD: str
    NEO4J_DATABASE: Optional[str] = None

    # Redis 配置
    REDIS_URL: str = "redis://redis:6379/6"

    # Celery 配置
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/6"

    # Tushare 配置
    TUSHARE_TOKEN: Optional[str] = None

    # 向量嵌入配置
    EMBEDDING_MODEL: str = "bge-m3"
    EMBEDDING_DIMENSION: int = 768

    # API 配置
    API_PREFIX: str = "/api/graph"
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000", "http://127.0.0.1:5173"]

    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def DATABASE_URL(self) -> str:
        """构建 MySQL 数据库连接 URL"""
        return (
            f"mysql+aiomysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
        )


settings = Settings()
