"""
WebSocket 推送服务

实时推送图谱更新事件到前端
"""
import json
import logging
from typing import Dict, Any, Set
from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self):
        # 活跃连接 {websocket: set of symbols}
        self.active_connections: Dict[WebSocket, Set[str]] = {}
        # 按符号索引的连接 {symbol: set of websockets}
        self.symbol_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, symbols: Set[str]):
        """接受连接并注册订阅"""
        await websocket.accept()
        self.active_connections[websocket] = symbols

        # 按符号索引
        for symbol in symbols:
            if symbol not in self.symbol_connections:
                self.symbol_connections[symbol] = set()
            self.symbol_connections[symbol].add(websocket)

        logger.info(f"WebSocket 连接已建立: {len(self.active_connections)} 个连接")

    def disconnect(self, websocket: WebSocket):
        """断开连接并清理"""
        if websocket in self.active_connections:
            symbols = self.active_connections.pop(websocket)
            for symbol in symbols:
                if symbol in self.symbol_connections:
                    self.symbol_connections[symbol].discard(websocket)

        logger.info(f"WebSocket 连接已断开: {len(self.active_connections)} 个连接")

    async def broadcast(self, message: Dict[str, Any], symbols: Set[str] = None):
        """
        广播消息

        Args:
            message: 消息内容
            symbols: 目标符号集合，None 表示广播给所有连接
        """
        if not symbols:
            # 广播给所有连接
            disconnected = set()
            for websocket in self.active_connections:
                try:
                    await websocket.send_json(message)
                except Exception:
                    disconnected.add(websocket)
            # 清理断开的连接
            for ws in disconnected:
                self.disconnect(ws)
        else:
            # 广播给订阅了特定符号的连接
            target_connections = set()
            for symbol in symbols:
                if symbol in self.symbol_connections:
                    target_connections.update(self.symbol_connections[symbol])

            disconnected = set()
            for websocket in target_connections:
                try:
                    await websocket.send_json(message)
                except Exception:
                    disconnected.add(websocket)
            for ws in disconnected:
                self.disconnect(ws)

    async def send_personal(self, websocket: WebSocket, message: Dict[str, Any]):
        """发送个人消息"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"发送个人消息失败: {e}")

    def get_connection_count(self) -> int:
        """获取连接数量"""
        return len(self.active_connections)

    def get_symbol_subscribers(self, symbol: str) -> int:
        """获取符号订阅者数量"""
        return len(self.symbol_connections.get(symbol, set()))


# 全局连接管理器
_manager: ConnectionManager = ConnectionManager()


def get_connection_manager() -> ConnectionManager:
    """获取连接管理器"""
    return _manager


class WebSocketBroadcaster:
    """WebSocket 广播器"""

    def __init__(self, connection_manager: ConnectionManager):
        """
        初始化广播器

        Args:
            connection_manager: 连接管理器
        """
        self.connection_manager = connection_manager

    async def broadcast_graph_update(
        self,
        symbol: str,
        change_type: str,
        data: Dict[str, Any],
    ):
        """
        广播图谱更新事件

        Args:
            symbol: 股票代码
            change_type: 变更类型 (node_added, node_updated, relation_added)
            data: 变更数据
        """
        message = {
            "type": "graph_update",
            "symbol": symbol,
            "change_type": change_type,
            "data": data,
        }

        await self.connection_manager.broadcast(
            message,
            symbols={symbol} if symbol != "*" else None,
        )

    async def broadcast_signal_update(
        self,
        symbol: str,
        signal: str,
        score: float,
    ):
        """
        广播信号更新事件

        Args:
            symbol: 股票代码
            signal: 信号 (BUY/HOLD/SELL)
            score: 置信度
        """
        message = {
            "type": "signal_update",
            "symbol": symbol,
            "signal": signal,
            "score": score,
        }

        await self.connection_manager.broadcast(
            message,
            symbols={symbol} if symbol != "*" else None,
        )

    async def broadcast_pagerank_update(
        self,
        symbol: str,
        pagerank: float,
        rank_change: float,
    ):
        """
        广播 PageRank 更新事件

        Args:
            symbol: 股票代码
            pagerank: 当前 PageRank 值
            rank_change: 变化量
        """
        message = {
            "type": "pagerank_update",
            "symbol": symbol,
            "pagerank": pagerank,
            "rank_change": rank_change,
        }

        await self.connection_manager.broadcast(
            message,
            symbols={symbol} if symbol != "*" else None,
        )


# 全局广播器
_broadcaster: WebSocketBroadcaster = None


def get_websocket_broadcaster() -> WebSocketBroadcaster:
    """获取 WebSocket 广播器"""
    global _broadcaster

    if _broadcaster is None:
        _broadcaster = WebSocketBroadcaster(get_connection_manager())

    return _broadcaster
