"""
Neo4j 连接管理

提供 Neo4j 数据库连接的单例管理
"""
import logging
from typing import Optional

from neo4j import GraphDatabase, basic_auth
from neo4j.exceptions import ServiceUnavailable

from src.config import settings

logger = logging.getLogger(__name__)


class Neo4jConnection:
    """Neo4j 连接管理（单例模式）"""

    _instance: Optional["Neo4jConnection"] = None

    def __new__(cls) -> "Neo4jConnection":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        self._driver = None
        self._last_error: Optional[Exception] = None

    def connect(self) -> bool:
        """建立 Neo4j 连接"""
        if self._driver is not None:
            return True

        try:
            self._driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=basic_auth(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
                max_connection_pool_size=50,
            )
            # 验证连接
            self._driver.verify_connectivity()
            logger.info(f"Neo4j 连接成功: {settings.NEO4J_URI}")
            return True

        except ServiceUnavailable as e:
            self._last_error = e
            logger.error(f"无法连接到 Neo4j: {e}")
            return False
        except Exception as e:
            self._last_error = e
            logger.error(f"Neo4j 连接失败: {e}")
            return False

    def disconnect(self):
        """关闭 Neo4j 连接"""
        if self._driver:
            self._driver.close()
            self._driver = None
            logger.info("Neo4j 连接已关闭")

    @property
    def driver(self):
        """获取驱动实例"""
        return self._driver

    def execute_query(self, query: str, parameters: Optional[dict] = None) -> list:
        """执行查询"""
        if not self.connect():
            raise RuntimeError(f"Neo4j 未连接: {self._last_error}")

        try:
            with self._driver.session(database=settings.NEO4J_DATABASE) as session:
                result = session.run(query, parameters or {})
                return list(result)
        except Exception as e:
            logger.error(f"Neo4j 查询失败: {e}\nQuery: {query}")
            raise

    def execute_write(self, query: str, parameters: Optional[dict] = None) -> list:
        """执行写操作"""
        if not self.connect():
            raise RuntimeError(f"Neo4j 未连接: {self._last_error}")

        try:
            with self._driver.session(database=settings.NEO4J_DATABASE) as session:
                result = session.write_transaction(
                    lambda tx: tx.run(query, parameters or {})
                )
                return list(result)
        except Exception as e:
            logger.error(f"Neo4j 写操作失败: {e}\nQuery: {query}")
            raise


# 全局连接实例
_connection: Optional[Neo4jConnection] = None


def get_neo4j_connection() -> Neo4jConnection:
    """获取 Neo4j 连接实例"""
    global _connection

    if _connection is None:
        _connection = Neo4jConnection()

    return _connection
