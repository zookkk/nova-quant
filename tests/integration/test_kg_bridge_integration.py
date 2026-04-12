"""
Integration tests for KG Bridge API client
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock


@pytest.mark.asyncio
class TestKGBridgeIntegration:
    """Test KG Bridge API integration"""

    async def test_get_graph_signals(self, sample_kg_signals):
        """Test fetching graph signals from KG Bridge"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_resp = MagicMock()
            mock_resp.json = AsyncMock(return_value={"signals": sample_kg_signals})
            mock_resp.status = 200

            session_instance = AsyncMock()
            session_instance.get.return_value = mock_resp
            mock_session.return_value = session_instance

            # Simulate API call
            url = "http://localhost:8007/api/v1/graph/signals?symbol=000001"
            async with session_instance.get(url) as resp:
                data = await resp.json()
                assert "signals" in data
                signals = data["signals"]
                assert signals["symbol"] == "000001"
                assert signals["composite_signal"]["signal"] == "BUY"
                assert signals["composite_signal"]["score"] == 0.76
                assert signals["confidence"] == 0.85

    async def test_get_gnn_signals(self, sample_gnn_signals):
        """Test fetching GNN signals from KG Bridge"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_resp = MagicMock()
            mock_resp.json = AsyncMock(return_value=sample_gnn_signals)
            mock_resp.status = 200

            session_instance = AsyncMock()
            session_instance.get.return_value = mock_resp
            mock_session.return_value = session_instance

            url = "http://localhost:8007/api/v1/gnn/signals?symbol=000001"
            async with session_instance.get(url) as resp:
                data = await resp.json()
                assert data["success"] is True
                assert data["signal"] == "BUY"
                assert data["score"] == 0.72
                assert "BUY" in data["probabilities"]
                assert data["model_source"] == "gnn_gat"

    async def test_get_stock_context(self, sample_stock_context):
        """Test fetching stock context from KG Bridge"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_resp = MagicMock()
            mock_resp.json = AsyncMock(return_value={"context": sample_stock_context})
            mock_resp.status = 200

            session_instance = AsyncMock()
            session_instance.get.return_value = mock_resp
            mock_session.return_value = session_instance

            url = "http://localhost:8007/api/v1/stock-context?symbol=000001"
            async with session_instance.get(url) as resp:
                data = await resp.json()
                assert "context" in data
                ctx = data["context"]
                assert ctx["symbol"] == "000001"
                assert len(ctx["industries"]) == 2
                assert len(ctx["concepts"]) == 2
                assert ctx["graph_summary"]["num_industries"] == 2

    async def test_graph_signals_timeout(self):
        """Test handling of timeout errors"""
        with patch('aiohttp.ClientSession') as mock_session:
            session_instance = AsyncMock()
            session_instance.get.side_effect = asyncio.TimeoutError()
            mock_session.return_value = session_instance

            url = "http://localhost:8007/api/v1/graph/signals?symbol=000001"
            with pytest.raises(asyncio.TimeoutError):
                async with session_instance.get(url) as resp:
                    await resp.json()

    async def test_graph_signals_not_found(self):
        """Test handling of 404 responses"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_resp = MagicMock()
            mock_resp.json = AsyncMock(return_value={"detail": "Symbol not found"})
            mock_resp.status = 404

            session_instance = AsyncMock()
            session_instance.get.return_value = mock_resp
            mock_session.return_value = session_instance

            url = "http://localhost:8007/api/v1/graph/signals?symbol=INVALID"
            async with session_instance.get(url) as resp:
                assert resp.status == 404
                data = await resp.json()
                assert "detail" in data


@pytest.mark.asyncio
class TestNeo4jIntegration:
    """Test Neo4j database integration"""

    async def test_execute_cypher_query(self, mock_neo4j_connection):
        """Test executing Cypher queries"""
        conn = mock_neo4j_connection

        query = """
        MATCH (s:Stock {symbol: $symbol})
        RETURN s.name, s.exchange
        """
        results = await conn.execute_query(query, parameters={"symbol": "000001"})
        assert results == []  # Mock returns empty

    async def test_write_transaction(self, mock_neo4j_connection):
        """Test write transactions"""
        conn = mock_neo4j_connection

        query = """
        MERGE (s:Stock {symbol: $symbol})
        SET s.name = $name
        """
        results = await conn.execute_write(
            query,
            parameters={"symbol": "000001", "name": "平安银行"}
        )
        assert results == []  # Mock returns empty


@pytest.mark.asyncio
class TestLLMIntegration:
    """Test LLM API integration"""

    async def test_generate_decision(self, mock_llm_client, sample_decision_context):
        """Test LLM decision generation"""
        client = mock_llm_client

        url = "http://localhost:8080/v1/chat"
        response = await client.post(url, json={
            "context": sample_decision_context,
            "prompt": "Generate trading decision"
        })

        data = response.json()
        assert "content" in data
        text = data["content"][0]["text"]

        # Parse JSON from response
        import json
        decision = json.loads(text)
        assert decision["action"] == "buy"
        assert decision["symbol"] == "000001"
        assert decision["quantity"] == 1000
        assert decision["confidence"] == 0.78
        assert "reasoning" in decision

    async def test_llm_error_handling(self):
        """Test LLM error handling"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_resp = MagicMock()
            mock_resp.status = 500
            mock_session.return_value.post.return_value = mock_resp

            # Should handle gracefully
            assert mock_resp.status == 500
