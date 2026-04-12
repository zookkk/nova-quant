"""
GNN 模块测试
"""
import pytest
import numpy as np
import torch


def test_gat_model_creation():
    """测试 GAT 模型创建"""
    from src.gnn_model import create_model, StockGAT

    model = create_model(
        num_features=10,
        hidden_dim=32,
        num_heads=2,
        num_layers=2,
        dropout=0.1,
    )

    assert isinstance(model, StockGAT)

    # 前向传播测试
    x = torch.randn(20, 10)
    edge_index = torch.tensor([[0, 1, 1, 2], [1, 0, 2, 1]], dtype=torch.long)

    output = model(x, edge_index)
    assert output.shape == (20, 3)  # 3 classes


def test_gat_model_predict():
    """测试 GAT 模型预测"""
    from src.gnn_model import create_model, SIGNAL_LABELS

    model = create_model(num_features=10, hidden_dim=32, num_layers=2)
    x = torch.randn(20, 10)
    edge_index = torch.tensor([[0, 1, 1, 2], [1, 0, 2, 1]], dtype=torch.long)

    predictions, probs = model.predict(x, edge_index)

    assert predictions.shape == (20,)
    assert probs.shape == (20, 3)
    assert all(p in [0, 1, 2] for p in predictions.numpy())


def test_gnn_trainer_prepare():
    """测试 GNN 训练器准备"""
    from unittest.mock import MagicMock
    from src.gnn_trainer import get_gnn_trainer

    # 使用 mock Neo4j 连接
    mock_neo4j = MagicMock()
    mock_neo4j.driver = MagicMock()

    trainer = get_gnn_trainer(
        mock_neo4j,
        epochs=5,
        hidden_dim=32,
    )

    # 由于没有真实的 Neo4j 数据，prepare 会失败
    # 这里只测试初始化
    assert trainer.model is None
    assert trainer.epochs == 5
    assert trainer.hidden_dim == 32


def test_gnn_signal_generator_mock():
    """测试 GNN 信号生成器（模拟模式）"""
    from unittest.mock import MagicMock
    from src.gnn_signal_generator import get_gnn_signal_generator

    mock_neo4j = MagicMock()
    mock_neo4j.driver = None  # 无驱动，使用模拟模式

    generator = get_gnn_signal_generator(mock_neo4j)

    result = generator.generate_signals("601398.SH")

    assert result["success"] is True
    assert result["symbol"] == "601398.SH"
    assert result["signal"] in ["BUY", "HOLD", "SELL"]
    assert 0 <= result["score"] <= 1
    assert "probabilities" in result


def test_signal_labels_consistency():
    """测试信号标签一致性"""
    from src.gnn_model import SIGNAL_LABELS, SIGNAL_LABEL_TO_ID

    # 确保映射是双向一致的
    for label_id, label_name in SIGNAL_LABELS.items():
        assert SIGNAL_LABEL_TO_ID[label_name] == label_id

    for label_name, label_id in SIGNAL_LABEL_TO_ID.items():
        assert SIGNAL_LABELS[label_id] == label_name
