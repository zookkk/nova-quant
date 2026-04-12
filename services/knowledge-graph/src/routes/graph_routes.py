"""
知识图谱 API 路由
"""
from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

from src.services.graph_query_service import get_graph_query_service
from src.services.sync_service import get_mysql_sync_service

router = APIRouter(prefix="/api/graph", tags=["knowledge-graph"])
graph_service = get_graph_query_service()
sync_service = get_mysql_sync_service()


# ============== 允许的枚举值 ==============

ALLOWED_EVENT_TYPES = frozenset({
    "financial_report", "announcement", "news", "sentiment",
    "earnings", "dividend", "merger", "lawsuit", "regulatory"
})

ALLOWED_MACRO_CATEGORIES = frozenset({
    "CPI", "PPI", "M2", "LPR", "GDP", "unemployment",
    "PMI", "reserve_ratio", "trade_balance", "industrial_production"
})

ALLOWED_REL_TYPES = frozenset({
    "BELONGS_TO", "RELATED_TO", "SUPPLIER", "CUSTOMER",
    "COMPETITOR", "HAS_EVENT", "AFFECTED_BY", "IN_INDEX",
    "SIMILAR_TO"
})

ALLOWED_NODE_TYPES = frozenset({
    "STOCK", "INDUSTRY", "CONCEPT", "INDEX", "EVENT", "MACRO"
})

class NodeQueryRequest(BaseModel):
    label: str
    id_value: str


class NeighborQueryRequest(BaseModel):
    label: str
    id_value: str
    hops: int = 1
    rel_types: Optional[List[str]] = None
    node_types: Optional[List[str]] = None



class SearchRequest(BaseModel):
    query: str
    labels: Optional[List[str]] = None
    limit: int = 20


# ============== 节点查询接口 ==============

@router.get("/nodes/{label}/{id_value}")
async def get_node(label: str, id_value: str):
    """获取单个节点"""
    node = graph_service.get_node_by_id(label, id_value)
    if not node:
        raise HTTPException(status_code=404, detail=f"节点未找到: {label}.{id_value}")
    return {"success": True, "data": node}


@router.get("/nodes")
async def list_nodes(
    label: str = Query(..., description="节点类型"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200)
):
    """列出指定类型的节点"""
    nodes = graph_service.list_nodes(label, skip, limit)
    return {"success": True, "data": nodes, "total": len(nodes)}


@router.post("/search")
async def search_nodes(request: SearchRequest):
    """全文搜索节点"""
    results = graph_service.search_nodes(request.query, request.labels, request.limit)
    return {"success": True, "data": results}


# ============== 关系查询接口 ==============

@router.get("/neighbors")
async def get_neighbors(
    label: str = Query(...),
    id_value: str = Query(...),
    hops: int = Query(1, ge=1, le=5),
    rel_types: Optional[str] = Query(None),
    node_types: Optional[str] = Query(None)
):
    """获取节点的邻居（多跳查询）"""
    # Validate and filter rel_types
    validated_rel_types = None
    if rel_types:
        raw_types = [r.strip() for r in rel_types.split(",")]
        validated_rel_types = [t for t in raw_types if t in ALLOWED_REL_TYPES]
        if len(validated_rel_types) != len(raw_types):
            invalid = set(raw_types) - set(validated_rel_types)
            raise HTTPException(
                status_code=400,
                detail=f"无效的关系类型: {sorted(invalid)}，允许的值: {sorted(ALLOWED_REL_TYPES)}"
            )

    # Validate and filter node_types
    validated_node_types = None
    if node_types:
        raw_types = [t.strip() for t in node_types.split(",")]
        validated_node_types = [t for t in raw_types if t in ALLOWED_NODE_TYPES]
        if len(validated_node_types) != len(raw_types):
            invalid = set(raw_types) - set(validated_node_types)
            raise HTTPException(
                status_code=400,
                detail=f"无效的节点类型: {sorted(invalid)}，允许的值: {sorted(ALLOWED_NODE_TYPES)}"
            )

    result = graph_service.get_neighbors(
        label,
        id_value,
        hops,
        validated_rel_types,
        validated_node_types
    )
    return {"success": True, "data": result}


@router.get("/relationships")
async def get_relationships(
    from_label: str = Query(...),
    from_id: str = Query(...),
    to_label: Optional[str] = None,
    to_id: Optional[str] = None,
    rel_type: Optional[str] = None
):
    """查询节点间的关系"""
    results = graph_service.get_relationships(
        from_label, from_id, to_label, to_id, rel_type
    )
    return {"success": True, "data": results}


# ============== 路径分析接口 ==============

@router.get("/shortest-path")
async def find_shortest_path(
    from_label: str = Query(...),
    from_id: str = Query(...),
    to_label: str = Query(...),
    to_id: str = Query(...),
    max_length: int = Query(5, ge=1, le=10),
    rel_types: Optional[str] = Query(None)
):
    """查找两个节点间的最短路径"""
    # Validate and filter rel_types
    validated_rel_types = None
    if rel_types:
        raw_types = [r.strip() for r in rel_types.split(",")]
        validated_rel_types = [t for t in raw_types if t in ALLOWED_REL_TYPES]
        if len(validated_rel_types) != len(raw_types):
            invalid = set(raw_types) - set(validated_rel_types)
            raise HTTPException(
                status_code=400,
                detail=f"无效的关系类型: {sorted(invalid)}，允许的值: {sorted(ALLOWED_REL_TYPES)}"
            )

    result = graph_service.find_shortest_path(
        from_label,
        from_id,
        to_label,
        to_id,
        max_length,
        validated_rel_types
    )
    if not result:
        raise HTTPException(
            status_code=404,
            detail="未找到连接路径"
        )
    return {"success": True, "data": result}


@router.get("/all-paths")
async def find_all_paths(
    from_label: str = Query(...),
    from_id: str = Query(...),
    to_label: str = Query(...),
    to_id: str = Query(...),
    max_length: int = Query(3, ge=1, le=5),
    limit: int = Query(10, ge=1, le=50)
):
    """查找两个节点间的所有路径"""
    results = graph_service.find_all_paths(
        from_label, from_id, to_label, to_id, max_length, limit
    )
    return {"success": True, "data": results}


# ============== 图统计接口 ==============

@router.get("/stats")
async def get_graph_stats():
    """获取图统计信息"""
    stats = graph_service.get_graph_stats()
    return {"success": True, "data": stats}


@router.get("/labels")
async def get_labels():
    """获取所有节点标签"""
    results = graph_service.conn.execute_query("CALL db.labels() YIELD label RETURN label")
    return {"success": True, "data": [r["label"] for r in results]}


@router.get("/relationship-types")
async def get_relationship_types():
    """获取所有关系类型"""
    results = graph_service.conn.execute_query(
        "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType"
    )
    return {"success": True, "data": [r["relationshipType"] for r in results]}


# ============== 数据同步接口 ==============

@router.post("/sync/full")
async def trigger_full_sync(background_tasks: BackgroundTasks):
    """触发全量数据同步（后台任务）"""
    background_tasks.add_task(sync_service.full_sync)
    return {
        "success": True,
        "message": "全量同步任务已启动，请在后台查看进度"
    }


@router.post("/sync/indexes")
async def create_indexes():
    """创建 Neo4j 索引"""
    sync_service.create_indexes()
    return {"success": True, "message": "索引创建完成"}


@router.get("/sync/status")
async def get_sync_status():
    """获取同步状态"""
    stats = graph_service.get_graph_stats()
    return {"success": True, "data": stats}


@router.post("/sync/events")
async def trigger_sync_events(background_tasks: BackgroundTasks):
    """触发事件数据采集（后台任务）"""
    background_tasks.add_task(sync_service.sync_events)
    return {
        "success": True,
        "message": "事件采集任务已启动，请在后台查看进度"
    }


@router.post("/sync/macro")
async def trigger_sync_macro(background_tasks: BackgroundTasks):
    """触发宏观数据采集（后台任务）"""
    background_tasks.add_task(sync_service.sync_macro)
    return {
        "success": True,
        "message": "宏观数据采集任务已启动，请在后台查看进度"
    }


@router.get("/events")
async def list_events(
    event_type: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200)
):
    """查询事件列表"""
    if event_type and event_type not in ALLOWED_EVENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的事件类型: {event_type}，允许的值: {sorted(ALLOWED_EVENT_TYPES)}"
        )

    conditions = []
    params = {"limit": limit}

    if event_type:
        conditions.append("e.type = $type")
        params["type"] = event_type

    if start_date:
        conditions.append("e.publish_time >= $start_date")
        params["start_date"] = start_date

    if end_date:
        conditions.append("e.publish_time <= $end_date")
        params["end_date"] = end_date

    where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

    cypher = f"""
    MATCH (e:EVENT)
    {where_clause}
    RETURN e
    ORDER BY e.publish_time DESC
    LIMIT $limit
    """

    results = graph_service.conn.execute_query(cypher, params)
    return {"success": True, "data": [r["e"] for r in results], "total": len(results)}


@router.get("/macro")
async def list_macro(
    category: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200)
):
    """查询宏观数据列表"""
    if category and category not in ALLOWED_MACRO_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的宏观类别: {category}，允许的值: {sorted(ALLOWED_MACRO_CATEGORIES)}"
        )

    conditions = []
    params = {"limit": limit}

    if category:
        conditions.append("m.category = $category")
        params["category"] = category

    if start_date:
        conditions.append("m.publish_time >= $start_date")
        params["start_date"] = start_date

    if end_date:
        conditions.append("m.publish_time <= $end_date")
        params["end_date"] = end_date

    where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

    cypher = f"""
    MATCH (m:MACRO)
    {where_clause}
    RETURN m
    ORDER BY m.publish_time DESC
    LIMIT $limit
    """

    results = graph_service.conn.execute_query(cypher, params)
    return {"success": True, "data": [r["m"] for r in results], "total": len(results)}


# ============== 嵌入和向量检索接口 ==============

@router.post("/embeddings/generate")
async def generate_embeddings(
    label: str = Query(..., description="节点类型"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    """为指定类型的节点生成嵌入向量"""
    try:
        from src.services.embedding_service import get_embedding_service

        embedding_service = get_embedding_service()
        validated_label = graph_service._validate_label(label)

        # 获取节点
        nodes = graph_service.list_nodes(validated_label, skip=skip, limit=limit)

        results = []
        for node in nodes:
            text = embedding_service.generate_node_embedding_text(validated_label, node)
            embedding = embedding_service.embed_text(text)

            results.append({
                "node_id": node.get("symbol") or node.get("code") or node.get("id"),
                "label": validated_label,
                "embedding_dimension": len(embedding) if embedding else 0,
            })

        return {
            "success": True,
            "label": validated_label,
            "total": len(results),
            "results": results,
        }
    except Exception as e:
        logger.error(f"生成嵌入失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/embeddings/similarity")
async def find_similar_nodes(
    query_text: str,
    label: Optional[str] = Query(None, description="限定节点类型"),
    limit: int = Query(10, ge=1, le=50),
):
    """基于文本相似度查找相似节点"""
    try:
        from src.services.embedding_service import get_embedding_service

        embedding_service = get_embedding_service()

        # 生成查询嵌入
        query_embedding = embedding_service.embed_text(query_text)

        # 查找相似节点
        similar = embedding_service.find_similar(
            query_embedding,
            label=label,
            limit=limit,
        )

        return {
            "success": True,
            "query": query_text,
            "results": similar,
        }
    except Exception as e:
        logger.error(f"相似度搜索失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/indexes/vector")
async def create_vector_index(
    label: str = Query(..., description="节点类型"),
    property_name: str = Query("embedding", description="向量属性名"),
    dimension: int = Query(768, ge=128, le=1536, description="向量维度"),
):
    """创建向量索引"""
    try:
        validated_label = graph_service._validate_label(label)
        graph_service.create_vector_index(validated_label, property_name, dimension)

        return {
            "success": True,
            "message": f"向量索引已创建: {validated_label}.{property_name}",
        }
    except Exception as e:
        logger.error(f"创建向量索引失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 关系抽取接口 ==============

class RelationExtractionRequest(BaseModel):
    """关系抽取请求"""
    text: str
    source_symbol: Optional[str] = None


@router.post("/relations/extract")
async def extract_relations(request: RelationExtractionRequest):
    """从文本中抽取关系"""
    try:
        from src.services.relation_extractor import get_relation_extractor

        extractor = get_relation_extractor()
        relations = extractor.extract_relations_from_text(
            request.text,
            source_symbol=request.source_symbol,
        )

        return {
            "success": True,
            "text": request.text,
            "relations": relations,
            "total": len(relations),
        }
    except Exception as e:
        logger.error(f"关系抽取失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/relations/extract-batch")
async def extract_relations_batch(
    texts: List[str],
    source_symbols: Optional[List[str]] = None,
):
    """批量抽取关系"""
    try:
        from src.services.relation_extractor import get_relation_extractor

        extractor = get_relation_extractor()
        all_relations = extractor.extract_from_news_batch(texts)

        return {
            "success": True,
            "total_texts": len(texts),
            "total_relations": len(all_relations),
            "relations": all_relations,
        }
    except Exception as e:
        logger.error(f"批量关系抽取失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/relations/industry-chain")
async def get_industry_chain(
    industry: str = Query(..., description="行业名称"),
):
    """获取产业链关系"""
    try:
        from src.services.relation_extractor import get_relation_extractor

        extractor = get_relation_extractor()
        chain = extractor.extract_industry_chain_relations(industry)

        return {
            "success": True,
            "industry": industry,
            "chain": chain,
        }
    except Exception as e:
        logger.error(f"获取产业链失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
