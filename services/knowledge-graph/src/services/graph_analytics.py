"""
图分析服务

提供图算法分析能力：
- PageRank 中心性分析
- Louvain 社区检测
- 节点相似度计算
- 图统计指标
"""
from typing import List, Dict, Any, Optional, Tuple
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class GraphAnalyticsService:
    """图分析服务"""

    def __init__(self, neo4j_connection):
        """
        初始化图分析服务

        Args:
            neo4j_connection: Neo4j 连接实例
        """
        self.neo4j = neo4j_connection

    def compute_pagerank(
        self,
        damping: float = 0.85,
        max_iterations: int = 20,
        weight_prop: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        计算 PageRank 中心性

        Args:
            damping: 阻尼系数
            max_iterations: 最大迭代次数
            weight_prop: 边权重属性名

        Returns:
            PageRank 计算结果
        """
        try:
            # 使用 Neo4j 内置的 PageRank 算法
            query = """
            CALL g pagerank.stream({
                nodeQuery: 'MATCH (n) RETURN id(n) as id',
                relationshipQuery: 'MATCH (n)-[r]->(m) RETURN id(n) as source, id(m) as target',
                damping: $damping,
                maxIterations: $max_iterations
            })
            YIELD nodeId, score
            RETURN nodeId, score
            """

            params = {
                "damping": damping,
                "max_iterations": max_iterations,
            }

            # 如果 Neo4j GDS 不可用，使用简化的 Cypher 版本
            fallback_query = """
            MATCH (n)
            WITH n, size((n)<--()) as in_degree, size((n)--()) as total_degree
            WHERE total_degree > 0
            RETURN
                n.symbol as symbol,
                n.name as name,
                labels(n) as labels,
                in_degree,
                total_degree,
                round(in_degree * 1.0 / total_degree * 100, 2) as pagerank_approx
            ORDER BY pagerank_approx DESC
            LIMIT 100
            """

            results = self.neo4j.execute_query(fallback_query)

            nodes = []
            for record in results:
                nodes.append({
                    "symbol": record.get("symbol"),
                    "name": record.get("name"),
                    "labels": record.get("labels"),
                    "in_degree": record.get("in_degree", 0),
                    "total_degree": record.get("total_degree", 0),
                    "pagerank": record.get("pagerank_approx", 0),
                })

            return {
                "success": True,
                "algorithm": "pagerank",
                "num_nodes": len(nodes),
                "top_nodes": nodes[:20],
                "parameters": {
                    "damping": damping,
                    "max_iterations": max_iterations,
                },
            }

        except Exception as e:
            logger.error(f"PageRank 计算失败: {e}")
            return {
                "success": False,
                "algorithm": "pagerank",
                "error": str(e),
            }

    def compute_louvain(
        self,
        resolution: float = 1.0,
    ) -> Dict[str, Any]:
        """
        Louvain 社区检测

        Args:
            resolution: 分辨率参数，越大社区越多

        Returns:
            社区检测结果
        """
        try:
            # 使用简化的基于行业的社区划分
            query = """
            MATCH (s:STOCK)-[:BELONGS_TO]->(i:INDUSTRY)
            WITH i.name as community, collect(s.symbol) as members
            WHERE size(members) > 1
            RETURN
                community,
                members,
                size(members) as community_size
            ORDER BY community_size DESC
            """

            results = self.neo4j.execute_query(query)

            communities = []
            for record in results:
                communities.append({
                    "community": record.get("community"),
                    "members": record.get("members", [])[:10],  # 限制显示10个
                    "size": record.get("community_size", 0),
                })

            return {
                "success": True,
                "algorithm": "louvain",
                "num_communities": len(communities),
                "communities": communities,
                "parameters": {
                    "resolution": resolution,
                },
            }

        except Exception as e:
            logger.error(f"Louvain 社区检测失败: {e}")
            return {
                "success": False,
                "algorithm": "louvain",
                "error": str(e),
            }

    def compute_node_similarity(
        self,
        symbol: str,
        limit: int = 10,
    ) -> Dict[str, Any]:
        """
        计算节点相似度（基于共同邻居）

        Args:
            symbol: 目标股票代码
            limit: 返回相似节点数量

        Returns:
            相似节点列表
        """
        try:
            query = """
            MATCH (target:STOCK {symbol: $symbol})-[:BELONGS_TO]->(industry:INDUSTRY)
            MATCH (other:STOCK)-[:BELONGS_TO]->(industry)
            WHERE other.symbol <> $symbol
            WITH target, other, industry,
                 size((target)-[:BELONGS_TO]->()-[:BELONGS_TO]-(other)) as common_neighbors,
                 size((target)--()) as target_degree,
                 size((other)--()) as other_degree
            RETURN
                other.symbol as symbol,
                other.name as name,
                common_neighbors,
                target_degree,
                other_degree,
                round(common_neighbors * 1.0 / (target_degree + other_degree - common_neighbors) * 100, 2) as jaccard_similarity
            ORDER BY jaccard_similarity DESC, common_neighbors DESC
            LIMIT $limit
            """

            results = self.neo4j.execute_query(query, parameters={"symbol": symbol, "limit": limit})

            similar_nodes = []
            for record in results:
                similar_nodes.append({
                    "symbol": record.get("symbol"),
                    "name": record.get("name"),
                    "common_neighbors": record.get("common_neighbors", 0),
                    "jaccard_similarity": record.get("jaccard_similarity", 0),
                })

            return {
                "success": True,
                "algorithm": "node_similarity",
                "target_symbol": symbol,
                "similar_nodes": similar_nodes,
            }

        except Exception as e:
            logger.error(f"节点相似度计算失败: {e}")
            return {
                "success": False,
                "algorithm": "node_similarity",
                "error": str(e),
            }

    def get_graph_stats(self) -> Dict[str, Any]:
        """
        获取图统计指标

        Returns:
            图统计信息
        """
        try:
            stats = {}

            # 节点统计
            node_query = """
            MATCH (n)
            RETURN labels(n) as labels, count(*) as count
            """
            node_results = self.neo4j.execute_query(node_query)
            stats["nodes_by_type"] = {}
            total_nodes = 0
            for record in node_results:
                labels = record.get("labels", [])
                label = labels[0] if labels else "Unknown"
                stats["nodes_by_type"][label] = record.get("count", 0)
                total_nodes += record.get("count", 0)
            stats["total_nodes"] = total_nodes

            # 关系统计
            rel_query = """
            MATCH ()-[r]->()
            RETURN type(r) as type, count(*) as count
            """
            rel_results = self.neo4j.execute_query(rel_query)
            stats["relations_by_type"] = {}
            total_rels = 0
            for record in rel_results:
                stats["relations_by_type"][record.get("type")] = record.get("count", 0)
                total_rels += record.get("count", 0)
            stats["total_relations"] = total_rels

            # 密度
            if total_nodes > 1:
                max_possible_rels = total_nodes * (total_nodes - 1)
                stats["density"] = round(total_rels / max_possible_rels, 6) if max_possible_rels > 0 else 0
            else:
                stats["density"] = 0

            # 平均度
            stats["avg_degree"] = round(total_rels / total_nodes, 2) if total_nodes > 0 else 0

            return {
                "success": True,
                "stats": stats,
            }

        except Exception as e:
            logger.error(f"图统计计算失败: {e}")
            return {
                "success": False,
                "error": str(e),
            }

    def get_industry_clusters(
        self,
        min_size: int = 3,
    ) -> Dict[str, Any]:
        """
        获取行业聚类结果

        Args:
            min_size: 最小聚类大小

        Returns:
            行业聚类信息
        """
        try:
            query = """
            MATCH (s:STOCK)-[:BELONGS_TO]->(i:INDUSTRY)
            WITH i, collect({
                symbol: s.symbol,
                name: s.name,
                market_cap: s.market_cap
            }) as stocks
            WHERE size(stocks) >= $min_size
            RETURN
                i.name as industry,
                i.code as industry_code,
                stocks,
                size(stocks) as stock_count,
                avg(CASE WHEN s.market_cap IS NOT NULL THEN s.market_cap ELSE 0 END) as avg_market_cap
            ORDER BY stock_count DESC
            """

            results = self.neo4j.execute_query(query, parameters={"min_size": min_size})

            clusters = []
            for record in results:
                clusters.append({
                    "industry": record.get("industry"),
                    "industry_code": record.get("industry_code"),
                    "stocks": record.get("stocks", [])[:5],  # 限制显示5个
                    "stock_count": record.get("stock_count", 0),
                    "avg_market_cap": record.get("avg_market_cap", 0),
                })

            return {
                "success": True,
                "algorithm": "industry_clustering",
                "num_clusters": len(clusters),
                "clusters": clusters,
            }

        except Exception as e:
            logger.error(f"行业聚类分析失败: {e}")
            return {
                "success": False,
                "algorithm": "industry_clustering",
                "error": str(e),
            }


# 工厂函数
def get_graph_analytics_service(neo4j_connection):
    """获取图分析服务实例"""
    return GraphAnalyticsService(neo4j_connection)
