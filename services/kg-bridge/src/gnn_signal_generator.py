"""
GNN 信号生成器

使用训练好的 GAT 模型生成股票信号
"""
import logging
from typing import Dict, Any, List, Optional

import numpy as np
import torch

from src.gnn_model import SIGNAL_LABELS, SIGNAL_LABEL_TO_ID, create_model
from src.config import settings

logger = logging.getLogger(__name__)


class GNNSignalGenerator:
    """GNN 信号生成器"""

    def __init__(
        self,
        neo4j_connection,
        model_dir: str = None,
    ):
        """
        初始化信号生成器

        Args:
            neo4j_connection: Neo4j 连接实例
            model_dir: 模型目录
        """
        self.neo4j = neo4j_connection
        self.model_dir = model_dir or settings.GNN_MODEL_DIR
        self.model = None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        # 确保 torch 可用
        if not torch.cuda.is_available():
            logger.warning("CUDA 不可用，将使用 CPU 进行 GNN 推理")

    def load_model(self, model_name: Optional[str] = None) -> bool:
        """加载模型"""
        import os
        import json

        if model_name is None:
            # 查找最新模型
            if not os.path.exists(self.model_dir):
                logger.warning(f"模型目录不存在: {self.model_dir}")
                return False

            models = sorted(
                [f for f in os.listdir(self.model_dir) if f.endswith(".pt")],
                reverse=True,
            )
            if not models:
                logger.warning("未找到模型文件")
                return False
            model_name = models[0].replace(".pt", "")

        path = os.path.join(self.model_dir, f"{model_name}.pt")
        if not os.path.exists(path):
            logger.error(f"模型文件不存在: {path}")
            return False

        checkpoint = torch.load(path, map_location=self.device)
        config = checkpoint["model_config"]

        self.model = create_model(
            num_features=config["num_features"],
            hidden_dim=config["hidden_dim"],
            num_heads=config["num_heads"],
            num_layers=config["num_layers"],
            dropout=config["dropout"],
        ).to(self.device)

        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()

        logger.info(f"GNN 模型已加载: {model_name}")
        return True

    def generate_signals(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """
        生成股票信号

        Args:
            symbol: 可选，单个股票代码

        Returns:
            信号结果
        """
        if self.model is None:
            self.load_model()

        # 获取股票特征
        features, edge_index, symbols = self._load_features(symbol)

        if features is None or len(features) == 0:
            raise RuntimeError(f"无法获取股票特征数据: symbol={symbol}")

        # 预测
        with torch.no_grad():
            features_tensor = torch.FloatTensor(features).to(self.device)
            logits = self.model(features_tensor, edge_index)
            probs = torch.softmax(logits, dim=-1)
            predictions = torch.argmax(probs, dim=-1).cpu().numpy()
            probs_np = probs.cpu().numpy()

        # 构建结果
        results = {}
        for i, sym in enumerate(symbols):
            label_id = predictions[i]
            label = SIGNAL_LABELS.get(label_id, "HOLD")
            prob = probs_np[i]

            results[sym] = {
                "signal": label,
                "score": float(prob[label_id]),
                "probabilities": {
                    "SELL": float(prob[0]),
                    "HOLD": float(prob[1]),
                    "BUY": float(prob[2]),
                },
            }

        if symbol:
            if symbol in results:
                return {
                    "success": True,
                    "symbol": symbol,
                    "signal": results[symbol]["signal"],
                    "score": results[symbol]["score"],
                    "probabilities": results[symbol]["probabilities"],
                    "model_source": "gnn_gat",
                }
            else:
                raise ValueError(f"未找到股票 {symbol} 的信号")

        return {
            "success": True,
            "num_signals": len(results),
            "signals": results,
            "model_source": "gnn_gat",
        }

    def _load_features(
        self,
        symbol: Optional[str],
    ):
        """加载股票特征"""
        if not self.neo4j or not self.neo4j.driver:
            return None, None, None

        if symbol:
            query = """
            MATCH (s:STOCK {symbol: $symbol})
            RETURN
                s.symbol as symbol,
                s.market_cap as market_cap,
                s.pe_ratio as pe_ratio,
                s.pb_ratio as pb_ratio,
                s.ps_ratio as ps_ratio,
                s.dividend_yield as dividend_yield,
                s.retention_rate_5d as retention_5d,
                s.retention_rate_20d as retention_20d,
                s.volatility_20d as volatility,
                s.beta as beta
            """
            results = self.neo4j.execute_query(query, parameters={"symbol": symbol})
        else:
            query = """
            MATCH (s:STOCK)
            RETURN
                s.symbol as symbol,
                s.market_cap as market_cap,
                s.pe_ratio as pe_ratio,
                s.pb_ratio as pb_ratio,
                s.ps_ratio as ps_ratio,
                s.dividend_yield as dividend_yield,
                s.retention_rate_5d as retention_5d,
                s.retention_rate_20d as retention_20d,
                s.volatility_20d as volatility,
                s.beta as beta
            LIMIT 100
            """
            results = self.neo4j.execute_query(query)

        symbols = []
        features = []

        for row in results:
            sym = row.get("symbol")
            if not sym:
                continue

            symbols.append(sym)

            feature = [
                np.log1p(row.get("market_cap") or 0),
                row.get("pe_ratio") or 0,
                row.get("pb_ratio") or 0,
                row.get("ps_ratio") or 0,
                row.get("dividend_yield") or 0,
                row.get("retention_5d") or 0,
                row.get("retention_20d") or 0,
                row.get("volatility") or 0,
                row.get("beta") or 0,
            ]
            features.append(feature)

        features_np = np.array(features, dtype=np.float32)

        # 归一化
        mean = np.mean(features_np, axis=0)
        std = np.std(features_np, axis=0)
        std[std == 0] = 1
        features_np = (features_np - mean) / std

        # 构建简化的边索引
        num_nodes = len(symbols)
        edges = []
        for i in range(num_nodes):
            for j in range(i + 1, min(i + 5, num_nodes)):
                edges.append([i, j])
                edges.append([j, i])

        edge_index = torch.tensor(edges, dtype=torch.long).T.to(self.device)

        return features_np, edge_index, symbols

    def get_embedding(
        self,
        symbol: str,
    ) -> np.ndarray:
        """获取股票的 GNN 嵌入"""
        if self.model is None:
            self.load_model()

        features, edge_index, symbols = self._load_features(symbol)
        if features is None:
            raise RuntimeError(f"无法获取股票 {symbol} 的特征数据")

        idx = symbols.index(symbol) if symbol in symbols else None
        if idx is None:
            raise ValueError(f"股票 {symbol} 不在特征数据中")

        with torch.no_grad():
            features_tensor = torch.FloatTensor(features).to(self.device)
            # 获取隐藏层表示
            x = self.model.input_layer(features_tensor)
            for gat in self.model.gat_layers[:-1]:
                x = gat(x, edge_index)

        return x[idx].cpu().numpy()


# 工厂函数
def get_gnn_signal_generator(neo4j_connection, **kwargs) -> GNNSignalGenerator:
    """获取 GNN 信号生成器实例"""
    return GNNSignalGenerator(neo4j_connection, **kwargs)
