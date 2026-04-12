"""
图谱上下文服务

为单只股票聚合完整的图谱上下文信息，包括：
- 所属行业/概念
- 关联事件
- 宏观影响因素
- 历史决策记录
- GNN 信号
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class StockContextService:
    """股票图谱上下文服务"""

    def __init__(self, neo4j_connection):
        """
        初始化服务

        Args:
            neo4j_connection: Neo4j 连接实例
        """
        self.neo4j = neo4j_connection

    def get_stock_context(
        self,
        symbol: str,
        hops: int = 2,
        include_events_days: int = 30,
    ) -> Dict[str, Any]:
        """
        获取股票完整图谱上下文

        Args:
            symbol: 股票代码
            hops: 遍历跳数
            include_events_days: 包含最近 N 天的事件

        Returns:
            股票图谱上下文
        """
        context = {
            "symbol": symbol,
            "basic_info": None,
            "industries": [],
            "concepts": [],
            "related_stocks": [],
            "events": [],
            "macro_factors": [],
            "decisions": [],
            "gnn_signals": [],
            "graph_summary": {},
        }

        # 1. 获取股票基本信息
        context["basic_info"] = self._get_stock_basic_info(symbol)

        # 2. 获取行业和概念
        context["industries"] = self._get_stock_industries(symbol)
        context["concepts"] = self._get_stock_concepts(symbol)

        # 3. 获取关联股票
        context["related_stocks"] = self._get_related_stocks(symbol, hops)

        # 4. 获取相关事件
        cutoff_date = (datetime.now() - timedelta(days=include_events_days)).isoformat()
        context["events"] = self._get_stock_events(symbol, cutoff_date)

        # 5. 获取宏观影响因素
        context["macro_factors"] = self._get_macro_factors(symbol)

        # 6. 获取历史决策记录
        context["decisions"] = self._get_stock_decisions(symbol)

        # 7. 获取 GNN 信号
        context["gnn_signals"] = self._get_gnn_signals(symbol)

        # 8. 图谱摘要
        context["graph_summary"] = self._generate_graph_summary(context)

        return context

    def _get_stock_basic_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """获取股票基本信息"""
        query = """
        MATCH (s:STOCK {symbol: $symbol})
        RETURN s.symbol as symbol, s.name as name, s.exchange as exchange,
               s.market_cap as market_cap, s.listing_date as listing_date
        """
        results = self.neo4j.execute_query(query, parameters={"symbol": symbol})
        if results:
            return dict(results[0])
        return None

    def _get_stock_industries(self, symbol: str) -> List[Dict[str, Any]]:
        """获取所属行业"""
        query = """
        MATCH (s:STOCK {symbol: $symbol})-[:BELONGS_TO]->(i:INDUSTRY)
        RETURN i.code as code, i.name as name, i.level as level
        ORDER BY i.level
        """
        results = self.neo4j.execute_query(query, parameters={"symbol": symbol})
        return [dict(r) for r in results]

    def _get_stock_concepts(self, symbol: str) -> List[Dict[str, Any]]:
        """获取所属概念"""
        query = """
        MATCH (s:STOCK {symbol: $symbol})-[:BELONGS_TO]->(c:CONCEPT)
        RETURN c.code as code, c.name as name, c.source as source
        """
        results = self.neo4j.execute_query(query, parameters={"symbol": symbol})
        return [dict(r) for r in results]

    def _get_related_stocks(self, symbol: str, hops: int) -> List[Dict[str, Any]]:
        """获取关联股票（通过共同行业/概念）"""
        query = """
        MATCH (s1:STOCK {symbol: $symbol})-[:BELONGS_TO]->(shared)-[:BELONGS_TO]-(s2:STOCK)
        WHERE s1.symbol <> s2.symbol
        WITH s2, count(DISTINCT shared) as shared_count
        RETURN s2.symbol as symbol, s2.name as name, shared_count
        ORDER BY shared_count DESC
        LIMIT 20
        """
        results = self.neo4j.execute_query(query, parameters={"symbol": symbol})
        return [dict(r) for r in results]

    def _get_stock_events(self, symbol: str, cutoff_date: str) -> List[Dict[str, Any]]:
        """获取相关事件"""
        query = """
        MATCH (s:STOCK {symbol: $symbol})-[:HAS_EVENT]->(e:EVENT)
        WHERE e.publish_time >= $cutoff_date
        RETURN e.id as id, e.type as type, e.title as title,
               e.content as content, e.publish_time as publish_time,
               e.sentiment_score as sentiment_score, e.source as source
        ORDER BY e.publish_time DESC
        LIMIT 50
        """
        results = self.neo4j.execute_query(query, parameters={
            "symbol": symbol,
            "cutoff_date": cutoff_date,
        })
        return [dict(r) for r in results]

    def _get_macro_factors(self, symbol: str) -> List[Dict[str, Any]]:
        """获取宏观影响因素"""
        query = """
        MATCH (s:STOCK {symbol: $symbol})-[:BELONGS_TO]->(i:INDUSTRY)-[:AFFECTED_BY]->(m:MACRO)
        RETURN DISTINCT m.category as category, m.title as title,
               m.value as value, m.unit as unit, m.publish_time as publish_time
        ORDER BY m.publish_time DESC
        LIMIT 20
        """
        results = self.neo4j.execute_query(query, parameters={"symbol": symbol})
        return [dict(r) for r in results]

    def _get_stock_decisions(self, symbol: str) -> List[Dict[str, Any]]:
        """获取历史决策记录（从 decision-logger 服务查询，这里返回空列表作为占位）"""
        # 实际实现中会通过 API 调用 decision-logger 服务
        return []

    def _get_gnn_signals(self, symbol: str) -> Optional[Dict[str, Any]]:
        """获取 GNN 信号"""
        query = """
        MATCH (s:STOCK {symbol: $symbol})
        RETURN s.gnn_signal as signal, s.gnn_score as score,
               s.gnn_embedding as embedding, s.gnn_updated_at as updated_at
        """
        results = self.neo4j.execute_query(query, parameters={"symbol": symbol})
        if results:
            return dict(results[0])
        return None

    def _generate_graph_summary(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """生成图谱摘要"""
        return {
            "num_industries": len(context["industries"]),
            "num_concepts": len(context["concepts"]),
            "num_related_stocks": len(context["related_stocks"]),
            "num_events": len(context["events"]),
            "num_macro_factors": len(context["macro_factors"]),
            "has_gnn_signals": context["gnn_signals"] is not None,
            "avg_event_sentiment": (
                sum(e.get("sentiment_score", 0) for e in context["events"]) /
                len(context["events"]) if context["events"] else 0
            ),
        }

    def get_context_for_rag(self, symbol: str) -> str:
        """
        将图谱上下文转换为 RAG 可用的文本格式

        Args:
            symbol: 股票代码

        Returns:
            格式化的上下文书
        """
        context = self.get_stock_context(symbol)

        parts = []

        # 基本信息
        if context["basic_info"]:
            info = context["basic_info"]
            parts.append(f"股票名称: {info.get('name', symbol)}")
            parts.append(f"股票代码: {symbol}")
            parts.append(f"交易所: {info.get('exchange', 'N/A')}")
            if info.get("market_cap"):
                parts.append(f"市值: {info['market_cap']}亿元")

        # 行业
        if context["industries"]:
            industry_names = [i["name"] for i in context["industries"]]
            parts.append(f"所属行业: {', '.join(industry_names)}")

        # 概念
        if context["concepts"]:
            concept_names = [c["name"] for c in context["concepts"]]
            parts.append(f"所属概念: {', '.join(concept_names)}")

        # 关联股票
        if context["related_stocks"]:
            related = [f"{s['name']}({s['symbol']})" for s in context["related_stocks"][:5]]
            parts.append(f"关联股票: {', '.join(related)}")

        # 近期事件
        if context["events"]:
            parts.append("近期事件:")
            for event in context["events"][:10]:
                sentiment = event.get("sentiment_score", 0)
                sentiment_label = "利好" if sentiment > 0.1 else "利空" if sentiment < -0.1 else "中性"
                parts.append(f"  - [{sentiment_label}] {event['title']} ({event['publish_time'][:10]})")

        # 宏观因素
        if context["macro_factors"]:
            parts.append("相关宏观因素:")
            for m in context["macro_factors"][:5]:
                parts.append(f"  - {m['category']}: {m['title']} ({m['value']}{m['unit']})")

        # GNN 信号
        if context["gnn_signals"]:
            signal = context["gnn_signals"]
            if signal.get("signal"):
                parts.append(f"GNN 信号: {signal['signal']} (置信度: {signal.get('score', 0):.2f})")

        return "\n".join(parts)


# 工厂函数
def get_stock_context_service(neo4j_connection):
    """获取股票上下文服务实例"""
    return StockContextService(neo4j_connection)
