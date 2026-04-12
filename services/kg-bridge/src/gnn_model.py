"""
图神经网络模型

使用 PyTorch Geometric 实现图注意力网络 (GAT)
用于股票信号预测
"""
import logging
from typing import Optional, Tuple

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

logger = logging.getLogger(__name__)


class GATLayer(nn.Module):
    """图注意力网络层"""

    def __init__(
        self,
        in_features: int,
        out_features: int,
        num_heads: int = 4,
        dropout: float = 0.3,
        concat: bool = True,
    ):
        """
        初始化 GAT 层

        Args:
            in_features: 输入特征维度
            out_features: 输出特征维度（每个注意力头）
            num_heads: 注意力头数量
            dropout: Dropout 比率
            concat: 是否拼接多头输出
        """
        super(GATLayer, self).__init__()

        self.num_heads = num_heads
        self.out_features = out_features
        self.concat = concat

        # 线性变换
        self.linear = nn.Linear(in_features, num_heads * out_features, bias=False)

        # 注意力机制
        self.attention = nn.Linear(num_heads * out_features, num_heads, bias=False)

        # 激活和正则化
        self.leaky_relu = nn.LeakyReLU(0.2)
        self.dropout = nn.Dropout(dropout)
        self.activation = nn.ELU() if concat else nn.Identity()

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
    ) -> torch.Tensor:
        """
        前向传播

        Args:
            x: 节点特征 (num_nodes, in_features)
            edge_index: 边索引 (2, num_edges)

        Returns:
            更新后的节点特征
        """
        # 线性变换
        h = self.linear(x)  # (num_nodes, num_heads * out_features)
        h = h.view(-1, self.num_heads, self.out_features)

        # 计算注意力系数
        # 简化版：使用节点特征的拼接计算注意力
        edge_src = edge_index[0]
        edge_dst = edge_index[1]

        h_src = h[edge_src]  # (num_edges, num_heads, out_features)
        h_dst = h[edge_dst]

        # 拼接并计算注意力
        concat_features = torch.cat([h_src, h_dst], dim=-1)  # (num_edges, num_heads, 2*out_features)
        attention_scores = self.attention(concat_features.view(concat_features.size(0), -1))
        attention_scores = self.leaky_relu(attention_scores)  # (num_edges, num_heads)

        # Softmax 归一化
        attention_scores = self._softmax_edge_index(attention_scores, edge_index)

        # 加权求和
        h_dst_expanded = h_dst.view(-1, self.num_heads * self.out_features)
        attended = h_dst_expanded * attention_scores
        out = torch.zeros_like(x[:, :self.num_heads * self.out_features])
        out = out.scatter_add(0, edge_src.unsqueeze(1).expand_as(attended), attended)

        # 归一化
        deg = torch.bincount(edge_index[0], minlength=x.size(0)).float().clamp(min=1)
        deg = deg.unsqueeze(1).expand_as(out[:, :1])
        out = out / deg

        out = self.dropout(out)

        if self.concat:
            out = out.view(-1, self.num_heads * self.out_features)
            out = self.activation(out)
        else:
            out = out.view(-1, self.out_features)

        return out

    def _softmax_edge_index(
        self,
        scores: torch.Tensor,
        edge_index: torch.Tensor,
    ) -> torch.Tensor:
        """沿出边做 softmax"""
        # 简化的 softmax：按源节点分组
        max_score = torch.zeros_like(scores)
        scores_exp = torch.exp(scores - max_score)
        sum_exp = torch.zeros_like(scores)
        sum_exp = sum_exp.scatter_add(0, edge_index[0].unsqueeze(1).expand_as(scores_exp), scores_exp)
        sum_exp = sum_exp.gather(0, edge_index[0].unsqueeze(1).expand_as(scores_exp))
        return scores_exp / (sum_exp + 1e-8)


class StockGAT(nn.Module):
    """股票图注意力网络

    输入：股票节点特征 + 边关系
    输出：BUY/HOLD/SELL 三分类信号
    """

    def __init__(
        self,
        num_features: int,
        hidden_dim: int = 128,
        num_heads: int = 4,
        num_layers: int = 3,
        dropout: float = 0.3,
        num_classes: int = 3,
    ):
        """
        初始化 StockGAT

        Args:
            num_features: 输入特征维度
            hidden_dim: 隐藏层维度
            num_heads: 注意力头数
            num_layers: GAT 层数
            dropout: Dropout 比率
            num_classes: 分类数（默认3：BUY/HOLD/SELL）
        """
        super(StockGAT, self).__init__()

        self.num_layers = num_layers

        # 输入层
        self.input_layer = nn.Linear(num_features, hidden_dim)
        self.input_bn = nn.BatchNorm1d(hidden_dim)

        # GAT 层
        gat_layers = []
        for i in range(num_layers):
            in_dim = hidden_dim if i > 0 else hidden_dim
            out_dim = hidden_dim if i < num_layers - 1 else num_classes
            heads = num_heads if i < num_layers - 1 else 1
            concat = i < num_layers - 1

            gat_layers.append(
                GATLayer(
                    in_features=in_dim,
                    out_features=out_dim,
                    num_heads=heads,
                    dropout=dropout,
                    concat=concat,
                )
            )

        self.gat_layers = nn.ModuleList(gat_layers)

        # 分类头
        final_dim = hidden_dim * num_heads if num_layers > 1 else num_classes
        if num_layers == 1:
            self.classifier = nn.Identity()
        else:
            self.classifier = nn.Linear(final_dim, num_classes)

        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
    ) -> torch.Tensor:
        """
        前向传播

        Args:
            x: 节点特征 (num_nodes, num_features)
            edge_index: 边索引 (2, num_edges)

        Returns:
            分类logits (num_nodes, num_classes)
        """
        # 输入投影
        x = self.input_layer(x)
        x = self.input_bn(x)
        x = F.relu(x)
        x = self.dropout(x)

        # GAT 层
        for i, gat in enumerate(self.gat_layers):
            x = gat(x, edge_index)

        # 分类
        if self.num_layers > 1:
            x = self.classifier(x)

        return x

    def predict(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        预测股票信号

        Args:
            x: 节点特征
            edge_index: 边索引

        Returns:
            (预测类别, 概率分布)
        """
        logits = self.forward(x, edge_index)
        probs = F.softmax(logits, dim=-1)
        predictions = torch.argmax(probs, dim=-1)
        return predictions, probs


class PositionalEncoding(nn.Module):
    """位置编码（用于增强节点特征）"""

    def __init__(self, dim: int, max_len: int = 5000):
        super(PositionalEncoding, self).__init__()
        pe = torch.zeros(max_len, dim)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, dim, 2).float() * (-np.log(10000.0) / dim))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0)
        self.register_buffer('pe', pe)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """添加位置编码"""
        return x + self.pe[:, :x.size(1), :]


# 信号标签映射
SIGNAL_LABELS = {0: "SELL", 1: "HOLD", 2: "BUY"}
SIGNAL_LABEL_TO_ID = {"SELL": 0, "HOLD": 1, "BUY": 2}


def create_model(
    num_features: int,
    hidden_dim: int = 128,
    num_heads: int = 4,
    num_layers: int = 3,
    dropout: float = 0.3,
    num_classes: int = 3,
) -> StockGAT:
    """创建 GAT 模型"""
    return StockGAT(
        num_features=num_features,
        hidden_dim=hidden_dim,
        num_heads=num_heads,
        num_layers=num_layers,
        dropout=dropout,
        num_classes=num_classes,
    )
