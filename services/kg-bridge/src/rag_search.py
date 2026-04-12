"""
Graph RAG 混合检索服务

结合语义检索（向量相似度）和图谱推理（Cypher 查询），
实现对自然语言查询的理解和回答。
"""
from typing import List, Dict, Any, Optional
import logging
import re

logger = logging.getLogger(__name__)


class GraphRAGSearch:
    """Graph RAG 混合检索"""

    # 查询意图分类
    INTENT_PATTERNS = {
        "industry_query": [
            r"(?:哪些|什么)\s*(?:股票|公司)\s*(?:属于|在)\s*([\u4e00-\u9fa5]+)\s*(?:行业|板块)",
            r"([\u4e00-\u9fa5]+)\s*(?:行业|板块)\s*(?:包含|有)\s*(?:哪些|什么)\s*(?:股票|公司)",
        ],
        "concept_query": [
            r"(?:哪些|什么)\s*(?:股票|公司)\s*(?:属于|在)\s*([\u4e00-\u9fa5]+)\s*(?:概念)",
            r"([\u4e00-\u9fa5]+)\s*(?:概念)\s*(?:包含|有)\s*(?:哪些|什么)\s*(?:股票|公司)",
        ],
        "event_query": [
            r"(?:最近|近期)\s*(?:有什么|有哪些)\s*(?:事件|新闻|公告)",
            r"(?:哪些|什么)\s*(?:股票)\s*(?:有利好|有利空|有事件)",
        ],
        "macro_query": [
            r"(?:LPR|CPI|PPI|M2|GDP|存款准备金率)\s*(?:下调|上涨|变化|影响)",
            r"(?:宏观|经济)\s*(?:数据|指标)",
        ],
        "stock_context_query": [
            r"([\u4e00-\u9fa5]+)\s*(?:股票|公司|股票代码\s*[:：]?\s*[\d]+\.?(?:SH|SZ)?)[\s\S]*$",
            r"(?:股票代码\s*[:：]?\s*[\d]+\.?(?:SH|SZ)?)",
        ],
    }

    def __init__(self, neo4j_connection, embedding_service=None):
        """
        初始化 Graph RAG 检索

        Args:
            neo4j_connection: Neo4j 连接实例
            embedding_service: 嵌入服务实例
        """
        self.neo4j = neo4j_connection
        self.embedding_service = embedding_service

    def search(
        self,
        query: str,
        symbol: Optional[str] = None,
        limit: int = 10,
    ) -> Dict[str, Any]:
        """
        执行混合检索

        Args:
            query: 自然语言查询
            symbol: 可选的股票代码（用于限定范围）
            limit: 返回结果数量

        Returns:
            检索结果
        """
        # 1. 意图识别
        intent = self._classify_intent(query)
        logger.info(f"查询意图: {intent}")

        # 2. 根据意图执行不同的检索策略
        if intent == "industry_query":
            results = self._search_by_industry(query, limit)
        elif intent == "concept_query":
            results = self._search_by_concept(query, limit)
        elif intent == "event_query":
            results = self._search_by_event(query, symbol, limit)
        elif intent == "macro_query":
            results = self._search_by_macro(query, limit)
        elif intent == "stock_context_query":
            results = self._search_stock_context(query, symbol, limit)
        else:
            results = self._search_semantic(query, symbol, limit)

        # 3. 语义相似度重排序（如果有嵌入服务）
        if self.embedding_service and results.get("results"):
            results = self._rerank_by_semantic(query, results["results"])

        return results

    def _classify_intent(self, query: str) -> str:
        """分类查询意图"""
        for intent, patterns in self.INTENT_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, query, re.IGNORECASE):
                    return intent
        return "general"

    def _search_by_industry(self, query: str, limit: int) -> Dict[str, Any]:
        """行业查询"""
        # 提取行业名称
        industry_match = re.search(r"([\u4e00-\u9fa5]+)\s*(?:行业|板块)", query)
        if not industry_match:
            return {"results": [], "intent": "industry_query"}

        industry_name = industry_match.group(1)

        cypher = """
        MATCH (s:STOCK)-[:BELONGS_TO]->(i:INDUSTRY {name: $industry})
        RETURN s.symbol as symbol, s.name as name, s.market_cap as market_cap
        ORDER BY s.market_cap DESC
        LIMIT $limit
        """
        results = self.neo4j.execute_query(cypher, parameters={
            "industry": industry_name,
            "limit": limit,
        })

        return {
            "results": [dict(r) for r in results],
            "intent": "industry_query",
            "industry": industry_name,
        }

    def _search_by_concept(self, query: str, limit: int) -> Dict[str, Any]:
        """概念查询"""
        concept_match = re.search(r"([\u4e00-\u9fa5]+)\s*(?:概念)", query)
        if not concept_match:
            return {"results": [], "intent": "concept_query"}

        concept_name = concept_match.group(1)

        cypher = """
        MATCH (s:STOCK)-[:BELONGS_TO]->(c:CONCEPT {name: $concept})
        RETURN s.symbol as symbol, s.name as name, s.market_cap as market_cap
        ORDER BY s.market_cap DESC
        LIMIT $limit
        """
        results = self.neo4j.execute_query(cypher, parameters={
            "concept": concept_name,
            "limit": limit,
        })

        return {
            "results": [dict(r) for r in results],
            "intent": "concept_query",
            "concept": concept_name,
        }

    def _search_by_event(self, query: str, symbol: Optional[str], limit: int) -> Dict[str, Any]:
        """事件查询"""
        # 判断是利好还是利空
        is_positive = "利好" in query or "上涨" in query or "增长" in query
        is_negative = "利空" in query or "下跌" in query or "下降" in query

        if symbol:
            cypher = """
            MATCH (s:STOCK {symbol: $symbol})-[:HAS_EVENT]->(e:EVENT)
            WHERE ($positive AND e.sentiment_score > 0.1) OR ($negative AND e.sentiment_score < -0.1) OR (NOT $positive AND NOT $negative)
            RETURN e.id as id, e.type as type, e.title as title,
                   e.publish_time as publish_time, e.sentiment_score as sentiment_score,
                   s.symbol as symbol, s.name as stock_name
            ORDER BY e.publish_time DESC
            LIMIT $limit
            """
        else:
            cypher = """
            MATCH (s:STOCK)-[:HAS_EVENT]->(e:EVENT)
            WHERE ($positive AND e.sentiment_score > 0.1) OR ($negative AND e.sentiment_score < -0.1) OR (NOT $positive AND NOT $negative)
            RETURN e.id as id, e.type as type, e.title as title,
                   e.publish_time as publish_time, e.sentiment_score as sentiment_score,
                   s.symbol as symbol, s.name as stock_name
            ORDER BY e.publish_time DESC
            LIMIT $limit
            """

        results = self.neo4j.execute_query(cypher, parameters={
            "symbol": symbol,
            "positive": is_positive,
            "negative": is_negative,
            "limit": limit,
        })

        return {
            "results": [dict(r) for r in results],
            "intent": "event_query",
        }

    def _search_by_macro(self, query: str, limit: int) -> Dict[str, Any]:
        """宏观指标查询"""
        cypher = """
        MATCH (m:MACRO)
        WHERE m.category IN ['CPI', 'PPI', 'M2', 'LPR', 'GDP']
        RETURN m.category as category, m.title as title, m.value as value,
               m.unit as unit, m.publish_time as publish_time
        ORDER BY m.publish_time DESC
        LIMIT $limit
        """
        results = self.neo4j.execute_query(cypher, parameters={"limit": limit})

        return {
            "results": [dict(r) for r in results],
            "intent": "macro_query",
        }

    def _search_stock_context(self, query: str, symbol: Optional[str], limit: int) -> Dict[str, Any]:
        """股票上下文查询"""
        # 尝试从查询中提取股票代码
        if not symbol:
            symbol_match = re.search(r'([\d]+\.?(?:SH|SZ)?)', query)
            if symbol_match:
                symbol = symbol_match.group(1)

        if not symbol:
            return {"results": [], "intent": "stock_context_query"}

        # 返回股票的完整上下文（通过 context_service 处理）
        return {
            "results": [{"symbol": symbol, "query_type": "stock_context"}],
            "intent": "stock_context_query",
            "symbol": symbol,
        }

    def _search_semantic(self, query: str, symbol: Optional[str], limit: int) -> Dict[str, Any]:
        """通用语义检索"""
        # 自由文本搜索，使用全文索引或关键词匹配
        keywords = self._extract_keywords(query)

        if not keywords:
            return {"results": [], "intent": "general"}

        # 在事件和股票中搜索关键词
        cypher = """
        MATCH (e:EVENT)
        WHERE any(keyword in $keywords WHERE e.title CONTAINS keyword OR e.content CONTAINS keyword)
        RETURN e.id as id, e.type as type, e.title as title,
               e.publish_time as publish_time, e.sentiment_score as sentiment_score
        ORDER BY e.publish_time DESC
        LIMIT $limit
        """
        results = self.neo4j.execute_query(cypher, parameters={
            "keywords": keywords,
            "limit": limit,
        })

        return {
            "results": [dict(r) for r in results],
            "intent": "general",
            "keywords": keywords,
        }

    def _extract_keywords(self, query: str) -> List[str]:
        """提取查询关键词"""
        # 简单的中文分词（按标点和空格分割）
        words = re.split(r'[\s,，。.!！?？;；、]+', query)
        # 过滤掉停用词和短词
        stopwords = {"的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一", "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有", "看", "好", "自己", "这"}
        keywords = [w for w in words if len(w) > 1 and w not in stopwords]
        return keywords[:10]

    def _rerank_by_semantic(self, query: str, results: List[Dict]) -> Dict[str, Any]:
        """基于语义相似度重排序"""
        if not self.embedding_service or not results:
            return {"results": results}

        try:
            query_embedding = self.embedding_service.embed_text(query)

            # 为每个结果计算语义相似度
            for result in results:
                text = result.get("title", "") or result.get("name", "") or ""
                if text:
                    result_embedding = self.embedding_service.embed_text(text)
                    result["semantic_score"] = self.embedding_service.compute_similarity(
                        query_embedding, result_embedding
                    )
                else:
                    result["semantic_score"] = 0.0

            # 按语义相似度排序
            results.sort(key=lambda x: x.get("semantic_score", 0), reverse=True)

        except Exception as e:
            logger.error(f"语义重排序失败: {e}")

        return {"results": results}


# 工厂函数
def get_graph_rag_search(neo4j_connection, embedding_service=None):
    """获取 Graph RAG 检索实例"""
    return GraphRAGSearch(neo4j_connection, embedding_service)
