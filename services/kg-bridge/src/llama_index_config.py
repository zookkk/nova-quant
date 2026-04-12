"""
LlamaIndex 配置模块

配置 LlamaIndex 与 Neo4j GraphStore 的集成，
支持 Graph RAG 混合检索。
"""
import logging
from typing import Optional, List, Dict, Any

from src.config import settings

logger = logging.getLogger(__name__)


class LlamaIndexConfig:
    """LlamaIndex 配置管理"""

    def __init__(self):
        """初始化 LlamaIndex 配置"""
        # 确保 LlamaIndex 核心可用
        try:
            from llama_index.core import Settings
            from llama_index.core.llms import LLM
            from llama_index.core.embeddings import BaseEmbedding
            self._core_available = True
        except ImportError as e:
            raise ImportError(
                "LlamaIndex 是必需依赖，请安装: pip install llama-index>=0.10.0. "
                f"原始错误: {e}"
            )

        # 确保 Anthropic LLM 集成可用
        try:
            from llama_index.llms.anthropic import Anthropic
            self._anthropic_available = True
        except ImportError as e:
            raise ImportError(
                "LlamaIndex Anthropic 集成是必需依赖，请安装: pip install llama-index-llms-anthropic>=0.1.0. "
                f"原始错误: {e}"
            )

        # 确保 HuggingFace 嵌入可用
        try:
            from llama_index.embeddings.huggingface import HuggingFaceEmbedding
            self._hf_embedding_available = True
        except ImportError as e:
            raise ImportError(
                "LlamaIndex HuggingFace 嵌入是必需依赖，请安装: pip install llama-index-embeddings-huggingface>=0.2.0. "
                f"原始错误: {e}"
            )

        # 确保 Neo4j GraphStore 可用
        try:
            from llama_index.graph_stores.neo4j import Neo4jGraphStore
            self._neo4j_graph_store_available = True
        except ImportError as e:
            raise ImportError(
                "LlamaIndex Neo4j GraphStore 是必需依赖，请安装: pip install llama-index-graph-stores-neo4j>=0.2.0. "
                f"原始错误: {e}"
            )

        self._llm = None
        self._embedding_model = None
        self._graph_store = None
        self._storage_context = None
        self._index = None

    @property
    def llm(self):
        """获取 LLM 实例"""
        if self._llm is None:
            from llama_index.llms.anthropic import Anthropic
            import os

            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise EnvironmentError(
                    "ANTHROPIC_API_KEY 环境变量必须设置才能使用 LlamaIndex Graph RAG"
                )

            self._llm = Anthropic(
                model="claude-3-sonnet-20240229",
                api_key=api_key,
            )
            logger.info("Anthropic LLM 已初始化")
        return self._llm

    @property
    def embedding_model(self):
        """获取嵌入模型实例"""
        if self._embedding_model is None:
            from llama_index.embeddings.huggingface import HuggingFaceEmbedding

            self._embedding_model = HuggingFaceEmbedding(
                model_name=settings.EMBEDDING_MODEL,
                cache_folder=settings.LLAMA_INDEX_CACHE_DIR,
            )
            logger.info(f"HuggingFace 嵌入模型已初始化: {settings.EMBEDDING_MODEL}")
        return self._embedding_model

    def init_graph_store(self, neo4j_url: str = None, username: str = None, password: str = None):
        """初始化图存储"""
        from llama_index.graph_stores.neo4j import Neo4jGraphStore

        neo4j_url = neo4j_url or settings.NEO4J_URI
        username = username or settings.NEO4J_USER
        password = password or settings.NEO4J_PASSWORD

        self._graph_store = Neo4jGraphStore(
            username=username,
            password=password,
            url=neo4j_url,
            database=settings.NEO4J_DATABASE or "neo4j",
        )
        logger.info(f"Neo4j GraphStore 初始化成功: {neo4j_url}")

    @property
    def graph_store(self):
        """获取图存储实例"""
        if self._graph_store is None:
            self.init_graph_store()
        return self._graph_store

    @property
    def storage_context(self):
        """获取存储上下文实例"""
        if self._storage_context is None:
            from llama_index.core import StorageContext

            self._storage_context = StorageContext.from_defaults(
                graph_store=self.graph_store
            )
        return self._storage_context

    def create_index(
        self,
        nodes: Optional[list] = None,
    ):
        """创建知识图谱索引"""
        from llama_index.core import KnowledgeGraphIndex

        if nodes is None:
            # 从 Neo4j 加载现有图谱数据
            nodes = self._load_nodes_from_neo4j()

        self._index = KnowledgeGraphIndex.from_documents(
            documents=nodes or [],
            storage_context=self.storage_context,
            max_triplets_per_chunk=10,
            include_embeddings=True,
        )

        logger.info("KnowledgeGraphIndex 创建成功")
        return self._index

    def _load_nodes_from_neo4j(self) -> List[Any]:
        """从 Neo4j 加载节点数据"""
        # 通过 Cypher 查询获取图谱中的所有节点
        # 转换为 LlamaIndex 文档格式
        from llama_index.core import Document

        documents = []

        # 加载股票节点
        try:
            from src.repositories.neo4j_repository import get_neo4j_connection
            neo4j = get_neo4j_connection()
            if neo4j.driver:
                results = neo4j.execute_query("""
                MATCH (n)
                RETURN labels(n)[0] as label, n
                LIMIT 1000
                """)
                for row in results:
                    node = row["n"]
                    label = row["label"]
                    text = self._node_to_text(label, node)
                    documents.append(Document(text=text, metadata={"label": label}))
        except Exception as e:
            logger.warning(f"从 Neo4j 加载节点失败: {e}")

        return documents

    def _node_to_text(self, label: str, node: Dict[str, Any]) -> str:
        """将图谱节点转换为文本"""
        parts = [f"[{label}]"]
        for key, value in node.items():
            if key not in ("labels", "id"):
                parts.append(f"{key}: {value}")
        return " | ".join(parts)

    def get_query_engine(self):
        """获取查询引擎"""
        if self._index is None:
            self.create_index()

        query_engine = self._index.as_query_engine(
            llm=self.llm,
            include_text=True,
            response_mode="tree_summar",
        )
        return query_engine

    def query(self, query_str: str) -> str:
        """执行 Graph RAG 查询"""
        engine = self.get_query_engine()
        response = engine.query(query_str)
        return str(response)


# 全局配置实例
_llama_index_config: Optional[LlamaIndexConfig] = None


def get_llama_index_config() -> LlamaIndexConfig:
    """获取 LlamaIndex 配置实例"""
    global _llama_index_config
    if _llama_index_config is None:
        _llama_index_config = LlamaIndexConfig()
    return _llama_index_config
