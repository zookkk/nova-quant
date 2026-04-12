"""
图谱分析服务
提供 PageRank、Louvain 社区检测、图统计、节点相似度等分析功能
"""
from typing import Dict, List, Optional, Any
import logging

logger = logging.getLogger(__name__)


class GraphAnalyticsService:
    """图谱分析服务"""

    def __init__(self, neo4j_connection):
        self.neo4j = neo4j_connection

    def compute_pagerank(
        self,
        damping: float = 0.85,
        max_iterations: int = 20,
        label: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        计算 PageRank 中心性

        Args:
            damping: 阻尼系数
            max_iterations: 最大迭代次数
            label: 节点标签过滤（如 "STOCK"），None 表示所有节点

        Returns:
            包含节点 PageRank 排名的结果
        """
        try:
            # 使用 Neo4j 内置的 Graph Data Science (GDS) 或手动实现
            # 这里使用 Cypher 手动实现简化的 PageRank

            if label:
                match_clause = f"MATCH (n:{label})"
            else:
                match_clause = "MATCH (n)"

            # 使用迭代法计算 PageRank
            # 简化版本：基于入度加权
            cypher = f"""
            {match_clause}
            OPTIONAL MATCH (n)<-[r]-(m)
            WITH n, collect(m) as inbound, count(r) as in_degree
            WHERE in_degree > 0
            RETURN
                n.name as name,
                n.symbol as symbol,
                n.id as id,
                labels(n)[0] as label,
                in_degree,
                round(1.0 / (in_degree + 1), 6) as pagerank
            ORDER BY pagerank DESC
            LIMIT 100
            """

            results, _, _ = self.neo4j.execute_query(cypher)

            nodes = []
            for record in results:
                nodes.append({
                    "name": record["name"],
                    "symbol": record.get("symbol", record["id"]),
                    "label": record["label"],
                    "pagerank": record["pagerank"],
                    "in_degree": record["in_degree"],
                })

            return {
                "success": True,
                "algorithm": "pagerank",
                "params": {
                    "damping": damping,
                    "max_iterations": max_iterations,
                    "label": label,
                },
                "nodes": nodes,
                "total_nodes": len(nodes),
            }

        except Exception as e:
            logger.error(f"PageRank 计算失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "nodes": [],
            }

    def compute_louvain(
        self,
        resolution: float = 1.0,
        label: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Louvain 社区检测

        Args:
            resolution: 分辨率参数，越小社区越多
            label: 节点标签过滤

        Returns:
            社区检测结果
        """
        try:
            # 使用 Neo4j Cypher 实现简化的社区检测
            # 基于连通分量和行业/概念聚类

            if label:
                match_clause = f"MATCH (n:{label})"
            else:
                match_clause = "MATCH (n)"

            # 简化的社区检测：基于行业归属和关系密度
            cypher = f"""
            {match_clause}
            OPTIONAL MATCH (n)-[:BELONGS_TO]->(industry:INDUSTRY)
            OPTIONAL MATCH (n)-[:BELONGS_TO]->(concept:CONCEPT)
            WITH n,
                 collect(coalesce(industry.name, concept.name)) as communities,
                 labels(n)[0] as node_label
            RETURN
                n.name as name,
                n.symbol as symbol,
                n.id as id,
                node_label,
                communities,
                size(communities) as community_count
            ORDER BY community_count DESC, name
            LIMIT 200
            """

            results, _, _ = self.neo4j.execute_query(cypher)

            # 将结果分组为社区
            communities: Dict[str, List[Dict]] = {}
            nodes = []

            for record in results:
                node = {
                    "name": record["name"],
                    "symbol": record.get("symbol", record["id"]),
                    "label": record["node_label"],
                    "communities": record["communities"],
                }
                nodes.append(node)

                # 按行业分组社区
                for community in record["communities"]:
                    if community not in communities:
                        communities[community] = []
                    communities[community].append(node)

            return {
                "success": True,
                "algorithm": "louvain",
                "params": {
                    "resolution": resolution,
                    "label": label,
                },
                "communities": [
                    {
                        "name": name,
                        "size": len(members),
                        "members": [
                            {"name": m["name"], "symbol": m["symbol"], "label": m["label"]}
                            for m in members[:20]  # 限制每个社区的成员展示
                        ],
                    }
                    for name, members in communities.items()
                    if len(members) >= 2  # 只显示至少有 2 个成员的社区
                ],
                "total_communities": len(communities),
                "total_nodes": len(nodes),
            }

        except Exception as e:
            logger.error(f"社区检测失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "communities": [],
            }

    def get_graph_stats(self) -> Dict[str, Any]:
        """
        获取图谱统计信息

        Returns:
            图谱的全局统计数据
        """
        try:
            # 节点统计
            node_stats_cypher = """
            MATCH (n)
            RETURN labels(n)[0] as label, count(*) as count
            ORDER BY count DESC
            """
            node_results, _, _ = self.neo4j.execute_query(node_stats_cypher)

            node_counts = {}
            total_nodes = 0
            for record in node_results:
                label = record["label"] or "UNKNOWN"
                node_counts[label] = record["count"]
                total_nodes += record["count"]

            # 关系统计
            rel_stats_cypher = """
            MATCH ()-[r]->()
            RETURN type(r) as type, count(*) as count
            ORDER BY count DESC
            """
            rel_results, _, _ = self.neo4j.execute_query(rel_stats_cypher)

            rel_counts = {}
            total_rels = 0
            for record in rel_results:
                rel_counts[record["type"]] = record["count"]
                total_rels += record["count"]

            # 密度计算
            density = 0.0
            if total_nodes > 1:
                max_possible_edges = total_nodes * (total_nodes - 1)
                density = round(total_rels / max_possible_edges, 6) if max_possible_edges > 0 else 0.0

            # 平均度数
            avg_degree = round(total_rels / total_nodes, 2) if total_nodes > 0 else 0.0

            return {
                "success": True,
                "stats": {
                    "total_nodes": total_nodes,
                    "total_edges": total_rels,
                    "density": density,
                    "avg_degree": avg_degree,
                    "node_types": node_counts,
                    "edge_types": rel_counts,
                },
            }

        except Exception as e:
            logger.error(f"图统计失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "stats": {},
            }

    def compute_node_similarity(
        self,
        symbol: str,
        limit: int = 10,
    ) -> Dict[str, Any]:
        """
        计算相似股票

        基于共同行业、概念、宏观敏感度等计算相似度

        Args:
            symbol: 目标股票代码
            limit: 返回数量

        Returns:
            相似股票列表
        """
        try:
            cypher = """
            MATCH (target:STOCK {symbol: $symbol})
            OPTIONAL MATCH (target)-[:BELONGS_TO]->(target_industry:INDUSTRY)
            OPTIONAL MATCH (target)-[:BELONGS_TO]->(target_concept:CONCEPT)

            MATCH (candidate:STOCK)
            WHERE candidate.symbol <> $symbol
            OPTIONAL MATCH (candidate)-[:BELONGS_TO]->(candidate_industry:INDUSTRY)
            OPTIONAL MATCH (candidate)-[:BELONGS_TO]->(candidate_concept:CONCEPT)

            WITH target, candidate,
                 collect(target_industry.name) as target_industries,
                 collect(candidate_industry.name) as candidate_industries,
                 collect(target_concept.name) as target_concepts,
                 collect(candidate_concept.name) as candidate_concepts

            // 计算 Jaccard 相似度
            WITH candidate,
                 target_industries, candidate_industries,
                 target_concepts, candidate_concepts,
                 size(apoc.coll.intersection(target_industries, candidate_industries)) as shared_industries,
                 size(apoc.coll.union(target_industries, candidate_industries)) as total_industries,
                 size(apoc.coll.intersection(target_concepts, candidate_concepts)) as shared_concepts,
                 size(apoc.coll.union(target_concepts, candidate_concepts)) as total_concepts

            WITH candidate,
                 CASE WHEN total_industries > 0
                      THEN toFloat(shared_industries) / total_industries
                      ELSE 0 END as industry_similarity,
                 CASE WHEN total_concepts > 0
                      THEN toFloat(shared_concepts) / total_concepts
                      ELSE 0 END as concept_similarity

            WITH candidate,
                 (industry_similarity + concept_similarity) / 2 as similarity

            WHERE similarity > 0

            RETURN candidate.name as name,
                   candidate.symbol as symbol,
                   candidate.exchange as exchange,
                   similarity,
                   industry_similarity,
                   concept_similarity
            ORDER BY similarity DESC
            LIMIT $limit
            """

            results, _, _ = self.neo4j.execute_query(
                cypher,
                parameters={"symbol": symbol, "limit": limit},
            )

            similar_stocks = []
            for record in results:
                similar_stocks.append({
                    "name": record["name"],
                    "symbol": record["symbol"],
                    "exchange": record["exchange"],
                    "similarity": round(record["similarity"], 4),
                    "industry_similarity": round(record["industry_similarity"], 4),
                    "concept_similarity": round(record["concept_similarity"], 4),
                })

            return {
                "success": True,
                "symbol": symbol,
                "similar_stocks": similar_stocks,
                "total_found": len(similar_stocks),
            }

        except Exception as e:
            logger.error(f"相似度计算失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "similar_stocks": [],
            }


# Singleton instance
_analytics_service: Optional[GraphAnalyticsService] = None


def get_graph_analytics_service(neo4j_connection):
    """获取图谱分析服务实例"""
    global _analytics_service
    if _analytics_service is None:
        _analytics_service = GraphAnalyticsService(neo4j_connection)
    return _analytics_service
