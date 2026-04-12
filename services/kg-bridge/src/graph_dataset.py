"""
图数据加载器

从 Neo4j 加载图数据并转换为 PyTorch Geometric 格式
"""
import logging
from typing import Dict, List, Any, Optional, Tuple
import numpy as np

logger = logging.getLogger(__name__)


class GraphDataset:
    """图数据集"""

    def __init__(self, neo4j_connection):
        """
        初始化图数据集

        Args:
            neo4j_connection: Neo4j 连接实例
        """
        self.neo4j = neo4j_connection

    def load_stock_graph(
        self,
        include_industries: bool = True,
        include_concepts: bool = True,
        min_market_cap: float = 0,
    ) -> Dict[str, Any]:
        """
        加载股票图数据

        Args:
            include_industries: 是否包含行业节点
            include_concepts: 是否包含概念节点
            min_market_cap: 最小市值过滤

        Returns:
            图数据字典
        """
        # 1. 加载股票节点特征
        stock_data = self._load_stock_nodes(min_market_cap)

        # 2. 加载边关系
        edge_data = self._load_edges(
            include_industries=include_industries,
            include_concepts=include_concepts,
        )

        # 3. 构建特征矩阵和标签
        node_features, node_labels = self._build_features_and_labels(stock_data)

        return {
            "node_features": node_features,
            "node_labels": node_labels,
            "edge_index": edge_data["edge_index"],
            "edge_types": edge_data["edge_types"],
            "symbol_to_idx": stock_data["symbol_to_idx"],
            "idx_to_symbol": {v: k for k, v in stock_data["symbol_to_idx"].items()},
            "num_nodes": len(stock_data["symbols"]),
            "num_edges": edge_data["edge_index"].shape[1],
        }

    def _load_stock_nodes(self, min_market_cap: float) -> Dict[str, Any]:
        """加载股票节点"""
        query = """
        MATCH (s:STOCK)
        WHERE s.market_cap IS NULL OR s.market_cap >= $min_market_cap
        OPTIONAL MATCH (s)-[:BELONGS_TO]->(i:INDUSTRY)
        OPTIONAL MATCH (s)-[:BELONGS_TO]->(c:CONCEPT)
        RETURN
            s.symbol as symbol,
            s.name as name,
            s.market_cap as market_cap,
            s.pe_ratio as pe_ratio,
            s.pb_ratio as pb_ratio,
            s.ps_ratio as ps_ratio,
            s.dividend_yield as dividend_yield,
            s.retention_rate_5d as retention_5d,
            s.retention_rate_20d as retention_20d,
            s.volatility_20d as volatility,
            s.beta as beta,
            collect(DISTINCT i.name) as industries,
            collect(DISTINCT c.name) as concepts
        """
        results = self.neo4j.execute_query(query, parameters={"min_market_cap": min_market_cap})

        symbols = []
        symbol_to_idx = {}
        features = []

        for i, row in enumerate(results):
            symbol = row.get("symbol")
            if not symbol:
                continue

            symbols.append(symbol)
            symbol_to_idx[symbol] = i

            # 构建特征向量
            feature = self._extract_stock_features(row)
            features.append(feature)

        return {
            "symbols": symbols,
            "symbol_to_idx": symbol_to_idx,
            "features": np.array(features, dtype=np.float32),
        }

    def _extract_stock_features(self, row: Dict[str, Any]) -> List[float]:
        """提取股票特征"""
        features = []

        # 市值（对数）
        market_cap = row.get("market_cap") or 0
        features.append(np.log1p(market_cap))

        # 估值指标
        features.append(row.get("pe_ratio") or 0)
        features.append(row.get("pb_ratio") or 0)
        features.append(row.get("ps_ratio") or 0)

        # 股息率
        features.append(row.get("dividend_yield") or 0)

        # 动量指标
        features.append(row.get("retention_5d") or 0)
        features.append(row.get("retention_20d") or 0)

        # 风险指标
        features.append(row.get("volatility") or 0)
        features.append(row.get("beta") or 0)

        # 行业 one-hot（简化：行业数量）
        industries = row.get("industries") or []
        features.append(len(industries))

        # 概念 one-hot（简化：概念数量）
        concepts = row.get("concepts") or []
        features.append(len(concepts))

        return features

    def _load_edges(
        self,
        include_industries: bool = True,
        include_concepts: bool = True,
    ) -> Dict[str, Any]:
        """加载边关系"""
        edge_parts = []

        # STOCK -> STOCK 关系（通过共同行业/概念）
        stock_edge_query = """
        MATCH (s1:STOCK)-[:BELONGS_TO]->(shared)-[:BELONGS_TO]-(s2:STOCK)
        WHERE s1.symbol < s2.symbol
        RETURN s1.symbol as src, s2.symbol as dst, type(shared) as rel_type
        """
        results = self.neo4j.execute_query(stock_edge_query)
        edge_parts.append(results)

        edge_index_list = []
        edge_types = []

        return {
            "edge_index": None,  # 需要在知道 symbol_to_idx 后构建
            "edge_types": edge_types,
        }

    def _build_features_and_labels(
        self,
        stock_data: Dict[str, Any],
    ) -> Tuple[np.ndarray, np.ndarray]:
        """构建特征矩阵和标签"""
        features = stock_data["features"]

        # 归一化特征
        features = self._normalize_features(features)

        # 生成伪标签（实际应用中从历史数据计算）
        labels = self._generate_pseudo_labels(stock_data)

        return features, labels

    def _normalize_features(self, features: np.ndarray) -> np.ndarray:
        """归一化特征"""
        # Z-score 归一化
        mean = np.mean(features, axis=0)
        std = np.std(features, axis=0)
        std[std == 0] = 1  # 避免除零
        return (features - mean) / std

    def _generate_pseudo_labels(self, stock_data: Dict[str, Any]) -> np.ndarray:
        """生成伪标签（用于训练）

        基于历史收益率生成 BUY/HOLD/SELL 标签：
        - 0: SELL (收益率 < -5%)
        - 1: HOLD (-5% <= 收益率 <= 5%)
        - 2: BUY (收益率 > 5%)
        """
        # 模拟标签（实际应用中从历史数据计算）
        import random
        labels = []
        for _ in stock_data["symbols"]:
            r = random.gauss(0, 0.1)
            if r > 0.05:
                labels.append(2)  # BUY
            elif r < -0.05:
                labels.append(0)  # SELL
            else:
                labels.append(1)  # HOLD

        return np.array(labels, dtype=np.int64)


# 工厂函数
def get_graph_dataset(neo4j_connection):
    """获取图数据集实例"""
    return GraphDataset(neo4j_connection)
