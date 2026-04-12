"""
图查询服务
提供节点查询、关系查询、路径分析等功能
"""
from typing import Optional, List, Dict, Any
import logging
import re

from src.repositories.neo4j_repository import get_neo4j_connection

logger = logging.getLogger(__name__)

# 允许的节点标签白名单（防止 Cypher 注入）
ALLOWED_LABELS = frozenset({
    "STOCK", "INDUSTRY", "CONCEPT", "INDEX",
    "EVENT", "MACRO"
})

# 允许的关系类型白名单
ALLOWED_REL_TYPES = frozenset({
    "BELONGS_TO", "RELATED_TO", "AFFECTED_BY", "HAS_EVENT"
})


def _validate_label(label: str) -> str:
    """验证节点标签是否合法（防止 Cypher 注入）"""
    if not label or not isinstance(label, str):
        raise ValueError(f"无效的节点标签: {label}")
    # 只允许字母、数字、下划线
    if not re.match(r'^[A-Z_][A-Z0-9_]*$', label.upper()):
        raise ValueError(f"节点标签格式不合法: {label}")
    if label.upper() not in ALLOWED_LABELS:
        raise ValueError(f"不支持的节点标签: {label}，允许的标签: {sorted(ALLOWED_LABELS)}")
    return label.upper()


def _validate_rel_type(rel_type: str) -> str:
    """验证关系类型是否合法"""
    if not rel_type or not isinstance(rel_type, str):
        raise ValueError(f"无效的关系类型: {rel_type}")
    if not re.match(r'^[A-Z_][A-Z0-9_]*$', rel_type.upper()):
        raise ValueError(f"关系类型格式不合法: {rel_type}")
    if rel_type.upper() not in ALLOWED_REL_TYPES:
        raise ValueError(f"不支持的关系类型: {rel_type}，允许的类型: {sorted(ALLOWED_REL_TYPES)}")
    return rel_type.upper()


class GraphQueryService:
    """图查询服务"""

    def __init__(self):
        self.conn = get_neo4j_connection()

    # ============== 节点查询 ==============

    def get_node_by_id(self, label: str, id_value: str) -> Optional[Dict[str, Any]]:
        """根据标签和ID获取节点"""
        label = _validate_label(label)
        id_prop = self._get_id_property(label)
        query = f"""
        MATCH (n:{label} {{{id_prop}: $id_value}})
        RETURN n
        """
        results = self.conn.execute_query(query, {"id_value": id_value})
        if results:
            return results[0].get("n")
        return None

    def search_nodes(
        self,
        query_text: str,
        labels: Optional[List[str]] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """全文搜索节点"""
        validated_labels = None
        if labels:
            validated_labels = [_validate_label(l) for l in labels]

        label_filter = ""
        if validated_labels:
            label_filter = f"WHERE ANY(l IN labels(n) WHERE l IN $labels)"

        cypher = f"""
        CALL db.index.fulltext.queryNodes("node_fulltext", $query) YIELD node AS n, score
        {label_filter}
        RETURN n, score
        ORDER BY score DESC
        LIMIT $limit
        """
        params = {"query": query_text, "limit": limit}
        if validated_labels:
            params["labels"] = validated_labels

        results = self.conn.execute_query(cypher, params)
        return [{"node": r["n"], "score": r["score"]} for r in results]

    def list_nodes(
        self,
        label: str,
        skip: int = 0,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """列出指定类型的节点"""
        label = _validate_label(label)
        query = f"""
        MATCH (n:{label})
        RETURN n
        SKIP $skip
        LIMIT $limit
        """
        results = self.conn.execute_query(query, {"skip": skip, "limit": limit})
        return [r["n"] for r in results]

    # ============== 关系查询 ==============

    def get_neighbors(
        self,
        label: str,
        id_value: str,
        hops: int = 1,
        rel_types: Optional[List[str]] = None,
        node_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """获取节点的邻居（多跳查询）"""
        label = _validate_label(label)
        id_prop = self._get_id_property(label)

        rel_filter = ""
        if rel_types:
            validated_rel_types = [_validate_rel_type(t) for t in rel_types]
            rel_types_str = "|".join(validated_rel_types)
            rel_filter = f":{rel_types_str}"

        cypher = f"""
        MATCH (start:{label} {{{id_prop}: $id_value}})
        MATCH path = (start)-[r{rel_filter}*1..{hops}]-(neighbor)
        WHERE coalesce(neighbor.{id_prop}, '') <> $id_value
        """

        if node_types:
            validated_node_types = [_validate_label(l) for l in node_types]
            cypher += f" AND ANY(l IN labels(neighbor) WHERE l IN $node_types)"

        cypher += """
        RETURN neighbor, labels(neighbor) AS neighbor_labels,
               relationships(path) AS rels,
               nodes(path) AS path_nodes,
               length(path) AS path_len
        ORDER BY path_len
        """

        params = {"id_value": id_value}
        if node_types:
            params["node_types"] = [_validate_label(l) for l in node_types]

        results = self.conn.execute_query(cypher, params)

        nodes = []
        relationships = []
        seen_nodes = set()
        seen_rels = set()

        for r in results:
            neighbor = r.get("neighbor")
            neighbor_labels = r.get("neighbor_labels", [])
            rels = r.get("rels", [])
            path_nodes = r.get("path_nodes", [])

            # Build relationships from path: nodes and rels alternate
            # path_nodes = [n0, n1, n2, ...], rels = [(n0, type, n1), (n1, type, n2), ...]
            # Each rel tuple: (from_node_dict, rel_type_string, to_node_dict)
            if rels and path_nodes:
                for rel in rels:
                    if isinstance(rel, tuple) and len(rel) == 3:
                        from_node = rel[0]
                        rel_type = rel[1]
                        to_node = rel[2]
                        rel_props = {}
                    elif isinstance(rel, str):
                        rel_type = rel
                        from_node = None
                        to_node = None
                        rel_props = {}
                    elif isinstance(rel, dict):
                        rel_type = rel.get("type", "RELATED_TO")
                        rel_props = {k: v for k, v in rel.items() if k not in ("type", "start", "end", "id")}
                        from_node = None
                        to_node = None
                    else:
                        continue

                    # Try to get from/to from path_nodes if rel tuple didn't provide them
                    if not from_node or not to_node:
                        continue

                    from_id = from_node.get("symbol") or from_node.get("code") or from_node.get("id")
                    to_id = to_node.get("symbol") or to_node.get("code") or to_node.get("id")

                    if from_id and to_id:
                        rel_key = f"{from_id}-{rel_type}-{to_id}"
                        # Also check reverse since graph is undirected
                        rel_key_rev = f"{to_id}-{rel_type}-{from_id}"
                        if rel_key not in seen_rels and rel_key_rev not in seen_rels:
                            seen_rels.add(rel_key)
                            relationships.append({
                                "source": from_id,
                                "target": to_id,
                                "type": rel_type,
                                "properties": rel_props
                            })

            # Process neighbor node
            if neighbor:
                node_id = neighbor.get("symbol") or neighbor.get("code") or neighbor.get("id")
                if node_id and node_id not in seen_nodes:
                    seen_nodes.add(node_id)
                    nodes.append({
                        "id": node_id,
                        "label": neighbor_labels[0] if neighbor_labels else "UNKNOWN",
                        "name": neighbor.get("name") or neighbor.get("title") or node_id,
                        "properties": {k: v for k, v in neighbor.items() if k not in ("labels",)}
                    })

        # Also add the start node
        start_node_result = self.conn.execute_query(
            f"MATCH (n:{label} {{{self._get_id_property(label)}: $id_value}}) RETURN n, labels(n) AS node_labels",
            {"id_value": id_value}
        )
        if start_node_result:
            start = start_node_result[0].get("n")
            start_labels = start_node_result[0].get("node_labels", [])
            if start:
                start_id = start.get("symbol") or start.get("code") or start.get("id")
                if start_id and start_id not in seen_nodes:
                    seen_nodes.add(start_id)
                    nodes.append({
                        "id": start_id,
                        "label": start_labels[0] if start_labels else "UNKNOWN",
                        "name": start.get("name") or start_id,
                        "properties": {k: v for k, v in start.items() if k not in ("labels",)}
                    })

        return {
            "nodes": nodes,
            "relationships": relationships
        }

    def get_relationships(
        self,
        from_label: str,
        from_id: str,
        to_label: Optional[str] = None,
        to_id: Optional[str] = None,
        rel_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """查询节点间的关系"""
        from_label = _validate_label(from_label)
        from_id_prop = self._get_id_property(from_label)

        rel_pattern = f":{rel_type}" if rel_type else ""

        to_match = ""
        to_params = {}
        return_clause = "from, r"
        if to_label:
            to_label = _validate_label(to_label)
            to_id_prop = self._get_id_property(to_label)
            to_match = f"-[r{rel_pattern}]->(to:{to_label} {{{to_id_prop}: $to_id}})"
            to_params = {"to_id": to_id}
            return_clause = "from, r, to"
        else:
            to_match = f"-[r{rel_pattern}]-()"

        cypher = f"""
        MATCH (from:{from_label} {{{from_id_prop}: $from_id}}){to_match}
        RETURN {return_clause}
        """

        params = {"from_id": from_id, **to_params}
        results = self.conn.execute_query(cypher, params)

        return [
            {
                "from": r["from"],
                "relationship": r["r"],
                "to": r.get("to")
            }
            for r in results
        ]

    # ============== 路径分析 ==============

    def find_shortest_path(
        self,
        from_label: str,
        from_id: str,
        to_label: str,
        to_id: str,
        max_length: int = 5,
        rel_types: Optional[List[str]] = None
    ) -> Optional[Dict[str, Any]]:
        """查找两个节点间的最短路径"""
        from_label = _validate_label(from_label)
        to_label = _validate_label(to_label)
        from_id_prop = self._get_id_property(from_label)
        to_id_prop = self._get_id_property(to_label)

        rel_filter = ""
        if rel_types:
            validated_rel_types = [_validate_rel_type(t) for t in rel_types]
            rel_types_str = "|".join(validated_rel_types)
            rel_filter = f":{rel_types_str}"

        cypher = f"""
        MATCH (from:{from_label} {{{from_id_prop}: $from_id}}),
              (to:{to_label} {{{to_id_prop}: $to_id}})
        MATCH path = shortestPath((from)-[r{rel_filter}*1..{max_length}]-(to))
        RETURN path
        """

        params = {"from_id": from_id, "to_id": to_id}
        results = self.conn.execute_query(cypher, params)

        if results:
            path = results[0].get("path")
            if path:
                # record.data() serializes a path as a list: [node, rel, node, rel, ...]
                if isinstance(path, list):
                    nodes = path[::2]  # every other element starting at 0
                    relationships = path[1::2]  # every other element starting at 1
                elif isinstance(path, dict):
                    nodes = path.get("nodes", [])
                    relationships = path.get("relationships", [])
                else:
                    nodes = []
                    relationships = []
                return {
                    "nodes": nodes,
                    "relationships": relationships,
                    "length": len(relationships)
                }
        return None

    def find_all_paths(
        self,
        from_label: str,
        from_id: str,
        to_label: str,
        to_id: str,
        max_length: int = 3,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """查找两个节点间的所有路径"""
        from_label = _validate_label(from_label)
        to_label = _validate_label(to_label)
        from_id_prop = self._get_id_property(from_label)
        to_id_prop = self._get_id_property(to_label)

        cypher = f"""
        MATCH (from:{from_label} {{{from_id_prop}: $from_id}}),
              (to:{to_label} {{{to_id_prop}: $to_id}})
        MATCH path = (from)-[*1..{max_length}]-(to)
        WHERE ALL(x IN nodes(path)[1..-1] WHERE NOT x = from AND NOT x = to)
        RETURN path
        LIMIT $limit
        """

        params = {"from_id": from_id, "to_id": to_id, "limit": limit}
        results = self.conn.execute_query(cypher, params)

        paths = []
        for r in results:
            path = r.get("path")
            if path:
                if isinstance(path, list):
                    nodes = path[::2]
                    relationships = path[1::2]
                elif isinstance(path, dict):
                    nodes = path.get("nodes", [])
                    relationships = path.get("relationships", [])
                else:
                    nodes = []
                    relationships = []
                paths.append({
                    "nodes": nodes,
                    "relationships": relationships,
                    "length": len(relationships)
                })
        return paths

    # ============== 图统计 ==============

    def get_graph_stats(self) -> Dict[str, Any]:
        """获取图统计信息"""
        queries = {
            "node_count": """
            MATCH (n)
            RETURN count(n) AS count, labels(n) AS labels
            """,
            "edge_count": """
            MATCH ()-[r]->()
            RETURN count(r) AS count, type(r) AS type
            """,
            "label_counts": """
            CALL db.labels() YIELD label
            MATCH (n)
            WHERE label IN labels(n)
            RETURN label, count(*) AS count
            """,
            "relationship_counts": """
            CALL db.relationshipTypes() YIELD relationshipType
            MATCH ()-[r]->()
            WHERE type(r) = relationshipType
            RETURN relationshipType, count(*) AS count
            """
        }

        stats = {}
        for key, query in queries.items():
            try:
                results = self.conn.execute_query(query)
                stats[key] = results
            except Exception as e:
                logger.warning(f"统计查询失败 {key}: {e}")
                stats[key] = []

        return stats

    # ============== 工具方法 ==============

    def _get_id_property(self, label: str) -> str:
        """获取节点类型的主键属性名"""
        id_mapping = {
            "STOCK": "symbol",
            "INDUSTRY": "code",
            "CONCEPT": "code",
            "INDEX": "code",
            "EVENT": "id",
            "MACRO": "code",
        }
        return id_mapping.get(label.upper(), "id")

    def create_fulltext_index(self, index_name: str, labels: List[str], properties: List[str]):
        """创建全文索引"""
        # 检查索引是否已存在
        check_query = "SHOW INDEXES WHERE name = $name"
        existing = self.conn.execute_query(check_query, {"name": index_name})
        if existing:
            logger.info(f"索引 {index_name} 已存在")
            return

        labels_str = ":".join(labels)
        props_str = ", ".join([f"'{p}'" for p in properties])

        cypher = f"""
        CREATE FULLTEXT INDEX {index_name}
        FOR (n:{labels_str})
        ON EACH [{props_str}]
        """
        self.conn.execute_write(cypher)
        logger.info(f"已创建全文索引: {index_name}")

    def create_vector_index(self, index_name: str, label: str, property_name: str, dimension: int = 768):
        """创建向量索引"""
        check_query = "SHOW INDEXES WHERE name = $name"
        existing = self.conn.execute_query(check_query, {"name": index_name})
        if existing:
            logger.info(f"向量索引 {index_name} 已存在")
            return

        cypher = f"""
        CREATE VECTOR INDEX {index_name}
        FOR (n:{label})
        ON (n.{property_name})
        OPTIONS {{
            indexConfig: {{
                `vector.dimensions`: {dimension},
                `vector.similarity_function`: 'cosine'
            }}
        }}
        """
        self.conn.execute_write(cypher)
        logger.info(f"已创建向量索引: {index_name}")


# 全局服务实例
graph_query_service = GraphQueryService()


def get_graph_query_service() -> GraphQueryService:
    """获取图查询服务实例"""
    return graph_query_service
