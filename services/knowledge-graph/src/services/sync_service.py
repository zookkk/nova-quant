"""
MySQL 到 Neo4j 数据同步服务
负责将 MySQL 中的股票、行业等基础数据同步到图数据库
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import logging

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from src.config import settings
from src.repositories.neo4j_repository import get_neo4j_connection
from src.services.event_collector import get_event_collector
from src.services.macro_collector import get_macro_collector

logger = logging.getLogger(__name__)


def _utc_now() -> str:
    """获取当前 UTC 时间的 ISO 格式字符串"""
    return datetime.now(timezone.utc).isoformat()


class MySQLSyncService:
    """MySQL 数据同步服务"""

    def __init__(self):
        self.mysql_engine = create_engine(settings.DATABASE_URL.replace("mysql+aiomysql", "mysql+pymysql"))
        self.SessionLocal = sessionmaker(bind=self.mysql_engine)
        self.neo4j_conn = get_neo4j_connection()

    def close(self):
        """释放数据库连接池资源"""
        if self.mysql_engine:
            self.mysql_engine.dispose()

    # ============== 股票数据同步 ==============

    def sync_stocks(self) -> Dict[str, Any]:
        """同步股票数据到 Neo4j"""
        logger.info("开始同步股票数据...")

        query = """
        SELECT
            symbol, name, exchange, market_cap,
            list_date, industry, outstanding_shares
        FROM market_data.stocks
        """

        stats = {"created": 0, "updated": 0, "failed": 0}

        with self.mysql_engine.connect() as conn:
            result = conn.execute(text(query))
            stocks = result.fetchall()

        for row in stocks:
            try:
                stock_data = {
                    "symbol": row.symbol,
                    "name": row.name,
                    "exchange": row.exchange,
                    "market_cap": float(row.market_cap) if row.market_cap else None,
                    "list_date": row.list_date.isoformat() if row.list_date else None,
                    "industry": row.industry,
                    "outstanding_shares": float(row.outstanding_shares) if row.outstanding_shares else None,
                    "updated_at": _utc_now()
                }

                cypher = """
                MERGE (s:STOCK {symbol: $symbol})
                SET s.name = $name,
                    s.exchange = $exchange,
                    s.market_cap = $market_cap,
                    s.list_date = $list_date,
                    s.industry = $industry,
                    s.outstanding_shares = $outstanding_shares,
                    s.updated_at = $updated_at
                """

                self.neo4j_conn.execute_write(cypher, stock_data)
                stats["created"] += 1

            except Exception as e:
                logger.error(f"同步股票 {row.symbol} 失败: {e}")
                stats["failed"] += 1

        logger.info(f"股票数据同步完成: {stats}")
        return stats

    # ============== 行业数据同步 ==============

    def sync_industries(self) -> Dict[str, Any]:
        """同步行业数据到 Neo4j"""
        logger.info("开始同步行业数据...")

        # 从 stocks 表提取行业信息
        query = """
        SELECT DISTINCT
            industry as name
        FROM market_data.stocks
        WHERE industry IS NOT NULL AND industry != ''
        """

        stats = {"created": 0, "updated": 0, "failed": 0}

        with self.mysql_engine.connect() as conn:
            result = conn.execute(text(query))
            industries = result.fetchall()

        for idx, row in enumerate(industries):
            try:
                industry_data = {
                    "code": f"IND_{idx:04d}",
                    "name": row.name,
                    "level": 1,
                    "updated_at": _utc_now()
                }

                cypher = """
                MERGE (i:INDUSTRY {code: $code})
                SET i.name = $name,
                    i.level = $level,
                    i.updated_at = $updated_at
                """

                self.neo4j_conn.execute_write(cypher, industry_data)
                stats["created"] += 1

            except Exception as e:
                logger.error(f"同步行业 {row.name} 失败: {e}")
                stats["failed"] += 1

        logger.info(f"行业数据同步完成: {stats}")
        return stats

    # ============== 建立股票-行业关系 ==============

    def sync_stock_industry_relations(self) -> Dict[str, Any]:
        """同步股票-行业关系"""
        logger.info("开始同步股票-行业关系...")

        query = """
        SELECT symbol, industry
        FROM market_data.stocks
        WHERE industry IS NOT NULL AND industry != ''
        """

        stats = {"created": 0, "failed": 0}

        with self.mysql_engine.connect() as conn:
            result = conn.execute(text(query))
            rows = result.fetchall()

        for row in rows:
            try:
                # 创建关系（假设行业名称匹配）
                cypher = """
                MATCH (s:STOCK {symbol: $symbol})
                MATCH (i:INDUSTRY {name: $industry})
                MERGE (s)-[r:BELONGS_TO]->(i)
                SET r.weight = 1.0,
                    r.active = true
                """

                self.neo4j_conn.execute_write(
                    cypher,
                    {"symbol": row.symbol, "industry": row.industry}
                )
                stats["created"] += 1

            except Exception as e:
                logger.debug(f"创建关系失败 {row.symbol} -> {row.industry}: {e}")
                stats["failed"] += 1

        logger.info(f"股票-行业关系同步完成: {stats}")
        return stats

    # ============== 全量同步 ==============

    def full_sync(self) -> Dict[str, Any]:
        """执行全量数据同步"""
        logger.info("开始全量数据同步...")

        results = {
            "stocks": self.sync_stocks(),
            "industries": self.sync_industries(),
            "relations": self.sync_stock_industry_relations(),
            "events": self.sync_events(),
            "macro": self.sync_macro()
        }

        logger.info("全量数据同步完成")
        return results

    # ============== 事件数据同步 ==============

    def sync_events(self) -> Dict[str, Any]:
        """同步事件数据到 Neo4j"""
        logger.info("开始同步事件数据...")

        collector = get_event_collector()
        events = collector.collect_all_events()

        stats = {"created": 0, "failed": 0}

        for event in events:
            try:
                event_id = f"evt_{datetime.now(timezone.utc).timestamp()}_{event.get('title', '')[:20]}"

                cypher = """
                MERGE (e:EVENT {id: $event_id})
                SET e.type = $type,
                    e.title = $title,
                    e.content = $content,
                    e.publish_time = $publish_time,
                    e.source = $source,
                    e.sentiment_score = $sentiment_score,
                    e.updated_at = $updated_at
                """

                params = {
                    "event_id": event_id,
                    "type": event.get("type", "news"),
                    "title": event.get("title", ""),
                    "content": event.get("content", ""),
                    "publish_time": event.get("publish_time", datetime.now(timezone.utc).isoformat()),
                    "source": event.get("source", "unknown"),
                    "sentiment_score": event.get("sentiment_score", 0.0),
                    "updated_at": _utc_now()
                }

                self.neo4j_conn.execute_write(cypher, params)

                # 如果事件关联特定股票，创建关系
                symbol = event.get("symbol")
                if symbol:
                    rel_cypher = """
                    MATCH (s:STOCK {symbol: $symbol})
                    MATCH (e:EVENT {id: $event_id})
                    MERGE (s)-[r:HAS_EVENT]->(e)
                    SET r.sentiment = $sentiment_score,
                        r.impact = 1.0
                    """
                    self.neo4j_conn.execute_write(
                        rel_cypher,
                        {"symbol": symbol, "event_id": event_id, "sentiment_score": event.get("sentiment_score", 0.0)}
                    )

                stats["created"] += 1

            except Exception as e:
                logger.warning(f"同步事件失败 {event.get('title', 'N/A')}: {e}")
                stats["failed"] += 1

        logger.info(f"事件数据同步完成: {stats}")
        return stats

    # ============== 宏观数据同步 ==============

    def sync_macro(self) -> Dict[str, Any]:
        """同步宏观数据到 Neo4j"""
        logger.info("开始同步宏观数据...")

        collector = get_macro_collector()
        macro_data = collector.collect_all_macro()

        stats = {"created": 0, "failed": 0}

        for data in macro_data:
            try:
                macro_id = f"macro_{data.get('category', '')}_{data.get('publish_time', '')}"

                cypher = """
                MERGE (m:MACRO {id: $macro_id})
                SET m.category = $category,
                    m.title = $title,
                    m.content = $content,
                    m.value = $value,
                    m.unit = $unit,
                    m.frequency = $frequency,
                    m.impact_level = $impact_level,
                    m.publish_time = $publish_time,
                    m.source = $source,
                    m.updated_at = $updated_at
                """

                params = {
                    "macro_id": macro_id,
                    "category": data.get("category", "unknown"),
                    "title": data.get("title", ""),
                    "content": data.get("content", ""),
                    "value": data.get("value"),
                    "unit": data.get("unit", ""),
                    "frequency": data.get("frequency", "monthly"),
                    "impact_level": data.get("impact_level", "medium"),
                    "publish_time": data.get("publish_time", datetime.now(timezone.utc).isoformat()),
                    "source": data.get("source", "unknown"),
                    "updated_at": _utc_now()
                }

                self.neo4j_conn.execute_write(cypher, params)
                stats["created"] += 1

            except Exception as e:
                logger.warning(f"同步宏观数据失败 {data.get('title', 'N/A')}: {e}")
                stats["failed"] += 1

        logger.info(f"宏观数据同步完成: {stats}")
        return stats

    # ============== 创建索引 ==============

    def create_indexes(self):
        """创建 Neo4j 索引以优化查询性能"""
        logger.info("创建 Neo4j 索引...")

        indexes = [
            # 股票索引
            "CREATE INDEX stock_symbol_idx IF NOT EXISTS FOR (s:STOCK) ON (s.symbol)",
            "CREATE INDEX stock_name_idx IF NOT EXISTS FOR (s:STOCK) ON (s.name)",
            # 行业索引
            "CREATE INDEX industry_code_idx IF NOT EXISTS FOR (i:INDUSTRY) ON (i.code)",
            "CREATE INDEX industry_name_idx IF NOT EXISTS FOR (i:INDUSTRY) ON (i.name)",
            # 事件索引
            "CREATE INDEX event_type_idx IF NOT EXISTS FOR (e:EVENT) ON (e.type)",
            "CREATE INDEX event_publish_time_idx IF NOT EXISTS FOR (e:EVENT) ON (e.publish_time)",
        ]

        for index_cypher in indexes:
            try:
                self.neo4j_conn.execute_write(index_cypher)
                logger.info(f"索引创建成功: {index_cypher}")
            except Exception as e:
                logger.warning(f"索引创建失败: {index_cypher}, 错误: {e}")

        # 创建全文索引
        try:
            self.neo4j_conn.execute_write("""
            CREATE FULLTEXT INDEX node_fulltext IF NOT EXISTS
            FOR (n:STOCK|INDUSTRY|CONCEPT|INDEX|EVENT|MACRO)
            ON EACH [n.name, n.title, n.content]
            """)
            logger.info("全文索引创建成功")
        except Exception as e:
            logger.warning(f"全文索引创建失败: {e}")


# 全局服务实例
mysql_sync_service = MySQLSyncService()


def get_mysql_sync_service() -> MySQLSyncService:
    """获取 MySQL 同步服务实例"""
    return mysql_sync_service
