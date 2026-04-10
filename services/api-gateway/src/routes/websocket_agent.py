import json
import asyncio
from typing import Dict, Set, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from datetime import datetime
from uuid import UUID

router = APIRouter(prefix="/api/ws", tags=["websocket"])


class DecisionConnectionManager:
    """Manage WebSocket connections for real-time decision streaming"""

    def __init__(self):
        # Connections organized by strategy_id and symbol
        self.connections_by_strategy: Dict[str, Set[WebSocket]] = {}
        self.connections_by_symbol: Dict[str, Set[WebSocket]] = {}
        self.all_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket,
                     strategy_id: Optional[str] = None,
                     symbol: Optional[str] = None):
        """Connect a new WebSocket client"""
        await websocket.accept()
        self.all_connections.add(websocket)

        if strategy_id:
            if strategy_id not in self.connections_by_strategy:
                self.connections_by_strategy[strategy_id] = set()
            self.connections_by_strategy[strategy_id].add(websocket)

        if symbol:
            if symbol not in self.connections_by_symbol:
                self.connections_by_symbol[symbol] = set()
            self.connections_by_symbol[symbol].add(websocket)

    def disconnect(self, websocket: WebSocket,
                  strategy_id: Optional[str] = None,
                  symbol: Optional[str] = None):
        """Disconnect a WebSocket client"""
        self.all_connections.discard(websocket)

        if strategy_id and strategy_id in self.connections_by_strategy:
            self.connections_by_strategy[strategy_id].discard(websocket)
            if not self.connections_by_strategy[strategy_id]:
                del self.connections_by_strategy[strategy_id]

        if symbol and symbol in self.connections_by_symbol:
            self.connections_by_symbol[symbol].discard(websocket)
            if not self.connections_by_symbol[symbol]:
                del self.connections_by_symbol[symbol]

    async def broadcast(self, message: dict,
                       strategy_id: Optional[str] = None,
                       symbol: Optional[str] = None):
        """Broadcast message to filtered connections"""
        if not self.all_connections:
            return

        # Determine target connections
        if strategy_id and symbol:
            # Intersection of strategy and symbol subscribers
            strategy_cons = self.connections_by_strategy.get(strategy_id, set())
            symbol_cons = self.connections_by_symbol.get(symbol, set())
            targets = strategy_cons & symbol_cons
        elif strategy_id:
            targets = self.connections_by_strategy.get(strategy_id, set())
        elif symbol:
            targets = self.connections_by_symbol.get(symbol, set())
        else:
            targets = self.all_connections.copy()

        if not targets:
            return

        # Send to all targets
        disconnected = set()
        for connection in targets:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.add(connection)

        # Clean up disconnected clients
        for conn in disconnected:
            self.all_connections.discard(conn)
            for sid in list(self.connections_by_strategy.keys()):
                self.connections_by_strategy[sid].discard(conn)
            for sym in list(self.connections_by_symbol.keys()):
                self.connections_by_symbol[sym].discard(conn)

    async def broadcast_decision_event(self, event_type: str,
                                       decision_id: str,
                                       payload: dict,
                                       strategy_id: Optional[str] = None,
                                       symbol: Optional[str] = None):
        """Broadcast a decision event"""
        message = {
            "type": "decision_event",
            "event_type": event_type,
            "decision_id": decision_id,
            "phase": self._event_to_phase(event_type),
            "payload": payload,
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.broadcast(message, strategy_id, symbol)

    def _event_to_phase(self, event_type: str) -> str:
        """Map event type to phase"""
        mapping = {
            "context_collected": "context_collecting",
            "analysis_started": "analyzing",
            "decision_made": "decided",
            "execution_started": "executing",
            "execution_completed": "completed",
            "execution_failed": "failed"
        }
        return mapping.get(event_type, "unknown")


# Global connection manager for decisions
decision_manager = DecisionConnectionManager()


@router.websocket("/agent/decisions")
async def agent_decisions_websocket(
    websocket: WebSocket,
    strategy_id: Optional[str] = Query(None, description="Filter by strategy ID"),
    symbol: Optional[str] = Query(None, description="Filter by symbol"),
):
    """
    WebSocket endpoint for real-time AI Agent decision streaming.

    Query params:
    - strategy_id: Optional filter by strategy ID
    - symbol: Optional filter by symbol

    Messages to client:
    {
        "type": "decision_event",
        "event_type": "decision_made",
        "decision_id": "uuid",
        "phase": "decided",
        "payload": {
            "action": "buy",
            "symbol": "000001.SZ",
            "confidence": 0.75,
            "reasoning": "...",
            "market_regime": "trending_up"
        },
        "timestamp": "2026-04-10T10:30:00Z"
    }
    """
    await decision_manager.connect(websocket, strategy_id, symbol)

    try:
        while True:
            try:
                # Wait for client messages with timeout for heartbeat
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                message = json.loads(data)

                action = message.get("action")

                if action == "subscribe":
                    new_strategy = message.get("strategy_id")
                    new_symbol = message.get("symbol")
                    if new_strategy or new_symbol:
                        await decision_manager.connect(websocket, new_strategy, new_symbol)

                elif action == "unsubscribe":
                    old_strategy = message.get("strategy_id")
                    old_symbol = message.get("symbol")
                    if old_strategy or old_symbol:
                        decision_manager.disconnect(websocket, old_strategy, old_symbol)

            except asyncio.TimeoutError:
                # Send heartbeat
                await websocket.send_json({
                    "type": "heartbeat",
                    "timestamp": datetime.utcnow().isoformat()
                })
            except WebSocketDisconnect:
                break

    except WebSocketDisconnect:
        pass
    finally:
        decision_manager.disconnect(websocket, strategy_id, symbol)


@router.websocket("/agent/decisions/all")
async def agent_decisions_all_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for all decision events (no filtering).
    Useful for admin/monitoring dashboards.
    """
    await decision_manager.connect(websocket)

    try:
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                # Process client messages if needed
            except asyncio.TimeoutError:
                await websocket.send_json({
                    "type": "heartbeat",
                    "timestamp": datetime.utcnow().isoformat()
                })
            except WebSocketDisconnect:
                break

    except WebSocketDisconnect:
        pass
    finally:
        decision_manager.disconnect(websocket)


# ============================================
# Helper functions for pushing decision events
# ============================================

async def push_decision_created(decision_data: dict,
                               strategy_id: Optional[str] = None,
                               symbol: Optional[str] = None):
    """Push a new decision created event"""
    await decision_manager.broadcast_decision_event(
        event_type="decision_made",
        decision_id=str(decision_data.get("id", "")),
        payload={
            "action": decision_data.get("action"),
            "symbol": decision_data.get("symbol"),
            "confidence": decision_data.get("confidence"),
            "reasoning": decision_data.get("reasoning", "")[:200],
            "market_regime": decision_data.get("market_regime")
        },
        strategy_id=strategy_id,
        symbol=symbol
    )


async def push_decision_executing(decision_id: str,
                                 strategy_id: Optional[str] = None,
                                 symbol: Optional[str] = None):
    """Push a decision execution started event"""
    await decision_manager.broadcast_decision_event(
        event_type="execution_started",
        decision_id=decision_id,
        payload={"status": "executing"},
        strategy_id=strategy_id,
        symbol=symbol
    )


async def push_decision_completed(decision_id: str,
                                 execution_data: dict,
                                 strategy_id: Optional[str] = None,
                                 symbol: Optional[str] = None):
    """Push a decision execution completed event"""
    await decision_manager.broadcast_decision_event(
        event_type="execution_completed",
        decision_id=decision_id,
        payload=execution_data,
        strategy_id=strategy_id,
        symbol=symbol
    )


async def push_decision_failed(decision_id: str,
                              error: str,
                              strategy_id: Optional[str] = None,
                              symbol: Optional[str] = None):
    """Push a decision execution failed event"""
    await decision_manager.broadcast_decision_event(
        event_type="execution_failed",
        decision_id=decision_id,
        payload={"error": error},
        strategy_id=strategy_id,
        symbol=symbol
    )


async def push_regime_detected(regime_data: dict,
                              symbol: Optional[str] = None):
    """Push a market regime detection event"""
    message = {
        "type": "regime_detected",
        "regime": regime_data.get("regime"),
        "confidence": regime_data.get("confidence"),
        "symbol": symbol,
        "timestamp": datetime.utcnow().isoformat()
    }

    if symbol:
        await decision_manager.broadcast(message, symbol=symbol)
    else:
        await decision_manager.broadcast(message)


async def push_strategy_signal(signal_data: dict,
                              strategy_id: Optional[str] = None,
                              symbol: Optional[str] = None):
    """Push a strategy signal event"""
    message = {
        "type": "strategy_signal",
        "strategy_name": signal_data.get("strategy_name"),
        "action": signal_data.get("action"),
        "confidence": signal_data.get("confidence"),
        "symbol": signal_data.get("symbol"),
        "timestamp": datetime.utcnow().isoformat()
    }

    await decision_manager.broadcast(message, strategy_id, symbol)
