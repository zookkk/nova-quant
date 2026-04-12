"""
Shared pytest fixtures for integration tests
"""
import os
import pytest
from typing import Dict, Any, Generator
from unittest.mock import AsyncMock, MagicMock, patch


def pytest_configure(config):
    """Register custom markers"""
    config.addinivalue_line("markers", "integration: mark test as integration test")
    config.addinivalue_line("markers", "slow: mark test as slow running")


def pytest_addoption(parser):
    """Add custom CLI options"""
    parser.addoption(
        "--run-integration",
        action="store_true",
        default=False,
        help="Run integration tests"
    )
    parser.addoption(
        "--run-slow",
        action="store_true",
        default=False,
        help="Run slow tests"
    )


def pytest_collection_modifyitems(config, items):
    """Skip integration and slow tests by default"""
    if not config.getoption("--run-integration"):
        skip_integration = pytest.mark.skip(
            reason="need --run-integration option to run"
        )
        for item in items:
            if "integration" in item.keywords:
                item.add_marker(skip_integration)

    if not config.getoption("--run-slow"):
        skip_slow = pytest.mark.skip(
            reason="need --run-slow option to run"
        )
        for item in items:
            if "slow" in item.keywords:
                item.add_marker(skip_slow)


# ============================================
# Configuration Fixtures
# ============================================

@pytest.fixture(scope="session")
def test_config() -> Dict[str, str]:
    """Test configuration with mock credentials"""
    return {
        "NEO4J_URI": "bolt://localhost:7687",
        "NEO4J_USER": "neo4j",
        "NEO4J_PASSWORD": "test_password",
        "KG_BRIDGE_URL": "http://localhost:8007",
        "DECISION_LOGGER_URL": "http://localhost:8008",
    }


# ============================================
# Mock Data Factories
# ============================================

@pytest.fixture
def sample_kg_signals() -> Dict[str, Any]:
    """Sample KG signals data for testing"""
    return {
        "symbol": "000001",
        "timestamp": "2026-04-12T10:00:00Z",
        "event_sentiment_signal": {
            "signal": "BUY",
            "score": 0.75,
            "event_count": 12
        },
        "industry_signal": {
            "signal": "BUY",
            "score": 0.68,
            "peer_count": 8
        },
        "macro_sensitivity_signal": {
            "signal": "HOLD",
            "sensitivity": "medium",
            "macro_categories": ["interest_rate", "gdp"]
        },
        "chain_reaction_signal": {
            "signal": "BUY",
            "score": 0.82,
            "related_industries": 3
        },
        "composite_signal": {
            "signal": "BUY",
            "score": 0.76
        },
        "confidence": 0.85,
        "evidence": [
            {"type": "event", "description": "财报超预期", "score": 0.8},
            {"type": "industry", "description": "行业景气度上升", "score": 0.7}
        ]
    }


@pytest.fixture
def sample_gnn_signals() -> Dict[str, Any]:
    """Sample GNN signals data for testing"""
    return {
        "success": True,
        "symbol": "000001",
        "signal": "BUY",
        "score": 0.72,
        "probabilities": {
            "BUY": 0.72,
            "HOLD": 0.20,
            "SELL": 0.08
        },
        "model_source": "gnn_gat"
    }


@pytest.fixture
def sample_stock_context() -> Dict[str, Any]:
    """Sample stock context data for testing"""
    return {
        "symbol": "000001",
        "basic_info": {
            "symbol": "000001",
            "name": "平安银行",
            "exchange": "SZ",
            "market_cap": 200000000000
        },
        "industries": [
            {"code": "801180", "name": "银行", "level": 1},
            {"code": "801181", "name": "股份制银行", "level": 2}
        ],
        "concepts": [
            {"code": "C001", "name": "金融科技", "source": "同花顺"},
            {"code": "C002", "name": "粤港澳大湾区", "source": "东方财富"}
        ],
        "related_stocks": [
            {"symbol": "600036", "name": "招商银行", "shared_count": 5},
            {"symbol": "000002", "name": "万科A", "shared_count": 3}
        ],
        "events": [
            {
                "id": "evt_001",
                "type": "earnings",
                "title": "平安银行2026年一季报超预期",
                "publish_time": "2026-04-10T08:00:00Z",
                "sentiment_score": 0.8
            }
        ],
        "macro_factors": [
            {"category": "interest_rate", "title": "LPR", "value": 3.45, "unit": "%"}
        ],
        "gnn_signals": {
            "signal": "BUY",
            "score": 0.72,
            "embedding": [0.1, 0.2, 0.3]
        },
        "graph_summary": {
            "num_industries": 2,
            "num_concepts": 2,
            "num_related_stocks": 2,
            "num_events": 1,
            "num_macro_factors": 1,
            "has_gnn_signals": True,
            "avg_event_sentiment": 0.8
        }
    }


@pytest.fixture
def sample_decision_context(sample_kg_signals, sample_gnn_signals, sample_stock_context):
    """Sample decision context with KG integration"""
    return {
        "symbol": "000001",
        "exchange": "SZ",
        "timestamp": "2026-04-12T10:00:00Z",
        "current_price": 11.20,
        "change_pct": 2.5,
        "volume": 1000000,
        "technical_indicators": {
            "ma_20": 10.80,
            "ma_50": 10.50,
            "rsi_14": 65.0,
            "macd": 0.15,
            "macd_signal": 0.10
        },
        "position": {
            "quantity": 0,
            "average_cost": 0,
            "current_pnl": 0
        },
        "risk_metrics": {
            "position_ratio": 0.0,
            "stop_loss_distance": 1.0,
            "daily_pnl": 0.0
        },
        "kg_signals": sample_kg_signals,
        "gnn_signals": sample_gnn_signals,
        "stock_context": sample_stock_context,
        "data_quality_score": 0.95
    }


# ============================================
# Mock Service Fixtures
# ============================================

@pytest.fixture
def mock_kg_bridge_client(sample_kg_signals, sample_gnn_signals, sample_stock_context):
    """Mock KG Bridge HTTP client"""
    mock_client = MagicMock()

    async def mock_get(url, params=None):
        class MockResponse:
            def __init__(self, data, status=200):
                self.data = data
                self.status_code = status

            def json(self):
                return self.data

        if "signals" in url and "gnn" not in url:
            return MockResponse({"signals": sample_kg_signals})
        elif "gnn/signals" in url:
            return MockResponse(sample_gnn_signals)
        elif "stock-context" in url:
            return MockResponse({"context": sample_stock_context})
        return MockResponse({})

    mock_client.get = mock_get
    return mock_client


@pytest.fixture
def mock_neo4j_connection():
    """Mock Neo4j connection"""
    mock_conn = MagicMock()
    mock_conn.driver = MagicMock()

    async def mock_execute_query(query, parameters=None):
        return []

    async def mock_execute_write(query, parameters=None):
        return []

    mock_conn.execute_query = mock_execute_query
    mock_conn.execute_write = mock_execute_write
    return mock_conn


@pytest.fixture
def mock_llm_client():
    """Mock LLM API client"""
    mock_client = MagicMock()

    async def mock_post(url, json=None):
        class MockResponse:
            def json(self):
                return {
                    "content": [{
                        "text": """{
                            "action": "buy",
                            "symbol": "000001",
                            "quantity": 1000,
                            "price_limit": 11.30,
                            "confidence": 0.78,
                            "reasoning": {
                                "market_state": "上涨趋势，技术指标向好",
                                "technical_signals": ["MA20上穿MA50", "RSI进入多头区间"],
                                "risk_assessment": "风险可控，仓位适中",
                                "confidence_factors": ["技术面强势", "KG信号一致", "事件情绪正面"]
                            },
                            "stop_loss": 10.50,
                            "take_profit": 12.00
                        }"""
                    }]
                }
        return MockResponse()

    mock_client.post = mock_post
    return mock_client


# ============================================
# Database Fixtures
# ============================================

@pytest.fixture
def test_db_session():
    """Mock database session for testing"""
    session = MagicMock()

    async def mock_execute(stmt):
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        result.scalars.return_value.all.return_value = []
        return result

    session.execute = mock_execute
    session.add = MagicMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    return session
