"""
KG Bridge 服务单元测试
"""
import pytest


def test_health_check():
    """测试健康检查"""
    from src.config import settings

    assert settings.APP_NAME == "KG Bridge Service"
    assert settings.APP_VERSION == "1.0.0"


def test_config_llama_index_settings():
    """测试 LlamaIndex 配置"""
    from src.config import settings

    assert settings.LLAMA_INDEX_CHUNK_SIZE == 512
    assert settings.LLAMA_INDEX_CHUNK_OVERLAP == 64


def test_config_gnn_settings():
    """测试 GNN 配置"""
    from src.config import settings

    assert settings.GNN_HIDDEN_DIM == 128
    assert settings.GNN_NUM_HEADS == 4
    assert settings.GNN_NUM_LAYERS == 3


def test_config_causal_settings():
    """测试因果推断配置"""
    from src.config import settings

    assert settings.CAUSAL_NUM_BOOTSTRAP == 100
    assert settings.CAUSAL_CONFIDENCE_LEVEL == 0.95
