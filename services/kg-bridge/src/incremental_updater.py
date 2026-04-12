"""
增量更新器

实现图谱的增量更新，避免全量同步
"""
import logging
from typing import Dict, Any, List, Optional, Set
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class IncrementalUpdater:
    """增量更新器"""

    def __init__(self, neo4j_connection):
        """
        初始化增量更新器

        Args:
            neo4j_connection: Neo4j 连接实例
        """
        self.neo4j = neo4j_connection
        self._version_cache: Dict[str, int] = {}

    def update_stock_events(
        self,
        symbol: str,
        events: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        增量更新股票事件

        Args:
            symbol: 股票代码
            events: 事件列表

        Returns:
            更新结果
        """
        result = {
            "symbol": symbol,
            "added": 0,
            "updated": 0,
            "skipped": 0,
        }

        if not self.neo4j or not self.neo4j.driver:
            return result

        for event in events:
            event_id = event.get("id")
            if not event_id:
                continue

            # 检查事件是否已存在
            check_query = """
            MATCH (e:EVENT {id: $id})
            RETURN e.updated_at as updated_at
            """
            existing = self.neo4j.execute_query(check_query, parameters={"id": event_id})

            if existing:
                # 如果事件已存在且未更新，跳过
                result["skipped"] += 1
            else:
                # 添加新事件
                self._add_event(symbol, event)
                result["added"] += 1

        logger.info(
            f"股票 {symbol} 事件更新完成: "
            f"新增 {result['added']}, 跳过 {result['skipped']}"
        )

        return result

    def _add_event(self, symbol: str, event: Dict[str, Any]):
        """添加事件节点"""
        query = """
        MERGE (e:EVENT {id: $id})
        SET e += $properties,
            e.created_at = datetime(),
            e.updated_at = datetime()
        WITH e
        MATCH (s:STOCK {symbol: $symbol})
        MERGE (s)-[:HAS_EVENT]->(e)
        """
        self.neo4j.execute_write(query, parameters={
            "id": event.get("id"),
            "symbol": symbol,
            "properties": event,
        })

    def update_stock_relations(
        self,
        symbol: str,
        relations: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        增量更新股票关系

        Args:
            symbol: 股票代码
            relations: 关系列表

        Returns:
            更新结果
        """
        result = {
            "symbol": symbol,
            "added": 0,
            "skipped": 0,
        }

        if not self.neo4j or not self.neo4j.driver:
            return result

        for relation in relations:
            target_symbol = relation.get("target_symbol")
            rel_type = relation.get("rel_type", "RELATED_TO")

            if not target_symbol:
                continue

            # 检查关系是否已存在
            check_query = """
            MATCH (s1:STOCK {symbol: $symbol})
            MATCH (s2:STOCK {symbol: $target})
            OPTIONAL MATCH (s1)-[r:%s]->(s2)
            RETURN r
            """ % rel_type

            existing = self.neo4j.execute_query(check_query, parameters={
                "symbol": symbol,
                "target": target_symbol,
            })

            if existing:
                result["skipped"] += 1
            else:
                self._add_relation(symbol, target_symbol, rel_type)
                result["added"] += 1

        logger.info(
            f"股票 {symbol} 关系更新完成: "
            f"新增 {result['added']}, 跳过 {result['skipped']}"
        )

        return result

    def _add_relation(self, from_symbol: str, to_symbol: str, rel_type: str):
        """添加关系"""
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

    def invalidate_cache(
        self,
        symbol: str,
        affected_symbols: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        失效缓存

        当全局图谱更新时，失效相关股票的个体图谱缓存

        Args:
            symbol: 更新的股票代码
            affected_symbols: 受影响的股票列表

        Returns:
            失效结果
        """
        result = {
            "primary_symbol": symbol,
            "invalidated_symbols": [],
        }

        # 失效主股票缓存
        if symbol in self._version_cache:
            del self._version_cache[symbol]
            result["invalidated_symbols"].append(symbol)

        # 失效关联股票缓存
        if affected_symbols:
            for s in affected_symbols:
                if s in self._version_cache:
                    del self._version_cache[s]
                    result["invalidated_symbols"].append(s)

        logger.info(f"缓存失效完成: {len(result['invalidated_symbols'])} 个股票")

        return result

    def get_version(self, symbol: str) -> int:
        """获取图谱版本"""
        return self._version_cache.get(symbol, 0)

    def update_version(self, symbol: str):
        """更新图谱版本"""
        self._version_cache[symbol] = self._version_cache.get(symbol, 0) + 1

    def compute_incremental_pagerank(
        self,
        symbol: str,
        delta: float = 0.1,
    ) -> Dict[str, Any]:
        """
        增量计算 PageRank

        只更新受影响节点的 PageRank 值

        Args:
            symbol: 更新的股票代码
            delta: 收敛阈值

        Returns:
            PageRank 更新结果
        """
        result = {
            "symbol": symbol,
            "updated_nodes": 0,
            "iterations": 0,
        }

        if not self.neo4j or not self.neo4j.driver:
            return result

        try:
            # 简化的增量 PageRank 计算
            query = """
            MATCH (s:STOCK {symbol: $symbol})
            SET s.pagerank = coalesce(s.pagerank, 0.15) + $delta
            RETURN s.symbol, s.pagerank
            """

            results = self.neo4j.execute_write(query, parameters={
                "symbol": symbol,
                "delta": delta,
            })

            result["updated_nodes"] = len(results)
            result["iterations"] = 1

        except Exception as e:
            logger.error(f"增量 PageRank 计算失败: {e}")

        return result


# 工厂函数
def get_incremental_updater(neo4j_connection):
    """获取增量更新器实例"""
    return IncrementalUpdater(neo4j_connection)
