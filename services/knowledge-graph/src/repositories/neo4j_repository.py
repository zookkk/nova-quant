"""
Neo4j 数据库连接管理
"""
from neo4j import GraphDatabase, Session, Transaction
from neo4j.exceptions import ServiceUnavailable, AuthError
from typing import Optional, Any, Dict, List
import logging
import threading

from src.config import settings

logger = logging.getLogger(__name__)


class Neo4jConnection:
    """Neo4j 连接管理器（线程安全的单例模式）"""

    _instance: Optional['Neo4jConnection'] = None
    _lock = threading.Lock()
    _driver: Optional[Any] = None
    _last_error: Optional[Exception] = None

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def connect(self) -> bool:
        """建立 Neo4j 连接"""
        if self._driver is not None:
            return True

        try:
            self._driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
                max_connection_pool_size=50
            )
            # 验证连接
            self._driver.verify_connectivity()
            logger.info(f"成功连接到 Neo4j: {settings.NEO4J_URI}")
            self._last_error = None
            return True
        except ServiceUnavailable as e:
            self._last_error = e
            logger.error(f"无法连接到 Neo4j: {e}")
            return False
        except AuthError as e:
            self._last_error = e
            logger.error(f"Neo4j 认证失败: {e}")
            return False

    def disconnect(self):
        """关闭 Neo4j 连接"""
        if self._driver:
            self._driver.close()
            self._driver = None
            logger.info("Neo4j 连接已关闭")

    @property
    def driver(self) -> Optional[Any]:
        """获取驱动实例"""
        return self._driver

    @property
    def last_error(self) -> Optional[Exception]:
        """获取最近一次连接错误"""
        return self._last_error

    def get_session(self, database: Optional[str] = None) -> Session:
        """获取数据库会话"""
        if not self._driver:
            if not self.connect():
                raise RuntimeError(f"Neo4j 连接失败: {self._last_error}")
        return self._driver.session(
            database=database or settings.NEO4J_DATABASE
        )

    def execute_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """执行 Cypher 查询"""
        if not self._driver:
            if not self.connect():
                raise RuntimeError(f"Neo4j 未连接: {self._last_error}")

        results = []
        try:
            with self.get_session(database) as session:
                result = session.run(query, parameters or {})
                results = [record.data() for record in result]
        except Exception as e:
            logger.error(f"Cypher 查询执行失败: {query[:100]}... 错误: {e}")
            raise

        return results

    def execute_write(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None
    ) -> Any:
        """执行写操作"""
        if not self._driver:
            if not self.connect():
                raise RuntimeError(f"Neo4j 未连接: {self._last_error}")

        try:
            with self.get_session(database) as session:
                result = session.write_transaction(
                    self._run_transaction, query, parameters
                )
                return result
        except Exception as e:
            logger.error(f"Cypher 写操作失败: {query[:100]}... 错误: {e}")
            raise

    @staticmethod
    def _run_transaction(
        tx: Transaction,
        query: str,
        parameters: Optional[Dict[str, Any]]
    ) -> Any:
        """事务执行"""
        result = tx.run(query, parameters or {})
        return result.consume()

    def __enter__(self):
        """上下文管理器入口"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.disconnect()
        return False


# 全局连接实例
neo4j_conn = Neo4jConnection()


def get_neo4j_connection() -> Neo4jConnection:
    """获取 Neo4j 连接实例"""
    return neo4j_conn
