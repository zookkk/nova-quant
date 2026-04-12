"""
流式处理服务

使用 Bytewax 实现实时图谱更新和推送
"""
import json
import logging
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
import asyncio

logger = logging.getLogger(__name__)


class StreamingEvent:
    """流式事件"""

    def __init__(
        self,
        event_type: str,
        data: Dict[str, Any],
        timestamp: Optional[str] = None,
        symbol: Optional[str] = None,
    ):
        self.event_type = event_type
        self.data = data
        self.timestamp = timestamp or datetime.now().isoformat()
        self.symbol = symbol

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.event_type,
            "symbol": self.symbol,
            "data": self.data,
            "timestamp": self.timestamp,
        }


class StreamingService:
    """流式处理服务"""

    def __init__(self, neo4j_connection=None):
        """
        初始化流式处理服务

        Args:
            neo4j_connection: Neo4j 连接实例
        """
        self.neo4j = neo4j_connection
        self._running = False
        self._subscribers: List[Callable] = []
        self._event_queue: asyncio.Queue = asyncio.Queue()

    def subscribe(self, callback: Callable):
        """订阅事件"""
        self._subscribers.append(callback)
        logger.info(f"新增事件订阅器: {callback.__name__}")

    def unsubscribe(self, callback: Callable):
        """取消订阅"""
        if callback in self._subscribers:
            self._subscribers.remove(callback)

    async def emit(self, event: StreamingEvent):
        """发送事件"""
        event_dict = event.to_dict()

        # 放入队列
        await self._event_queue.put(event_dict)

        # 通知订阅器
        for callback in self._subscribers:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(event_dict)
                else:
                    callback(event_dict)
            except Exception as e:
                logger.error(f"事件回调失败: {e}")

    async def start(self):
        """启动流式处理"""
        self._running = True
        logger.info("流式处理服务已启动")

        while self._running:
            try:
                event = await asyncio.wait_for(
                    self._event_queue.get(),
                    timeout=1.0,
                )
                # 处理事件（增量更新图谱）
                await self._process_event(event)
                self._event_queue.task_done()
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"流式处理错误: {e}")

    async def stop(self):
        """停止流式处理"""
        self._running = False
        await self._event_queue.join()
        logger.info("流式处理服务已停止")

    async def _process_event(self, event: Dict[str, Any]):
        """处理单个事件"""
        event_type = event.get("type")

        if event_type == "node_added":
            await self._handle_node_added(event)
        elif event_type == "node_updated":
            await self._handle_node_updated(event)
        elif event_type == "relation_added":
            await self._handle_relation_added(event)
        elif event_type == "relation_removed":
            await self._handle_relation_removed(event)
        else:
            logger.warning(f"未知事件类型: {event_type}")

    async def _handle_node_added(self, event: Dict[str, Any]):
        """处理节点添加事件"""
        data = event.get("data", {})
        symbol = event.get("symbol")

        if not self.neo4j or not self.neo4j.driver:
            return

        try:
            node_type = data.get("type", "EVENT")
            node_id = data.get("id")

            if node_id:
                query = """
                MERGE (n:%s {id: $id})
                SET n += $properties,
                    n.updated_at = datetime()
                """ % node_type

                self.neo4j.execute_write(query, parameters={
                    "id": node_id,
                    "properties": data,
                })

                logger.info(f"节点已添加: {node_type}:{node_id}")

        except Exception as e:
            logger.error(f"添加节点失败: {e}")

    async def _handle_node_updated(self, event: Dict[str, Any]):
        """处理节点更新事件"""
        data = event.get("data", {})
        symbol = event.get("symbol")

        if not self.neo4j or not self.neo4j.driver:
            return

        try:
            node_type = data.get("type", "STOCK")
            node_id = data.get("id") or symbol

            if node_id:
                query = """
                MATCH (n:%s {symbol: $id})
                SET n += $properties,
                    n.updated_at = datetime()
                """ % node_type

                self.neo4j.execute_write(query, parameters={
                    "id": node_id,
                    "properties": data,
                })

                logger.info(f"节点已更新: {node_type}:{node_id}")

        except Exception as e:
            logger.error(f"更新节点失败: {e}")

    async def _handle_relation_added(self, event: Dict[str, Any]):
        """处理关系添加事件"""
        data = event.get("data", {})

        if not self.neo4j or not self.neo4j.driver:
            return

        try:
            from_symbol = data.get("from_symbol")
            to_symbol = data.get("to_symbol")
            rel_type = data.get("rel_type", "RELATED_TO")

            if from_symbol and to_symbol:
                query = """
                MATCH (from:STOCK {symbol: $from_symbol})
                MATCH (to:STOCK {symbol: $to_symbol})
                MERGE (from)-[r:%s]->(to)
                SET r.created_at = datetime()
                """ % rel_type

                self.neo4j.execute_write(query, parameters={
                    "from_symbol": from_symbol,
                    "to_symbol": to_symbol,
                })

                logger.info(f"关系已添加: {from_symbol}-[{rel_type}]->{to_symbol}")

        except Exception as e:
            logger.error(f"添加关系失败: {e}")

    async def _handle_relation_removed(self, event: Dict[str, Any]):
        """处理关系删除事件"""
        data = event.get("data", {})

        if not self.neo4j or not self.neo4j.driver:
            return

        try:
            from_symbol = data.get("from_symbol")
            to_symbol = data.get("to_symbol")
            rel_type = data.get("rel_type", "RELATED_TO")

            if from_symbol and to_symbol:
                query = """
                MATCH (from:STOCK {symbol: $from_symbol})
                MATCH (to:STOCK {symbol: $to_symbol})
                MATCH (from)-[r:%s]->(to)
                DELETE r
                """ % rel_type

                self.neo4j.execute_write(query, parameters={
                    "from_symbol": from_symbol,
                    "to_symbol": to_symbol,
                })

                logger.info(f"关系已删除: {from_symbol}-[{rel_type}]->{to_symbol}")

        except Exception as e:
            logger.error(f"删除关系失败: {e}")


class BytewaxPipeline:
    """Bytewax 流式处理管道

    当 Bytewax 可用时使用其数据流 API，
    否则回退到基于 asyncio 的流式处理
    """

    def __init__(self, streaming_service: StreamingService):
        """
        初始化 Bytewax 管道

        Args:
            streaming_service: 流式处理服务
        """
        self.streaming_service = streaming_service
        self._bytewax_available = False

        try:
            from bytewax.dataflow import Dataflow
            self._bytewax_available = True
            logger.info("Bytewax 可用，将使用原生数据流处理")
        except ImportError:
            logger.warning("Bytewax 未安装，使用基于 asyncio 的流式处理")

    def build_pipeline(self):
        """构建处理管道"""
        if self._bytewax_available:
            self._build_bytewax_pipeline()
        else:
            self._build_async_pipeline()

    def _build_bytewax_pipeline(self):
        """构建 Bytewax 数据流管道"""
        from bytewax.dataflow import Dataflow
        from bytewax.inputs import PartitionedSource, StatefulSourcePartition
        from bytewax.outputs import DynamicSink, StatelessSinkPartition

        # 自定义 Bytewax 输入源
        class EventSource(PartitionedSource):
            def list_parts(self):
                return ["part-0"]

            def build_part(self, part):
                return EventPartition()

        class EventPartition(StatefulSourcePartition):
            def __init__(self):
                self.queue = asyncio.Queue()

            def next_batch(self, sched):
                # 从队列获取事件
                return []

            def snapshot_state(self):
                return None

        # 自定义 Bytewax 输出
        class EventSink(DynamicSink):
            def build(self, worker, step):
                return EventSinkPartition()

        class EventSinkPartition(StatelessSinkPartition):
            def write_batch(self, items):
                for item in items:
                    asyncio.create_task(
                        self._process_item(item)
                    )

            async def _process_item(self, item):
                event = StreamingEvent(
                    event_type=item.get("type", "unknown"),
                    data=item.get("data", {}),
                    symbol=item.get("symbol"),
                )
                await self.streaming_service.emit(event)

        # 构建数据流
        flow = Dataflow("kg_streaming")
        # 实际应用中会连接真实的数据源
        # flow.input("events", EventSource())
        # flow.output("neo4j", EventSink())

        logger.info("Bytewax 数据流管道已构建")

    def _build_async_pipeline(self):
        """构建基于 asyncio 的处理管道"""
        logger.info("Async 流式处理管道已就绪")

    async def run(self):
        """运行管道"""
        await self.streaming_service.start()


# 全局流式服务实例
_streaming_service: Optional[StreamingService] = None


def get_streaming_service(neo4j_connection=None) -> StreamingService:
    """获取流式处理服务实例"""
    global _streaming_service

    if _streaming_service is None:
        _streaming_service = StreamingService(neo4j_connection)

    return _streaming_service
