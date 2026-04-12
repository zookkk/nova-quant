"""
GNN 训练器

负责 GAT 模型的训练、评估和保存
"""
import json
import logging
import os
from datetime import datetime
from typing import Dict, Any, Optional, Tuple

import numpy as np
import torch
from torch import nn, optim
from torch.optim.lr_scheduler import ReduceLROnPlateau

from src.gnn_model import create_model, SIGNAL_LABELS
from src.graph_dataset import GraphDataset

logger = logging.getLogger(__name__)


class GNNTrainer:
    """GNN 训练器"""

    def __init__(
        self,
        neo4j_connection,
        model_dir: str = "/tmp/gnn_models",
        hidden_dim: int = 128,
        num_heads: int = 4,
        num_layers: int = 3,
        dropout: float = 0.3,
        learning_rate: float = 0.001,
        batch_size: int = 64,
        epochs: int = 50,
    ):
        """
        初始化训练器

        Args:
            neo4j_connection: Neo4j 连接实例
            model_dir: 模型保存目录
            hidden_dim: 隐藏层维度
            num_heads: 注意力头数
            num_layers: GAT 层数
            dropout: Dropout 比率
            learning_rate: 学习率
            batch_size: 批次大小
            epochs: 训练轮次
        """
        self.neo4j = neo4j_connection
        self.model_dir = model_dir
        self.hidden_dim = hidden_dim
        self.num_heads = num_heads
        self.num_layers = num_layers
        self.dropout = dropout
        self.learning_rate = learning_rate
        self.batch_size = batch_size
        self.epochs = epochs

        # 设备
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"使用设备: {self.device}")

        # 模型、数据加载器、优化器
        self.model = None
        self.dataset = None
        self.optimizer = None
        self.scheduler = None
        self.criterion = nn.CrossEntropyLoss()

        # 训练历史
        self.history = {
            "train_loss": [],
            "val_loss": [],
            "train_acc": [],
            "val_acc": [],
        }

    def prepare(self):
        """准备模型和数据"""
        # 加载数据
        self.dataset = GraphDataset(self.neo4j)
        graph_data = self.dataset.load_stock_graph()

        num_features = graph_data["node_features"].shape[1]
        logger.info(f"节点特征维度: {num_features}")
        logger.info(f"节点数量: {graph_data['num_nodes']}")
        logger.info(f"边数量: {graph_data['num_edges']}")

        # 创建模型
        self.model = create_model(
            num_features=num_features,
            hidden_dim=self.hidden_dim,
            num_heads=self.num_heads,
            num_layers=self.num_layers,
            dropout=self.dropout,
        ).to(self.device)

        # 优化器
        self.optimizer = optim.AdamW(
            self.model.parameters(),
            lr=self.learning_rate,
            weight_decay=1e-4,
        )

        # 学习率调度器
        self.scheduler = ReduceLROnPlateau(
            self.optimizer,
            mode="min",
            factor=0.5,
            patience=5,
        )

        # 存储图数据
        self.graph_data = graph_data

        return self

    def train(
        self,
        val_split: float = 0.2,
    ) -> Dict[str, Any]:
        """
        训练模型

        Args:
            val_split: 验证集比例

        Returns:
            训练结果
        """
        if self.model is None or self.dataset is None:
            self.prepare()

        features = torch.FloatTensor(self.graph_data["node_features"]).to(self.device)
        labels = torch.LongTensor(self.graph_data["node_labels"]).to(self.device)
        edge_index = self._build_edge_index()

        # 划分训练集和验证集
        num_nodes = features.size(0)
        indices = torch.randperm(num_nodes)
        val_size = int(num_nodes * val_split)

        train_mask = torch.ones(num_nodes, dtype=torch.bool)
        train_mask[indices[:val_size]] = False
        val_mask = ~train_mask

        logger.info(f"训练集: {train_mask.sum().item()} 节点")
        logger.info(f"验证集: {val_mask.sum().item()} 节点")

        best_val_loss = float("inf")
        best_state = None
        patience_counter = 0
        max_patience = 10

        for epoch in range(self.epochs):
            # 训练
            self.model.train()
            self.optimizer.zero_grad()

            logits = self.model(features, edge_index)
            train_loss = self.criterion(logits[train_mask], labels[train_mask])
            train_loss.backward()
            self.optimizer.step()

            # 验证
            self.model.eval()
            with torch.no_grad():
                logits = self.model(features, edge_index)
                val_loss = self.criterion(logits[val_mask], labels[val_mask])

            # 计算准确率
            train_preds = torch.argmax(logits[train_mask], dim=-1)
            val_preds = torch.argmax(logits[val_mask], dim=-1)
            train_acc = (train_preds == labels[train_mask]).float().mean().item()
            val_acc = (val_preds == labels[val_mask]).float().mean().item()

            self.history["train_loss"].append(train_loss.item())
            self.history["val_loss"].append(val_loss.item())
            self.history["train_acc"].append(train_acc)
            self.history["val_acc"].append(val_acc)

            # 学习率调度
            self.scheduler.step(val_loss)

            # 早停
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_state = {k: v.cpu().clone() for k, v in self.model.state_dict().items()}
                patience_counter = 0
            else:
                patience_counter += 1

            if (epoch + 1) % 10 == 0:
                logger.info(
                    f"Epoch {epoch+1}/{self.epochs} | "
                    f"Train Loss: {train_loss.item():.4f} | "
                    f"Val Loss: {val_loss.item():.4f} | "
                    f"Train Acc: {train_acc:.4f} | "
                    f"Val Acc: {val_acc:.4f}"
                )

            if patience_counter >= max_patience:
                logger.info(f"早停于 epoch {epoch+1}")
                break

        # 恢复最佳模型
        if best_state:
            self.model.load_state_dict(best_state)

        # 保存模型
        self.save()

        return {
            "epochs_trained": epoch + 1,
            "best_val_loss": best_val_loss.item(),
            "best_val_acc": self.history["val_acc"][-1] if self.history["val_acc"] else 0,
            "final_train_loss": self.history["train_loss"][-1] if self.history["train_loss"] else 0,
            "final_val_loss": self.history["val_loss"][-1] if self.history["val_loss"] else 0,
            "final_train_acc": self.history["train_acc"][-1] if self.history["train_acc"] else 0,
            "final_val_acc": self.history["val_acc"][-1] if self.history["val_acc"] else 0,
        }

    def _build_edge_index(self) -> torch.Tensor:
        """构建边索引"""
        # 简化版：全连接（实际应用中从图数据加载）
        num_nodes = self.graph_data["node_features"].shape[0]

        # 创建一个简化的边索引（每个节点与相邻节点连接）
        edges = []
        for i in range(num_nodes):
            for j in range(i + 1, min(i + 5, num_nodes)):
                edges.append([i, j])
                edges.append([j, i])

        return torch.tensor(edges, dtype=torch.long).T.to(self.device)

    def save(self, name: Optional[str] = None):
        """保存模型"""
        if self.model is None:
            return

        os.makedirs(self.model_dir, exist_ok=True)

        if name is None:
            name = f"stock_gat_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        path = os.path.join(self.model_dir, f"{name}.pt")
        torch.save({
            "model_state_dict": self.model.state_dict(),
            "model_config": {
                "num_features": self.graph_data["node_features"].shape[1],
                "hidden_dim": self.hidden_dim,
                "num_heads": self.num_heads,
                "num_layers": self.num_layers,
                "dropout": self.dropout,
            },
            "training_history": self.history,
        }, path)

        # 保存元数据
        metadata = {
            "name": name,
            "path": path,
            "created_at": datetime.now().isoformat(),
            "config": {
                "hidden_dim": self.hidden_dim,
                "num_heads": self.num_heads,
                "num_layers": self.num_layers,
            },
        }
        with open(os.path.join(self.model_dir, f"{name}.json"), "w") as f:
            json.dump(metadata, f, indent=2)

        logger.info(f"模型已保存: {path}")

    def load(self, name: str) -> bool:
        """加载模型"""
        path = os.path.join(self.model_dir, f"{name}.pt")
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
        self.history = checkpoint.get("training_history", {})

        logger.info(f"模型已加载: {path}")
        return True

    def predict(self, features: np.ndarray, edge_index: torch.Tensor) -> np.ndarray:
        """预测股票信号"""
        if self.model is None:
            raise RuntimeError("模型未加载")

        self.model.eval()
        with torch.no_grad():
            features_tensor = torch.FloatTensor(features).to(self.device)
            logits = self.model(features_tensor, edge_index.to(self.device))
            probs = torch.softmax(logits, dim=-1)
            predictions = torch.argmax(probs, dim=-1).cpu().numpy()

        return predictions

    def get_latest_model(self) -> Optional[str]:
        """获取最新模型名称"""
        if not os.path.exists(self.model_dir):
            return None

        models = sorted(
            [f for f in os.listdir(self.model_dir) if f.endswith(".pt")],
            reverse=True,
        )
        return models[0].replace(".pt", "") if models else None


# 工厂函数
def get_gnn_trainer(neo4j_connection, **kwargs) -> GNNTrainer:
    """获取 GNN 训练器实例"""
    return GNNTrainer(neo4j_connection, **kwargs)
