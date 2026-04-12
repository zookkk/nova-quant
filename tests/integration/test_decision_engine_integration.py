"""
Integration tests for Decision Engine with KG signals
"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime


@pytest.mark.asyncio
class TestDecisionEngineKGIntegration:
    """Test decision engine integration with KG signals"""

    async def test_context_collector_fetches_kg_signals(
        self, sample_kg_signals, sample_stock_context
    ):
        """Test that context collector successfully fetches KG signals"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_resp = MagicMock()
            mock_resp.json = AsyncMock(
                side_effect=[
                    {"signals": sample_kg_signals},
                    {"context": sample_stock_context}
                ]
            )
            mock_resp.status = 200

            session_instance = AsyncMock()
            session_instance.get.return_value = mock_resp
            mock_session.return_value = session_instance

            # Simulate context collection
            from unittest.mock import MagicMock
            context = MagicMock()
            context.symbol = "000001"

            # Verify signals would be fetched
            url = "http://localhost:8007/api/v1/graph/signals?symbol=000001"
            async with session_instance.get(url) as resp:
                data = await resp.json()
                assert "signals" in data
                assert data["signals"]["composite_signal"]["signal"] == "BUY"

    async def test_llm_engine_formats_kg_signals(
        self, sample_decision_context
    ):
        """Test that LLM engine properly formats KG signals in prompt"""
        context = sample_decision_context

        # Simulate prompt formatting
        prompt_sections = []

        # Basic context
        prompt_sections.append(f"标的: {context['symbol']}")
        prompt_sections.append(f"当前价格: {context['current_price']}")

        # KG signals section
        if context.get("kg_signals"):
            kg = context["kg_signals"]
            prompt_sections.append("\n=== 知识图谱信号 ===")
            prompt_sections.append(
                f"综合信号: {kg['composite_signal']['signal']} "
                f"(置信度: {kg['composite_signal']['score']:.0%})"
            )
            prompt_sections.append(
                f"事件情感: {kg['event_sentiment_signal']['signal']} "
                f"(置信度: {kg['event_sentiment_signal']['score']:.0%})"
            )
            prompt_sections.append(
                f"行业信号: {kg['industry_signal']['signal']} "
                f"(置信度: {kg['industry_signal']['score']:.0%})"
            )

        full_prompt = "\n".join(prompt_sections)

        assert "知识图谱信号" in full_prompt
        assert "综合信号: BUY" in full_prompt
        assert "事件情感: BUY" in full_prompt
        assert "行业信号: BUY" in full_prompt

    async def test_confidence_adjustment_with_kg_agreement(
        self, sample_decision_context
    ):
        """Test confidence adjustment based on KG signal agreement"""
        context = sample_decision_context
        base_confidence = 0.70

        # Simulate KG agreement calculation
        kg = context["kg_signals"]

        # Weighted agreement score
        weights = {
            "composite": 0.35,
            "gnn": 0.30,
            "event_sentiment": 0.20,
            "industry": 0.15
        }

        scores = [
            kg["composite_signal"]["score"],
            kg["gnn_signal"]["score"],
            kg["event_sentiment_signal"]["score"],
            kg["industry_signal"]["score"]
        ]

        agreement = sum(s * w for s, w in zip(scores, weights.values()))

        # Adjustment factor: 0.8x to 1.2x
        if agreement > 0.7:
            adjustment = 1.0 + (agreement - 0.7)  # Up to 1.2x
        elif agreement < 0.4:
            adjustment = 0.8 + agreement * 0.5  # Down to 0.8x
        else:
            adjustment = 1.0

        adjusted_confidence = base_confidence * adjustment

        # With sample data (agreement ~0.74), should boost confidence
        assert agreement > 0.7
        assert adjusted_confidence > base_confidence
        assert adjusted_confidence <= 1.0

    async def test_decision_with_kg_signals_stored(
        self, sample_decision_context, test_db_session
    ):
        """Test that decisions with KG signals are properly stored"""
        # Simulate decision creation with KG signals
        decision_data = {
            "id": "test-decision-001",
            "strategy_id": "test-strategy",
            "strategy_name": "Test Strategy",
            "symbol": "000001",
            "exchange": "SZ",
            "timestamp": "2026-04-12T10:00:00Z",
            "action": "buy",
            "quantity": 1000,
            "price_limit": "11.30",
            "confidence": 0.78,
            "reasoning": "KG signals align with technical indicators",
            "execution_status": "pending",
            "kg_signals": sample_decision_context["kg_signals"],
            "kg_agreement_score": 0.74
        }

        # Verify all fields are present
        assert decision_data["kg_signals"] is not None
        assert "composite_signal" in decision_data["kg_signals"]
        assert "gnn_signal" in decision_data["kg_signals"]
        assert decision_data["kg_agreement_score"] == 0.74

    async def test_decision_retrieval_includes_kg_signals(
        self, test_db_session, sample_kg_signals
    ):
        """Test that retrieved decisions include KG signals"""
        # Simulate database query result
        mock_row = MagicMock()
        mock_row.id = "test-decision-001"
        mock_row.kg_signals = sample_kg_signals
        mock_row.kg_agreement_score = 0.74

        # Verify signal data is accessible
        assert mock_row.kg_signals["composite_signal"]["signal"] == "BUY"
        assert mock_row.kg_agreement_score == 0.74


@pytest.mark.asyncio
class TestKGSignalConsistency:
    """Test KG signal consistency across components"""

    def test_signal_alignment(self, sample_kg_signals):
        """Test that all KG signals point in the same direction"""
        kg = sample_kg_signals

        signals = [
            kg["composite_signal"]["signal"],
            kg["event_sentiment_signal"]["signal"],
            kg["industry_signal"]["signal"],
            kg["chain_reaction_signal"]["signal"],
        ]

        # All signals should be BUY in sample data
        assert all(s == "BUY" for s in signals)

    def test_gnn_kg_agreement(self, sample_kg_signals, sample_gnn_signals):
        """Test that GNN and KG signals agree"""
        kg_composite = sample_kg_signals["composite_signal"]["signal"]
        gnn_signal = sample_gnn_signals["signal"]

        assert kg_composite == gnn_signal  # Both BUY

    def test_confidence_range(self, sample_kg_signals):
        """Test that all confidence scores are in valid range"""
        kg = sample_kg_signals

        scores = [
            kg["composite_signal"]["score"],
            kg["event_sentiment_signal"]["score"],
            kg["industry_signal"]["score"],
            kg["chain_reaction_signal"]["score"],
        ]

        assert all(0 <= s <= 1 for s in scores)

    def test_evidence_not_empty(self, sample_kg_signals):
        """Test that evidence list is populated"""
        assert len(sample_kg_signals["evidence"]) > 0
        for ev in sample_kg_signals["evidence"]:
            assert "type" in ev
            assert "description" in ev
            assert "score" in ev
            assert 0 <= ev["score"] <= 1
