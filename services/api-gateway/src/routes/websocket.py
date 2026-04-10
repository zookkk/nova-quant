import json
import asyncio
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from datetime import datetime

router = APIRouter(prefix="/api/ws", tags=["websocket"])


class ConnectionManager:
    """Manage WebSocket connections for real-time market data"""

    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, symbol: str):
        await websocket.accept()
        if symbol not in self.active_connections:
            self.active_connections[symbol] = set()
        self.active_connections[symbol].add(websocket)

    def disconnect(self, websocket: WebSocket, symbol: str):
        if symbol in self.active_connections:
            self.active_connections[symbol].discard(websocket)
            if not self.active_connections[symbol]:
                del self.active_connections[symbol]

    async def broadcast(self, symbol: str, message: dict):
        """Broadcast message to all connections for a symbol"""
        if symbol in self.active_connections:
            disconnected = set()
            for connection in self.active_connections[symbol]:
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected.add(connection)
            # Remove disconnected clients
            for conn in disconnected:
                self.active_connections[symbol].discard(conn)


manager = ConnectionManager()


@router.websocket("/market/realtime")
async def market_realtime_websocket(
    websocket: WebSocket,
    symbols: str = Query(..., description="Comma-separated symbols, e.g., 000001.SZ,600000.SH"),
):
    """
    WebSocket endpoint for real-time market data.

    Query params:
    - symbols: Comma-separated list of symbols in tushare format (e.g., 000001.SZ,600000.SH)

    Messages from client:
    - {"action": "subscribe", "symbol": "000001.SZ"}
    - {"action": "unsubscribe", "symbol": "000001.SZ"}

    Messages to client:
    - {"symbol": "000001.SZ", "time": "2024-01-01T10:00:00", "price": 10.5, "volume": 1000, ...}
    """
    symbol_list = [s.strip() for s in symbols.split(',')]

    for symbol in symbol_list:
        await manager.connect(websocket, symbol)

    try:
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                message = json.loads(data)

                action = message.get("action")
                symbol = message.get("symbol")

                if action == "subscribe" and symbol:
                    await manager.connect(websocket, symbol)
                elif action == "unsubscribe" and symbol:
                    manager.disconnect(websocket, symbol)

            except asyncio.TimeoutError:
                # Send heartbeat
                await websocket.send_json({"type": "heartbeat", "time": datetime.utcnow().isoformat()})
            except WebSocketDisconnect:
                break

    except WebSocketDisconnect:
        pass
    finally:
        for symbol in symbol_list:
            manager.disconnect(websocket, symbol)


async def push_market_data(symbol: str, data: dict):
    """Helper function to push market data to WebSocket clients"""
    message = {
        "type": "market_data",
        "symbol": symbol,
        "time": datetime.utcnow().isoformat(),
        **data,
    }
    await manager.broadcast(symbol, message)
