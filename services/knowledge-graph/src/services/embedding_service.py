"""
嵌入向量服务

使用 sentence-transformers 生成节点和关系的向量嵌入，
支持语义相似度计算和向量检索。
"""
from typing import List, Dict, Any, Optional, Union
import logging
import numpy as np

logger = logging.getLogger(__name__)


class EmbeddingService:
    """嵌入向量服务"""

    def __init__(
        self,
        model_name: str = "BAAI/bge-m3",
        device: str = "cpu",
        cache_dir: Optional[str] = None,
    ):
        """
        初始化嵌入服务

        Args:
            model_name: 模型名称
            device: 计算设备 (cpu/cuda)
            cache_dir: 模型缓存目录
        """
        self.model_name = model_name
        self.device = device
        self.cache_dir = cache_dir
        self._model = None
        self._dimension = 768  # bge-m3 默认维度

    @property
    def model(self):
        """延迟加载模型"""
        if self._model is None:
            self._load_model()
        return self._model

    def _load_model(self):
        """加载嵌入模型"""
        try:
            from sentence_transformers import SentenceTransformer

            logger.info(f"正在加载嵌入模型: {self.model_name}")
            self._model = SentenceTransformer(
                self.model_name,
                device=self.device,
                cache_folder=self.cache_dir,
            )
            self._dimension = self._model.get_sentence_embedding_dimension()
            logger.info(f"嵌入模型加载完成: {self.model_name}, 维度: {self._dimension}")

        except ImportError:
            logger.warning("sentence-transformers 未安装，使用模拟嵌入服务")
            self._model = None
        except Exception as e:
            logger.error(f"加载嵌入模型失败: {e}")
            self._model = None

    def embed_text(
        self,
        text: str,
        normalize: bool = True,
    ) -> Optional[np.ndarray]:
        """
        生成文本嵌入向量

        Args:
            text: 输入文本
            normalize: 是否归一化

        Returns:
            嵌入向量
        """
        if self._model is None:
            return self._mock_embedding(text)

        try:
            embedding = self._model.encode(
                text,
                convert_to_numpy=True,
                normalize_embeddings=normalize,
            )
            return embedding

        except Exception as e:
            logger.error(f"生成嵌入向量失败: {e}")
            return self._mock_embedding(text)

    def embed_texts(
        self,
        texts: List[str],
        normalize: bool = True,
        batch_size: int = 32,
    ) -> Optional[np.ndarray]:
        """
        批量生成文本嵌入向量

        Args:
            texts: 输入文本列表
            normalize: 是否归一化
            batch_size: 批次大小

        Returns:
            嵌入向量数组
        """
        if self._model is None:
            return np.array([self._mock_embedding(t) for t in texts])

        try:
            embeddings = self._model.encode(
                texts,
                convert_to_numpy=True,
                normalize_embeddings=normalize,
                batch_size=batch_size,
                show_progress_bar=len(texts) > 100,
            )
            return embeddings

        except Exception as e:
            logger.error(f"批量生成嵌入向量失败: {e}")
            return np.array([self._mock_embedding(t) for t in texts])

    def _mock_embedding(self, text: str) -> np.ndarray:
        """模拟嵌入向量（用于模型不可用时）"""
        # 使用简单的哈希生成确定性随机向量
        hash_val = hash(text) % (2 ** 32)
        rng = np.random.RandomState(hash_val)
        embedding = rng.randn(self._dimension).astype(np.float32)
        # 归一化
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm
        return embedding

    def compute_similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray,
    ) -> float:
        """
        计算两个嵌入向量的余弦相似度

        Args:
            embedding1: 嵌入向量1
            embedding2: 嵌入向量2

        Returns:
            余弦相似度
        """
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return float(np.dot(embedding1, embedding2) / (norm1 * norm2))

    def find_similar(
        self,
        query_embedding: np.ndarray,
        candidate_embeddings: np.ndarray,
        top_k: int = 10,
    ) -> List[Tuple[int, float]]:
        """
        查找最相似的候选向量

        Args:
            query_embedding: 查询向量
            candidate_embeddings: 候选向量数组
            top_k: 返回数量

        Returns:
            (索引, 相似度) 列表
        """
        # 计算所有余弦相似度
        norms = np.linalg.norm(candidate_embeddings, axis=1)
        norms[norms == 0] = 1e-10  # 避免除零

        similarities = np.dot(candidate_embeddings, query_embedding) / norms

        # 获取 top-k
        top_indices = np.argsort(similarities)[::-1][:top_k]
        top_similarities = similarities[top_indices]

        return list(zip(top_indices.tolist(), top_similarities.tolist()))

    def generate_node_embedding_text(
        self,
        node_type: str,
        node_data: Dict[str, Any],
    ) -> str:
        """
        为图节点生成嵌入文本

        Args:
            node_type: 节点类型
            node_data: 节点数据

        Returns:
            用于生成嵌入的文本
        """
        if node_type == "STOCK":
            parts = [
                f"股票: {node_data.get('name', '')}",
                f"代码: {node_data.get('symbol', '')}",
                f"行业: {node_data.get('industry', '')}",
                f"市值: {node_data.get('market_cap', '')}",
            ]
            return "。".join(filter(None, parts))

        elif node_type == "INDUSTRY":
            parts = [
                f"行业: {node_data.get('name', '')}",
                f"代码: {node_data.get('code', '')}",
                f"股票数量: {node_data.get('stock_count', '')}",
            ]
            return "。".join(filter(None, parts))

        elif node_type == "EVENT":
            parts = [
                f"事件: {node_data.get('title', '')}",
                f"类型: {node_data.get('type', '')}",
                f"内容: {node_data.get('content', '')}",
                f"时间: {node_data.get('publish_time', '')}",
            ]
            return "。".join(filter(None, parts))

        elif node_type == "MACRO":
            parts = [
                f"宏观指标: {node_data.get('category', '')}",
                f"指标: {node_data.get('title', '')}",
                f"值: {node_data.get('value', '')}",
                f"时间: {node_data.get('publish_time', '')}",
            ]
            return "。".join(filter(None, parts))

        else:
            return str(node_data)

    @property
    def dimension(self) -> int:
        """获取嵌入维度"""
        return self._dimension


# 全局嵌入服务实例
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service(
    model_name: str = "BAAI/bge-m3",
    device: str = "cpu",
    cache_dir: Optional[str] = None,
) -> EmbeddingService:
    """获取嵌入服务实例"""
    global _embedding_service

    if _embedding_service is None:
        _embedding_service = EmbeddingService(
            model_name=model_name,
            device=device,
            cache_dir=cache_dir,
        )

    return _embedding_service
