"""
Context Collector Service
Collects and compresses market data for AI Agent decision-making
"""
import hashlib
import json
import logging
import zlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Any

import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc

from .models import ContextSnapshot, OHLCV, Decision
from .config import settings

logger = logging.getLogger(__name__)


@dataclass
class MarketContext:
    """Market context data for decision-making"""
    symbol: str
    exchange: str
    timestamp: datetime

    # Price data
    current_price: Decimal
    open_price: Decimal
    high_price: Decimal
    low_price: Decimal
    volume: int
    change_pct: float

    # Technical indicators
    technical_indicators: Dict[str, float] = field(default_factory=dict)

    # Position state
    position: Dict[str, Any] = field(default_factory=dict)

    # Risk metrics
    risk_metrics: Dict[str, float] = field(default_factory=dict)

    # Historical similar scenarios
    similar_scenarios: List[Dict] = field(default_factory=list)

    # Data quality
    data_quality_score: float = 1.0

    # KG Bridge signals (NEW)
    kg_signals: Optional[Dict[str, Any]] = None
    gnn_signals: Optional[Dict[str, Any]] = None
    stock_context: Optional[Dict[str, Any]] = None


@dataclass
class CompressedSnapshot:
    """Compressed context snapshot"""
    key_metrics: Dict[str, float]
    market_state: str
    risk_state: str
    technical_signals: Dict[str, str]
    embedding: Optional[np.ndarray] = None
    embedding_quantized: Optional[bytes] = None
    compression_ratio: float = 1.0
    original_size: int = 0
    compressed_size: int = 0


class ContextCollector:
    """Collects and compresses market context for AI Agent decisions"""

    # Key metrics to extract (15-20 features for compression)
    KEY_METRICS = [
        "current_price", "change_pct", "volume",
        "ma_20", "ma_50", "rsi_14", "macd", "macd_signal",
        "bollinger_upper", "bollinger_lower", "bollinger_width",
        "atr_14", "price_vs_ma20", "price_vs_ma50",
        "intraday_range", "volume_ratio"
    ]

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def collect(self, symbol: str, exchange: str,
                     timestamp: Optional[datetime] = None) -> MarketContext:
        """Collect market context for a symbol"""
        if timestamp is None:
            timestamp = datetime.utcnow()

        # Get latest OHLCV data
        ohlcv_data = await self._get_latest_ohlcv(symbol, exchange, timestamp)
        if not ohlcv_data:
            raise ValueError(f"No OHLCV data found for {symbol}")

        # Calculate technical indicators
        technical_indicators = await self._calculate_technical_indicators(
            symbol, exchange, timestamp
        )

        # Get position state (from order-execution service)
        position = await self._get_position_state(symbol)

        # Get risk metrics (from risk-management service)
        risk_metrics = await self._get_risk_metrics(symbol, ohlcv_data)

        # Get historical similar scenarios
        similar_scenarios = await self._find_similar_scenarios(
            symbol, exchange, technical_indicators, timestamp
        )

        # Calculate data quality score
        data_quality_score = self._calculate_data_quality(ohlcv_data)

        # Fetch KG Bridge signals (NEW)
        kg_signals = await self._fetch_kg_signals(symbol)
        gnn_signals = await self._fetch_gnn_signals(symbol)
        stock_context = await self._fetch_stock_context(symbol)

        return MarketContext(
            symbol=symbol,
            exchange=exchange,
            timestamp=timestamp,
            current_price=ohlcv_data.close,
            open_price=ohlcv_data.open,
            high_price=ohlcv_data.high,
            low_price=ohlcv_data.low,
            volume=ohlcv_data.volume,
            change_pct=self._calculate_change_pct(ohlcv_data),
            technical_indicators=technical_indicators,
            position=position,
            risk_metrics=risk_metrics,
            similar_scenarios=similar_scenarios,
            data_quality_score=data_quality_score,
            kg_signals=kg_signals,
            gnn_signals=gnn_signals,
            stock_context=stock_context
        )

    async def compress(self, context: MarketContext) -> CompressedSnapshot:
        """Compress market context for LLM consumption"""
        # Extract key metrics
        key_metrics = self._extract_key_metrics(context)

        # Generate market state description
        market_state = self._generate_market_state(context)

        # Generate risk state description
        risk_state = self._generate_risk_state(context)

        # Generate technical signals
        technical_signals = self._generate_technical_signals(context)

        # Generate embedding (text summary for semantic search)
        embedding_text = self._generate_embedding_text(context)
        embedding = await self._generate_embedding(embedding_text)
        embedding_quantized = self._quantize_embedding(embedding) if embedding else None

        # Calculate compression metrics
        original_data = json.dumps({
            "symbol": context.symbol,
            "technical_indicators": context.technical_indicators,
            "position": context.position,
            "risk_metrics": context.risk_metrics,
            "similar_scenarios": context.similar_scenarios
        }, default=str).encode()

        compressed_data = zlib.compress(original_data)

        return CompressedSnapshot(
            key_metrics=key_metrics,
            market_state=market_state,
            risk_state=risk_state,
            technical_signals=technical_signals,
            embedding=embedding,
            embedding_quantized=embedding_quantized,
            compression_ratio=len(compressed_data) / len(original_data) if original_data else 1.0,
            original_size=len(original_data),
            compressed_size=len(compressed_data)
        )

    async def save_snapshot(self, context: MarketContext,
                           compressed: CompressedSnapshot) -> ContextSnapshot:
        """Save compressed snapshot to database"""
        snapshot = ContextSnapshot(
            symbol=context.symbol,
            exchange=context.exchange,
            timestamp=context.timestamp,
            key_metrics=compressed.key_metrics,
            market_state=compressed.market_state,
            risk_state=compressed.risk_state,
            technical_signals=compressed.technical_signals,
            embedding=compressed.embedding,
            embedding_quantized=compressed.embedding_quantized,
            data_quality_score=context.data_quality_score,
            compression_ratio=compressed.compression_ratio,
            original_size_bytes=compressed.original_size,
            compressed_size_bytes=compressed.compressed_size
        )

        self.db.add(snapshot)
        await self.db.flush()
        await self.db.refresh(snapshot)

        return snapshot

    # Private methods

    async def _get_latest_ohlcv(self, symbol: str, exchange: str,
                               timestamp: datetime) -> Optional[OHLCV]:
        """Get latest OHLCV data"""
        stmt = (
            select(OHLCV)
            .where(OHLCV.symbol == symbol)
            .where(OHLCV.exchange == exchange)
            .where(OHLCV.time <= timestamp)
            .order_by(desc(OHLCV.time))
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    def _calculate_technical_indicators(self, symbol: str, exchange: str,
                                       timestamp: datetime) -> Dict[str, float]:
        """Calculate technical indicators (placeholder - would integrate with indicator service)"""
        # In production, this would fetch pre-calculated indicators from the market-data service
        return {
            "ma_20": 0.0,
            "ma_50": 0.0,
            "rsi_14": 50.0,
            "macd": 0.0,
            "macd_signal": 0.0,
            "bollinger_upper": 0.0,
            "bollinger_lower": 0.0,
            "atr_14": 0.0,
        }

    async def _get_position_state(self, symbol: str) -> Dict[str, Any]:
        """Get current position state (placeholder - would integrate with order-execution service)"""
        return {
            "quantity": 0,
            "average_cost": 0.0,
            "current_pnl": 0.0,
            "pnl_pct": 0.0,
        }

    async def _get_risk_metrics(self, symbol: str, ohlcv: OHLCV) -> Dict[str, float]:
        """Get risk metrics (placeholder - would integrate with risk-management service)"""
        return {
            "position_ratio": 0.0,
            "stop_loss_distance": 1.0,
            "daily_pnl": 0.0,
            "daily_pnl_pct": 0.0,
        }

    async def _find_similar_scenarios(self, symbol: str, exchange: str,
                                     indicators: Dict,
                                     timestamp: datetime) -> List[Dict]:
        """Find historically similar market scenarios using vector similarity"""
        # In production, this would use pgvector to find similar context snapshots
        stmt = (
            select(ContextSnapshot)
            .where(ContextSnapshot.symbol == symbol)
            .where(ContextSnapshot.exchange == exchange)
            .where(ContextSnapshot.timestamp < timestamp - timedelta(days=30))
            .order_by(desc(ContextSnapshot.timestamp))
            .limit(5)
        )
        result = await self.db.execute(stmt)
        snapshots = result.scalars().all()

        return [
            {
                "timestamp": s.timestamp.isoformat(),
                "key_metrics": s.key_metrics,
                "market_state": s.market_state,
            }
            for s in snapshots
        ]

    def _calculate_data_quality(self, ohlcv: OHLCV) -> float:
        """Calculate data quality score"""
        score = 1.0

        # Check for stale data
        data_age = datetime.utcnow() - ohlcv.time
        if data_age > timedelta(hours=24):
            score -= 0.3
        elif data_age > timedelta(hours=1):
            score -= 0.1

        # Check for zero volume (potential data issue)
        if ohlcv.volume == 0:
            score -= 0.2

        return max(0.0, score)

    def _calculate_change_pct(self, ohlcv: OHLCV) -> float:
        """Calculate price change percentage"""
        # Would need previous close for accurate calculation
        return ((ohlcv.close - ohlcv.open) / ohlcv.open * 100) if ohlcv.open else 0.0

    def _extract_key_metrics(self, context: MarketContext) -> Dict[str, float]:
        """Extract key metrics from context"""
        metrics = {
            "current_price": float(context.current_price),
            "change_pct": context.change_pct,
            "volume": float(context.volume),
        }

        # Add technical indicators
        for key in self.KEY_METRICS:
            if key in context.technical_indicators:
                metrics[key] = float(context.technical_indicators[key])

        return metrics

    def _generate_market_state(self, context: MarketContext) -> str:
        """Generate human-readable market state description"""
        indicators = context.technical_indicators

        # Determine trend
        if indicators.get("ma_20", 0) > indicators.get("ma_50", 0):
            trend = "上涨趋势"
        elif indicators.get("ma_20", 0) < indicators.get("ma_50", 0):
            trend = "下跌趋势"
        else:
            trend = "震荡"

        # Determine momentum
        rsi = indicators.get("rsi_14", 50)
        if rsi > 70:
            momentum = "超买"
        elif rsi < 30:
            momentum = "超卖"
        else:
            momentum = "中性"

        return f"{trend}，RSI={rsi:.1f}（{momentum}），涨跌幅={context.change_pct:.2f}%"

    def _generate_risk_state(self, context: MarketContext) -> str:
        """Generate risk state description"""
        risk = context.risk_metrics
        return (
            f"仓位比例={risk.get('position_ratio', 0):.1%}，"
            f"止损距离={risk.get('stop_loss_distance', 0):.2%}，"
            f"日盈亏={risk.get('daily_pnl_pct', 0):.2%}"
        )

    def _generate_technical_signals(self, context: MarketContext) -> Dict[str, str]:
        """Generate technical signal labels"""
        indicators = context.technical_indicators
        signals = {}

        # Trend signal
        ma_diff = indicators.get("ma_20", 0) - indicators.get("ma_50", 0)
        if ma_diff > 0.02:
            signals["trend"] = "bullish"
        elif ma_diff < -0.02:
            signals["trend"] = "bearish"
        else:
            signals["trend"] = "neutral"

        # Momentum signal
        rsi = indicators.get("rsi_14", 50)
        if rsi > 60:
            signals["momentum"] = "strong"
        elif rsi < 40:
            signals["momentum"] = "weak"
        else:
            signals["momentum"] = "neutral"

        # Volatility signal
        atr = indicators.get("atr_14", 0)
        if atr > 0.03:
            signals["volatility"] = "high"
        elif atr < 0.01:
            signals["volatility"] = "low"
        else:
            signals["volatility"] = "normal"

        return signals

    def _generate_embedding_text(self, context: MarketContext) -> str:
        """Generate text summary for embedding"""
        return (
            f"{context.symbol} {context.exchange} "
            f"价格={context.current_price} 涨跌幅={context.change_pct:.2f}% "
            f"技术指标={json.dumps(context.technical_indicators, default=str)} "
            f"市场状态={self._generate_market_state(context)}"
        )

    async def _generate_embedding(self, text: str) -> Optional[np.ndarray]:
        """Generate embedding using text-embedding-3-small (placeholder)"""
        # In production, this would call OpenAI embedding API
        # For now, return None (embedding will be generated by LLM engine)
        return None

    def _quantize_embedding(self, embedding: np.ndarray) -> bytes:
        """Quantize embedding to int8 for storage efficiency"""
        # Scale to int8 range [-128, 127]
        scaled = np.clip(embedding * 127, -128, 127).astype(np.int8)
        return scaled.tobytes()

    @staticmethod
    def dequantize_embedding(data: bytes) -> np.ndarray:
        """Dequantize int8 embedding back to float32"""
        scaled = np.frombuffer(data, dtype=np.int8)
        return scaled.astype(np.float32) / 127.0

    # KG Bridge integration methods (NEW)

    async def _fetch_kg_signals(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Fetch KG composite signals for a symbol"""
        try:
            import httpx
            kg_bridge_url = getattr(settings, 'KG_BRIDGE_URL', 'http://kg-bridge:8007')
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{kg_bridge_url}/api/kg-bridge/signals",
                    params={"symbol": symbol}
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("signals")
                else:
                    logger.warning(f"KG signals fetch failed for {symbol}: {response.status_code}")
        except Exception as e:
            logger.warning(f"KG signals fetch error for {symbol}: {e}")
        return None

    async def _fetch_gnn_signals(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Fetch GNN signals for a symbol"""
        try:
            import httpx
            kg_bridge_url = getattr(settings, 'KG_BRIDGE_URL', 'http://kg-bridge:8007')
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{kg_bridge_url}/api/kg-bridge/gnn/signals",
                    params={"symbol": symbol}
                )
                if response.status_code == 200:
                    data = response.json()
                    if isinstance(data, list) and data:
                        return data[0]
                    return data
        except Exception as e:
            logger.warning(f"GNN signals fetch error for {symbol}: {e}")
        return None

    async def _fetch_stock_context(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Fetch stock context from KG Bridge"""
        try:
            import httpx
            kg_bridge_url = getattr(settings, 'KG_BRIDGE_URL', 'http://kg-bridge:8007')
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    f"{kg_bridge_url}/api/kg-bridge/stock-context",
                    params={"symbol": symbol, "hops": 2, "include_events_days": 30}
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("context")
        except Exception as e:
            logger.warning(f"Stock context fetch error for {symbol}: {e}")
        return None
