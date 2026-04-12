from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from .config import settings
from .database import init_db
from .routes.health import router as health_router
from .routes.market_data import router as market_data_router
from .routes.websocket import router as websocket_router
from .routes.websocket_agent import router as websocket_agent_router
from .routes.backtest import router as backtest_router
from .routes.trading import router as trading_router
from .routes.risk_management import router as risk_management_router
from .routes.kg_bridge_proxy import router as kg_bridge_proxy_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize database connection
    await init_db()
    yield
    # Shutdown: close database connection
    pass


app = FastAPI(
    title="Quant Platform API",
    description="A-share quantitative trading platform backend",
    version="0.1.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router, prefix="/api/health", tags=["health"])
app.include_router(market_data_router, tags=["market-data"])
app.include_router(websocket_router, tags=["websocket"])
app.include_router(websocket_agent_router, tags=["agent"])
app.include_router(backtest_router, tags=["backtest"])
app.include_router(trading_router, tags=["trading"])
app.include_router(risk_management_router, tags=["risk-management"])
app.include_router(kg_bridge_proxy_router, tags=["kg-bridge"])


@app.get("/")
async def root():
    return {"message": "Quant Platform API", "version": "0.1.0"}
