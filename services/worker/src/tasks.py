from datetime import datetime, timedelta, timezone
from typing import List, Dict, Optional
import logging
import json
import os

from .celery_app import app, settings

logger = logging.getLogger(__name__)

# Dead-letter queue directory for failed tasks
DEAD_LETTER_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "dead_letter")


def store_failed_task(task_name: str, args: tuple, error: str):
    """Store failed task info for manual review after retry exhaustion"""
    try:
        os.makedirs(DEAD_LETTER_DIR, exist_ok=True)
        timestamp = datetime.now(timezone.utc).isoformat()
        filename = f"failed_{task_name.replace('.', '_')}_{int(datetime.now().timestamp())}.json"
        filepath = os.path.join(DEAD_LETTER_DIR, filename)
        data = {
            "task_name": task_name,
            "args": list(args) if args else [],
            "error": error,
            "timestamp": timestamp
        }
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.critical(f"失败任务已保存到: {filepath}")
    except Exception as e:
        logger.error(f"保存失败任务信息时出错: {e}")


@app.task(bind=True, max_retries=3)
def fetch_daily_ohlcv(
    self,
    symbol: str,
    exchange: str,
    start_date: str,
    end_date: str,
    adjust_type: str = 'none',
    source: str = 'tushare'
):
    """Fetch daily OHLCV data for a single stock"""
    # TODO: Implement using market-data service data sources
    return {'status': 'success', 'symbol': symbol, 'records': 0}


@app.task(bind=True, max_retries=3)
def fetch_stock_list(self, source: str = 'tushare'):
    """Fetch and store the complete stock list"""
    # TODO: Implement using market-data service data sources
    return {'status': 'success', 'stock_count': 0}


@app.task
def update_all_daily_data(trading_date: Optional[str] = None):
    """Update daily data for all stocks (scheduled task)"""
    if trading_date is None:
        trading_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')

    # Get list of symbols to update (simplified)
    symbols = [
        ('000001', 'SZ'),
        ('000002', 'SZ'),
        ('600000', 'SH'),
        ('600036', 'SH'),
    ]

    # Fan out individual fetch tasks
    for symbol, exchange in symbols:
        fetch_daily_ohlcv.delay(symbol, exchange, trading_date, trading_date)

    return {'status': 'dispatched', 'symbol_count': len(symbols)}


@app.task
def cleanup_old_tick_data(days_to_keep: int = 7):
    """Remove tick data older than specified days"""
    cutoff = datetime.now() - timedelta(days=days_to_keep)
    # Would execute: DELETE FROM market_data.ticks WHERE time < cutoff
    return {'status': 'cleaned', 'cutoff': cutoff.isoformat()}


@app.task
def sync_trading_calendar(exchange: str = 'SSE', months_ahead: int = 3):
    """Sync trading calendar for the next N months"""
    # TODO: Implement using market-data service data sources
    return {'status': 'success', 'exchange': exchange, 'days': 0}


# ============== 知识图谱数据采集任务 ==============

@app.task(bind=True, max_retries=3)
def collect_events(self, symbols: Optional[List[str]] = None):
    """采集知识图谱事件数据"""
    try:
        from src.services.event_collector import get_event_collector
        from src.repositories.neo4j_repository import get_neo4j_connection

        collector = get_event_collector()
        events = collector.collect_all_events(symbols)

        neo4j_conn = get_neo4j_connection()
        created = 0
        failed = 0
        for event in events:
            try:
                import uuid
                event_id = f"evt_{uuid.uuid4().hex[:8]}"
                cypher = """
                MERGE (e:EVENT {id: $event_id})
                SET e.type = $type, e.title = $title, e.content = $content,
                    e.publish_time = $publish_time, e.source = $source,
                    e.sentiment_score = $sentiment_score, e.updated_at = $updated_at
                """
                from datetime import datetime, timezone
                dt = datetime.now(timezone.utc)
                params = {
                    "event_id": event_id,
                    "type": event.get("type", "news"),
                    "title": event.get("title", "")[:200],
                    "content": event.get("content", "")[:2000],
                    "publish_time": event.get("publish_time", dt.isoformat()),
                    "source": event.get("source", "unknown"),
                    "sentiment_score": event.get("sentiment_score", 0.0),
                    "updated_at": dt.isoformat()
                }
                neo4j_conn.execute_write(cypher, params)

                # 创建股票-事件关系
                symbol = event.get("symbol")
                if symbol:
                    rel_cypher = """
                    MATCH (s:STOCK {symbol: $symbol})
                    MATCH (e:EVENT {id: $event_id})
                    MERGE (s)-[r:HAS_EVENT]->(e)
                    """
                    neo4j_conn.execute_write(rel_cypher, {"symbol": symbol, "event_id": event_id})

                created += 1
            except Exception as e:
                failed += 1
                logger.warning(f"同步单个事件失败: {e}")

        return {'status': 'success', 'events_collected': len(events), 'events_created': created, 'events_failed': failed}

    except Exception as exc:
        if self.request.retries < self.max_retries:
            logger.warning(f"事件采集失败，重试 {self.request.retries + 1}/{self.max_retries}: {exc}")
            raise self.retry(exc=exc, countdown=120)
        else:
            logger.critical(f"事件采集最终失败，已达最大重试次数 {self.max_retries}: {exc}")
            store_failed_task(self.name, (symbols,), str(exc))
            raise


@app.task(bind=True, max_retries=3)
def collect_macro(self):
    """采集宏观数据"""
    try:
        from src.services.macro_collector import get_macro_collector
        from src.repositories.neo4j_repository import get_neo4j_connection

        collector = get_macro_collector()
        macro_data = collector.collect_all_macro()

        neo4j_conn = get_neo4j_connection()
        created = 0
        failed = 0
        for data in macro_data:
            try:
                macro_id = f"macro_{data.get('category', '')}_{data.get('publish_time', '')}"
                cypher = """
                MERGE (m:MACRO {id: $macro_id})
                SET m.category = $category, m.title = $title, m.content = $content,
                    m.value = $value, m.unit = $unit, m.frequency = $frequency,
                    m.impact_level = $impact_level, m.publish_time = $publish_time,
                    m.source = $source, m.updated_at = $updated_at
                """
                from datetime import datetime, timezone
                dt = datetime.now(timezone.utc)
                params = {
                    "macro_id": macro_id,
                    "category": data.get("category", "unknown"),
                    "title": data.get("title", "")[:200],
                    "content": data.get("content", "")[:1000],
                    "value": data.get("value"),
                    "unit": data.get("unit", ""),
                    "frequency": data.get("frequency", "monthly"),
                    "impact_level": data.get("impact_level", "medium"),
                    "publish_time": data.get("publish_time", dt.isoformat()),
                    "source": data.get("source", "unknown"),
                    "updated_at": dt.isoformat()
                }
                neo4j_conn.execute_write(cypher, params)
                created += 1
            except Exception as e:
                failed += 1
                logger.warning(f"同步单个宏观数据失败: {e}")

        return {'status': 'success', 'macro_collected': len(macro_data), 'macro_created': created, 'macro_failed': failed}

    except Exception as exc:
        if self.request.retries < self.max_retries:
            logger.warning(f"宏观数据采集失败，重试 {self.request.retries + 1}/{self.max_retries}: {exc}")
            raise self.retry(exc=exc, countdown=120)
        else:
            logger.critical(f"宏观数据采集最终失败，已达最大重试次数 {self.max_retries}: {exc}")
            store_failed_task(self.name, (), str(exc))
            raise


@app.task(bind=True, max_retries=3)
def full_sync_kg(self):
    """执行知识图谱全量同步"""
    try:
        from src.services.sync_service import get_mysql_sync_service

        sync = get_mysql_sync_service()
        results = sync.full_sync()
        return {'status': 'success', 'results': results}

    except Exception as exc:
        if self.request.retries < self.max_retries:
            logger.warning(f"全量同步失败，重试 {self.request.retries + 1}/{self.max_retries}: {exc}")
            raise self.retry(exc=exc, countdown=300)
        else:
            logger.critical(f"全量同步最终失败，已达最大重试次数 {self.max_retries}: {exc}")
            store_failed_task(self.name, (), str(exc))
            raise


# ============== 嵌入向量生成任务 ==============

@app.task(bind=True, max_retries=3)
def generate_node_embeddings(
    self,
    node_type: str,
    batch_size: int = 100,
):
    """为指定类型的节点生成嵌入向量并存储到 Neo4j"""
    try:
        from src.services.embedding_service import get_embedding_service
        from src.repositories.neo4j_repository import get_neo4j_connection

        embedding_service = get_embedding_service()
        neo4j_conn = get_neo4j_connection()

        # 获取节点
        query = f"""
        MATCH (n:{node_type})
        RETURN n
        SKIP $skip
        LIMIT $limit
        """
        processed = 0
        failed = 0
        skip = 0

        while True:
            results = neo4j_conn.execute_query(query, {"skip": skip, "limit": batch_size})
            if not results:
                break

            for row in results:
                try:
                    node = row["n"]
                    text = embedding_service.generate_node_embedding_text(node_type, node)
                    embedding = embedding_service.embed_text(text)

                    if embedding is not None:
                        # 存储嵌入向量到节点
                        update_query = f"""
                        MATCH (n:{node_type} {{symbol: $symbol}})
                        SET n.embedding = $embedding, n.embedding_updated = timestamp()
                        """
                        symbol = node.get("symbol") or node.get("code") or node.get("id")
                        if symbol:
                            neo4j_conn.execute_write(
                                update_query,
                                {"symbol": symbol, "embedding": embedding.tolist()}
                            )
                            processed += 1
                        else:
                            failed += 1
                    else:
                        failed += 1
                except Exception as e:
                    failed += 1
                    logger.warning(f"生成单个节点嵌入失败: {e}")

            skip += batch_size

        return {
            'status': 'success',
            'node_type': node_type,
            'processed': processed,
            'failed': failed,
        }

    except Exception as exc:
        if self.request.retries < self.max_retries:
            logger.warning(f"嵌入生成失败，重试 {self.request.retries + 1}/{self.max_retries}: {exc}")
            raise self.retry(exc=exc, countdown=300)
        else:
            logger.critical(f"嵌入生成最终失败，已达最大重试次数 {self.max_retries}: {exc}")
            store_failed_task(self.name, (node_type, batch_size), str(exc))
            raise


@app.task
def generate_all_embeddings():
    """为所有类型的节点生成嵌入向量"""
    node_types = ["STOCK", "INDUSTRY", "CONCEPT", "EVENT", "MACRO"]
    results = []

    for node_type in node_types:
        result = generate_node_embeddings.delay(node_type)
        results.append({'node_type': node_type, 'task_id': result.id})

    return {'status': 'dispatched', 'tasks': results}


# ============== 关系抽取任务 ==============

@app.task(bind=True, max_retries=3)
def extract_relations_from_news(
    self,
    news_items: List[Dict[str, Any]],
):
    """从新闻文本中抽取关系并存入知识图谱"""
    try:
        from src.services.relation_extractor import get_relation_extractor
        from src.repositories.neo4j_repository import get_neo4j_connection

        extractor = get_relation_extractor()
        neo4j_conn = get_neo4j_connection()

        # 抽取关系
        relations = extractor.extract_from_news_batch(news_items)

        created = 0
        failed = 0

        for rel in relations:
            try:
                source_symbol = rel.get("source_symbol")
                target_company = rel.get("target_company", "")
                rel_type = rel.get("relation_type", "unknown")

                if not source_symbol:
                    continue

                # 创建或更新关系节点
                rel_id = f"rel_{source_symbol}_{rel_type}_{hash(target_company) % 10000}"
                cypher = """
                MERGE (r:RELATION_EXTRACTED {id: $rel_id})
                SET r.type = $type, r.target_company = $target,
                    r.confidence = $confidence, r.evidence = $evidence,
                    r.source = $source, r.updated_at = $updated_at
                """
                from datetime import datetime, timezone
                params = {
                    "rel_id": rel_id,
                    "type": rel_type,
                    "target": target_company[:200],
                    "confidence": rel.get("confidence", 0.5),
                    "evidence": rel.get("evidence_text", "")[:500],
                    "source": rel.get("source", "nlp_extraction"),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
                neo4j_conn.execute_write(cypher, params)

                # 创建股票到关系的连接
                if source_symbol:
                    rel_cypher = """
                    MATCH (s:STOCK {symbol: $symbol})
                    MATCH (r:RELATION_EXTRACTED {id: $rel_id})
                    MERGE (s)-[e:HAS_RELATION {type: $rel_type}]->(r)
                    """
                    neo4j_conn.execute_write(
                        rel_cypher,
                        {"symbol": source_symbol, "rel_id": rel_id, "rel_type": rel_type}
                    )

                created += 1
            except Exception as e:
                failed += 1
                logger.warning(f"创建单个关系失败: {e}")

        return {
            'status': 'success',
            'news_processed': len(news_items),
            'relations_extracted': len(relations),
            'relations_created': created,
            'relations_failed': failed,
        }

    except Exception as exc:
        if self.request.retries < self.max_retries:
            logger.warning(f"关系抽取失败，重试 {self.request.retries + 1}/{self.max_retries}: {exc}")
            raise self.retry(exc=exc, countdown=300)
        else:
            logger.critical(f"关系抽取最终失败，已达最大重试次数 {self.max_retries}: {exc}")
            store_failed_task(self.name, (news_items,), str(exc))
            raise


@app.task
def extract_relations_batch(news_symbols: Optional[List[str]] = None):
    """批量抽取关系（从事件数据中获取新闻）"""
    try:
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j_conn = get_neo4j_connection()

        # 获取最近的新闻事件
        query = """
        MATCH (e:EVENT)-[:HAS_EVENT]-(s:STOCK)
        WHERE e.type IN ['news', 'announcement']
        RETURN e.title as title, e.content as content, s.symbol as symbol, e.publish_time as publish_time
        ORDER BY e.publish_time DESC
        LIMIT 100
        """
        results = neo4j_conn.execute_query(query)

        news_items = [
            {
                "title": row.get("title", ""),
                "content": row.get("content", ""),
                "symbol": row.get("symbol"),
                "publish_time": row.get("publish_time"),
            }
            for row in results
        ]

        if news_items:
            return extract_relations_from_news.delay(news_items)

        return {'status': 'skipped', 'reason': 'no news items found'}

    except Exception as exc:
        logger.critical(f"批量关系抽取调度失败: {exc}")
        store_failed_task("extract_relations_batch", (), str(exc))
        raise


# ============== 图分析任务 ==============

@app.task(bind=True, max_retries=3)
def compute_centrality_metrics(self):
    """计算图节点的中心性指标"""
    try:
        from src.repositories.neo4j_repository import get_neo4j_connection

        neo4j_conn = get_neo4j_connection()

        # 计算 PageRank
        pagerank_query = """
        CALL gds.pageRank.stream({
            nodeProjection: 'STOCK',
            relationshipProjection: {
                RELATED_TO: {type: 'RELATED_TO', orientation: 'UNDIRECTED'},
                COMPETITOR: {type: 'COMPETITOR', orientation: 'UNDIRECTED'}
            },
            maxIterations: 20,
            dampingFactor: 0.85
        })
        YIELD nodeId, score
        WITH gds.util.asNode(nodeId) AS stock, score
        SET stock.page_rank = score
        RETURN count(*) as updated
        """
        try:
            results = neo4j_conn.execute_write(pagerank_query)
            pagerank_count = results[0].get("updated", 0) if results else 0
        except Exception as e:
            logger.warning(f"PageRank 计算失败（GDS 可能未安装）: {e}")
            pagerank_count = 0

        # 计算度中心性
        degree_query = """
        MATCH (s:STOCK)
        WITH s, size((s)--()) as degree
        SET s.degree_centrality = degree
        RETURN count(*) as updated
        """
        results = neo4j_conn.execute_write(degree_query)
        degree_count = results[0].get("updated", 0) if results else 0

        return {
            'status': 'success',
            'pagerank_updated': pagerank_count,
            'degree_centrality_updated': degree_count,
        }

    except Exception as exc:
        if self.request.retries < self.max_retries:
            logger.warning(f"中心性计算失败，重试 {self.request.retries + 1}/{self.max_retries}: {exc}")
            raise self.retry(exc=exc, countdown=300)
        else:
            logger.critical(f"中心性计算最终失败，已达最大重试次数 {self.max_retries}: {exc}")
            store_failed_task(self.name, (), str(exc))
            raise


@app.task
def run_kg_pipeline():
    """运行完整的知识图谱处理流水线"""
    # 1. 采集事件数据
    collect_events.delay()

    # 2. 采集宏观数据
    collect_macro.delay()

    # 3. 抽取关系
    extract_relations_batch.delay()

    # 4. 生成嵌入
    generate_all_embeddings()

    # 5. 计算中心性
    compute_centrality_metrics.delay()

    return {'status': 'pipeline_dispatched'}
