"""
KG Bridge 服务配置模块

集成以下前沿框架的配置:
- LlamaIndex >=0.10.0: Graph RAG 混合检索
- PyTorch Geometric >=2.4.0: 图神经网络
- DoWhy >=0.10 + EconML >=0.14: 因果推断
- Bytewax >=0.18: 流式数据处理
- sentence-transformers >=2.2.0: 向量化 (BAAI/bge-m3)
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """服务配置"""

    # 基础配置
    APP_NAME: str = "KG Bridge Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # MySQL 配置
    MYSQL_USER: str
    MYSQL_PASSWORD: str
    MYSQL_HOST: str
    MYSQL_PORT: int = 3306
    MYSQL_DATABASE: str = "quant_platform"

    # Neo4j 配置
    NEO4J_URI: str
    NEO4J_USER: str
    NEO4J_PASSWORD: str
    NEO4J_DATABASE: Optional[str] = None

    # Redis 配置
    REDIS_URL: str

    # Celery 配置
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str

    # LlamaIndex 配置
    LLAMA_INDEX_CACHE_DIR: str = "/tmp/llama_index_cache"
    LLAMA_INDEX_CHUNK_SIZE: int = 512
    LLAMA_INDEX_CHUNK_OVERLAP: int = 64

    # 向量化配置
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    EMBEDDING_DIMENSION: int = 768
    EMBEDDING_DEVICE: str = "cpu"  # cpu / cuda

    # PyTorch Geometric 配置
    GNN_MODEL_DIR: str = "/tmp/gnn_models"
    GNN_HIDDEN_DIM: int = 128
    GNN_NUM_HEADS: int = 4
    GNN_NUM_LAYERS: int = 3
    GNN_DROPOUT: float = 0.3
    GNN_LEARNING_RATE: float = 0.001
    GNN_BATCH_SIZE: int = 64
    GNN_EPOCHS: int = 50
    GNN_TRAIN_SCHEDULE: str = "0 18 * * *"  # 每天 18:00 重训

    # DoWhy 因果推断配置
    CAUSAL_NUM_BOOTSTRAP: int = 100
    CAUSAL_CONFIDENCE_LEVEL: float = 0.95
    CAUSAL_MIN_OBSERVATIONS: int = 30

    # Bytewax 流式处理配置
    STREAMING_BATCH_SIZE: int = 100
    STREAMING_TIMEOUT_SECONDS: int = 5
    STREAMING_CHECKPOINT_DIR: str = "/tmp/bytewax_checkpoints"

    # 个体图谱缓存配置
    STOCK_CONTEXT_CACHE_TTL: int = 3600  # 1小时
    STOCK_CONTEXT_MAX_CACHED: int = 100  # 最多缓存100只股票

    # API 配置
    API_PREFIX: str = "/api/kg-bridge"
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000", "http://127.0.0.1:5173"]

    # 外部数据源配置
    TUSHARE_TOKEN: Optional[str] = None
    AKSHARE_TOKEN: Optional[str] = None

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

    @property
    def llama_index_config(self) -> dict:
        """LlamaIndex 配置"""
        return {
            "cache_dir": self.LLAMA_INDEX_CACHE_DIR,
            "chunk_size": self.LLAMA_INDEX_CHUNK_SIZE,
            "chunk_overlap": self.LLAMA_INDEX_CHUNK_OVERLAP,
        }

    @property
    def gnn_config(self) -> dict:
        """GNN 模型配置"""
        return {
            "model_dir": self.GNN_MODEL_DIR,
            "hidden_dim": self.GNN_HIDDEN_DIM,
            "num_heads": self.GNN_NUM_HEADS,
            "num_layers": self.GNN_NUM_LAYERS,
            "dropout": self.GNN_DROPOUT,
            "learning_rate": self.GNN_LEARNING_RATE,
            "batch_size": self.GNN_BATCH_SIZE,
            "epochs": self.GNN_EPOCHS,
        }

    @property
    def causal_config(self) -> dict:
        """因果推断配置"""
        return {
            "num_bootstrap": self.CAUSAL_NUM_BOOTSTRAP,
            "confidence_level": self.CAUSAL_CONFIDENCE_LEVEL,
            "min_observations": self.CAUSAL_MIN_OBSERVATIONS,
        }


settings = Settings()
