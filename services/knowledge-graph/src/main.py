"""
知识图谱服务主入口
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import settings
from src.routes.graph_routes import router as graph_router
from src.repositories.neo4j_repository import get_neo4j_connection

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

    # 连接 Neo4j
    conn = get_neo4j_connection()
    if conn.connect():
        logger.info("Neo4j 连接成功")
    else:
        logger.warning("Neo4j 连接失败，部分功能可能不可用")

    yield

    # 关闭时清理
    logger.info("正在关闭应用...")
    conn.disconnect()
    logger.info("应用已关闭")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="股票知识图谱服务 - 提供图数据存储、查询和分析能力",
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
app.include_router(graph_router)


@app.get("/health")
async def health_check():
    """健康检查"""
    conn = get_neo4j_connection()
    neo4j_status = "connected" if conn.driver else "disconnected"
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "neo4j": neo4j_status
    }


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
