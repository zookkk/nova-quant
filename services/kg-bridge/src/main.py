"""
KG Bridge 服务主入口

集成以下前沿框架:
- LlamaIndex: Graph RAG 混合检索
- PyTorch Geometric: 图神经网络 (GAT)
- DoWhy + EconML: 因果推断
- Bytewax: 流式数据处理
- sentence-transformers: 向量化
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import settings
from src.routes.health import router as health_router

# 配置日志
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    logger.info(f"启动 {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"LlamaIndex 缓存目录: {settings.LLAMA_INDEX_CACHE_DIR}")
    logger.info(f"GNN 模型目录: {settings.GNN_MODEL_DIR}")
    logger.info(f"向量化模型: {settings.EMBEDDING_MODEL} ({settings.EMBEDDING_DIMENSION}维)")

    yield

    # 关闭时清理
    logger.info("正在关闭应用...")
    logger.info("应用已关闭")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="知识图谱桥接服务 - 集成 Graph RAG、GNN、因果推断和流式处理",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
from src.routes.kg_bridge_routes import router as kg_bridge_router

app.include_router(health_router, prefix=settings.API_PREFIX)
app.include_router(kg_bridge_router)


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "api_prefix": settings.API_PREFIX,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
