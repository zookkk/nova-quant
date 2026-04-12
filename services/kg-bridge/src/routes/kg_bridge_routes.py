"""
KG Bridge API 路由

提供 Graph RAG、图谱上下文、信号生成等 API
"""
from typing import Optional, List, Set
from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

logger = __import__("logging").getLogger(__name__)

router = APIRouter(prefix="/api/kg-bridge", tags=["kg-bridge"])


class RAGSearchRequest(BaseModel):
    """Graph RAG 搜索请求"""
    query: str
    symbol: Optional[str] = None
    limit: int = 10


class CausalVerificationRequest(BaseModel):
    """因果验证请求"""
    symbol: str
    treatment: str
    outcome: str
    common_causes: Optional[list] = None


# ==================== Graph RAG 搜索 ====================

@router.post("/rag-search")
async def rag_search(request: RAGSearchRequest):
    """
    Graph RAG 混合检索

    结合语义检索和图谱推理，理解自然语言查询
    """
    try:
        from src.rag_search import get_graph_rag_search
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        search = get_graph_rag_search(neo4j)
        results = search.search(
            query=request.query,
            symbol=request.symbol,
            limit=request.limit,
        )

        return {
            "success": True,
            "query": request.query,
            "intent": results.get("intent"),
            "results": results.get("results", []),
        }

    except Exception as e:
        logger.error(f"RAG 搜索失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 股票图谱上下文 ====================

@router.get("/stock-context")
async def get_stock_context(
    symbol: str = Query(..., description="股票代码"),
    hops: int = Query(2, ge=1, le=3, description="遍历跳数"),
    include_events_days: int = Query(30, ge=1, le=90, description="包含最近 N 天的事件"),
):
    """
    获取股票图谱上下文

    聚合单只股票的完整图谱信息
    """
    try:
        from src.context_service import get_stock_context_service
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        service = get_stock_context_service(neo4j)
        context = service.get_stock_context(
            symbol=symbol,
            hops=hops,
            include_events_days=include_events_days,
        )

        return {
            "success": True,
            "symbol": symbol,
            "context": context,
        }

    except Exception as e:
        logger.error(f"获取股票上下文失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stock-context/text")
async def get_stock_context_text(
    symbol: str = Query(..., description="股票代码"),
):
    """
    获取股票图谱上下文（文本格式）

    用于 RAG 的文本格式上下文
    """
    try:
        from src.context_service import get_stock_context_service
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        service = get_stock_context_service(neo4j)
        text = service.get_context_for_rag(symbol)

        return {
            "success": True,
            "symbol": symbol,
            "context_text": text,
        }

    except Exception as e:
        logger.error(f"获取股票上下文文本失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 图谱信号 ====================

@router.get("/signals")
async def get_stock_signals(
    symbol: str = Query(..., description="股票代码"),
):
    """
    获取股票图谱信号

    基于图谱分析生成 BUY/HOLD/SELL 信号
    """
    try:
        from src.signal_generator import get_signal_generator
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        generator = get_signal_generator(neo4j)
        signals = generator.generate_signals(symbol)

        return {
            "success": True,
            "symbol": symbol,
            "signals": signals,
        }

    except Exception as e:
        logger.error(f"生成信号失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 因果验证 ====================

@router.post("/causal-verification")
async def causal_verification(request: CausalVerificationRequest):
    """
    因果验证

    使用 DoWhy 验证因果关系
    """
    try:
        from src.causal_verifier import get_causal_verifier

        verifier = get_causal_verifier()
        result = verifier.verify(
            symbol=request.symbol,
            treatment=request.treatment,
            outcome=request.outcome,
            common_causes=request.common_causes or [],
        )

        return {
            "success": True,
            "symbol": request.symbol,
            "verification": result,
        }

    except Exception as e:
        logger.error(f"因果验证失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/causal-verification/{symbol}")
async def get_causal_verification_by_symbol(
    symbol: str,
    event_ids: Optional[str] = Query(None, description="事件ID列表，逗号分隔"),
):
    """
    获取股票的因果验证结果

    验证事件对股价的因果影响
    """
    try:
        from src.causal_verifier import get_causal_verifier

        verifier = get_causal_verifier()

        events = None
        if event_ids:
            events = [e.strip() for e in event_ids.split(",")]

        result = verifier.verify_events(symbol, events)

        return {
            "success": True,
            "symbol": symbol,
            "verification": result,
        }

    except Exception as e:
        logger.error(f"因果验证失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 图分析 ====================

@router.get("/analytics/pagerank")
async def get_pagerank(
    damping: float = Query(0.85, ge=0, le=1, description="阻尼系数"),
    max_iterations: int = Query(20, ge=1, le=100, description="最大迭代次数"),
):
    """PageRank 中心性分析"""
    try:
        from src.graph_analytics import get_graph_analytics_service
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        service = get_graph_analytics_service(neo4j)
        result = service.compute_pagerank(damping=damping, max_iterations=max_iterations)

        return result

    except Exception as e:
        logger.error(f"PageRank 分析失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/community")
async def get_community_detection(
    resolution: float = Query(1.0, ge=0.1, le=10, description="分辨率"),
):
    """Louvain 社区检测"""
    try:
        from src.graph_analytics import get_graph_analytics_service
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        service = get_graph_analytics_service(neo4j)
        result = service.compute_louvain(resolution=resolution)

        return result

    except Exception as e:
        logger.error(f"社区检测失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/stats")
async def get_graph_stats():
    """图统计信息"""
    try:
        from src.graph_analytics import get_graph_analytics_service
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        service = get_graph_analytics_service(neo4j)
        result = service.get_graph_stats()

        return result

    except Exception as e:
        logger.error(f"图统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/similar/{symbol}")
async def get_similar_stocks(
    symbol: str,
    limit: int = Query(10, ge=1, le=50, description="返回数量"),
):
    """相似股票计算"""
    try:
        from src.graph_analytics import get_graph_analytics_service
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        service = get_graph_analytics_service(neo4j)
        result = service.compute_node_similarity(symbol, limit=limit)

        return result

    except Exception as e:
        logger.error(f"相似度计算失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 混淆因素分析 ====================

@router.get("/causal-verification/{symbol}/confounders")
async def get_confounder_analysis(symbol: str):
    """混淆因素识别和报告"""
    try:
        from src.confounding_control import get_confounding_controller
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        controller = get_confounding_controller(neo4j if neo4j.driver else None)

        report = controller.get_confounder_report(
            symbol=symbol,
            treatment="event_sentiment",
            outcome="stock_return_5d",
        )

        return {
            "success": True,
            "symbol": symbol,
            "confounder_report": report,
        }

    except Exception as e:
        logger.error(f"混淆因素分析失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/causal-verification/batch")
async def batch_causal_verification(
    symbols: List[str],
    verification_type: str = Query("event_to_price", description="验证类型"),
):
    """批量因果验证"""
    try:
        from src.causal_verifier import get_causal_verifier

        verifier = get_causal_verifier()
        results = verifier.batch_verify(symbols, verification_type)

        return {
            "success": True,
            "results": results,
        }

    except Exception as e:
        logger.error(f"批量因果验证失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== GNN 信号 ====================

@router.get("/gnn/signals")
async def get_gnn_signals(
    symbol: Optional[str] = Query(None, description="股票代码，不传则返回全部"),
):
    """GNN 股票信号"""
    try:
        from src.gnn_signal_generator import get_gnn_signal_generator
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        generator = get_gnn_signal_generator(neo4j)
        result = generator.generate_signals(symbol)

        return result

    except Exception as e:
        logger.error(f"GNN 信号生成失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/gnn/embedding/{symbol}")
async def get_gnn_embedding(symbol: str):
    """获取股票的 GNN 嵌入向量"""
    try:
        from src.gnn_signal_generator import get_gnn_signal_generator
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        generator = get_gnn_signal_generator(neo4j)
        embedding = generator.get_embedding(symbol)

        if embedding is not None:
            return {
                "success": True,
                "symbol": symbol,
                "embedding": embedding.tolist(),
                "dimension": len(embedding),
            }
        else:
            raise HTTPException(status_code=404, detail="无法获取嵌入向量")

    except Exception as e:
        logger.error(f"获取 GNN 嵌入失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/gnn/train")
async def train_gnn_model(
    epochs: int = Query(50, ge=1, le=200, description="训练轮次"),
    hidden_dim: int = Query(128, ge=16, le=512, description="隐藏层维度"),
):
    """训练 GNN 模型"""
    try:
        from src.gnn_trainer import get_gnn_trainer
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j = get_neo4j_connection()
        if not neo4j.driver:
            raise HTTPException(status_code=503, detail="Neo4j 未连接")

        trainer = get_gnn_trainer(
            neo4j,
            epochs=epochs,
            hidden_dim=hidden_dim,
        )
        trainer.prepare()
        result = trainer.train()

        return {
            "success": True,
            "training_result": result,
        }

    except Exception as e:
        logger.error(f"GNN 训练失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 流式更新 ====================

@router.websocket("/ws/streaming")
async def streaming_websocket(websocket: WebSocket):
    """WebSocket 流式更新连接"""
    from src.websocket_broadcaster import get_connection_manager

    manager = get_connection_manager()
    symbols = set()

    await manager.connect(websocket, symbols)

    try:
        while True:
            data = await websocket.receive_json()

            # 处理订阅请求
            if data.get("action") == "subscribe":
                new_symbols = set(data.get("symbols", []))
                # 清理旧订阅
                for s in symbols:
                    if s in manager.symbol_connections and websocket in manager.symbol_connections[s]:
                        manager.symbol_connections[s].discard(websocket)
                # 添加新订阅
                symbols = new_symbols
                for s in symbols:
                    if s not in manager.symbol_connections:
                        manager.symbol_connections[s] = set()
                    manager.symbol_connections[s].add(websocket)
                    manager.active_connections[websocket] = symbols

                await websocket.send_json({
                    "type": "subscribed",
                    "symbols": list(symbols),
                })

            elif data.get("action") == "unsubscribe":
                remove_symbols = set(data.get("symbols", []))
                symbols -= remove_symbols
                for s in remove_symbols:
                    if s in manager.symbol_connections:
                        manager.symbol_connections[s].discard(websocket)
                manager.active_connections[websocket] = symbols

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket 错误: {e}")
        manager.disconnect(websocket)


@router.get("/streaming/status")
async def get_streaming_status():
    """获取流式更新状态"""
    from src.websocket_broadcaster import get_connection_manager

    manager = get_connection_manager()

    return {
        "success": True,
        "active_connections": manager.get_connection_count(),
        "total_symbols_tracked": len(manager.symbol_connections),
    }
