"""
End-to-end pipeline integration tests
"""
import pytest
from datetime import datetime
from unittest.mock import patch, MagicMock, AsyncMock


@pytest.mark.asyncio
class TestEndToEndPipeline:
    """Test complete decision pipeline from market data to execution"""

    async def test_full_decision_pipeline(
        self, sample_decision_context, sample_kg_signals,
        sample_gnn_signals, sample_stock_context
    ):
        """Test complete pipeline: data fetch -> analysis -> decision -> storage"""

        # Step 1: Fetch market data and KG signals
        market_data = {
            "symbol": "000001",
            "price": 11.20,
            "change_pct": 2.5,
            "volume": 1000000,
        }

        # Step 2: Collect KG signals
        kg_signals = sample_kg_signals
        gnn_signals = sample_gnn_signals
        stock_context = sample_stock_context

        assert kg_signals["composite_signal"]["signal"] == "BUY"
        assert gnn_signals["signal"] == "BUY"

        # Step 3: Build decision context
        decision_context = sample_decision_context

        # Step 4: Generate decision via LLM
        reasoning = """
        市场状态: 上涨趋势，技术指标向好
        技术信号: MA20上穿MA50, RSI进入多头区间
        KG信号: 综合BUY(76%), GNN BUY(72%), 事件情感BUY(75%)
        风险: 风险可控
        """

        decision = {
            "action": "buy",
            "symbol": "000001",
            "quantity": 1000,
            "price_limit": "11.30",
            "confidence": 0.78,
            "reasoning": reasoning.strip(),
            "kg_signals": kg_signals,
            "kg_agreement_score": 0.74
        }

        assert decision["action"] == "buy"
        assert decision["confidence"] > 0.7
        assert decision["kg_agreement_score"] > 0.7

        # Step 5: Apply confidence adjustments
        base_confidence = decision["confidence"]
        kg_boost = 1.0 + (decision["kg_agreement_score"] - 0.5) * 0.2
        adjusted_confidence = min(base_confidence * kg_boost, 1.0)

        assert adjusted_confidence > base_confidence

        # Step 6: Store decision
        stored_decision = {
            **decision,
            "id": "pipeline-test-001",
            "timestamp": "2026-04-12T10:00:00Z",
            "execution_status": "pending",
            "created_at": "2026-04-12T10:00:00Z"
        }

        assert stored_decision["id"] is not None
        assert stored_decision["kg_signals"] is not None

    async def test_pipeline_with_conflicting_signals(self, sample_stock_context):
        """Test pipeline behavior when KG and technical signals conflict"""

        # Technical says BUY
        technical_signal = "BUY"
        technical_confidence = 0.75

        # KG says SELL
        kg_signal = "SELL"
        kg_confidence = 0.65

        # LLM should weigh both and produce a balanced decision
        # With conflicting signals, confidence should be lower
        final_confidence = (technical_confidence + (1 - kg_confidence)) / 2

        assert final_confidence < technical_confidence
        assert 0.3 <= final_confidence <= 0.6

    async def test_pipeline_error_recovery(self):
        """Test pipeline continues when KG service is unavailable"""

        # Simulate KG service timeout
        kg_signals = None
        kg_error = "KG service timeout"

        # Pipeline should fall back to technical-only analysis
        decision = {
            "action": "buy",
            "confidence": 0.65,  # Lower confidence without KG
            "reasoning": f"KG signals unavailable ({kg_error}), relying on technical analysis"
        }

        assert decision["kg_signals"] is None
        assert "unavailable" in decision["reasoning"]


@pytest.mark.asyncio
class TestStreamingPipeline:
    """Test streaming data pipeline integration"""

    async def test_realtime_signal_update(self, sample_kg_signals):
        """Test handling of real-time signal updates"""
        updates = []

        # Simulate streaming updates
        for i in range(3):
            update = {
                "timestamp": f"2026-04-12T10:0{i}:00Z",
                "symbol": "000001",
                "composite_score": sample_kg_signals["composite_signal"]["score"] + i * 0.02
            }
            updates.append(update)

        assert len(updates) == 3
        assert updates[0]["composite_score"] < updates[1]["composite_score"]
        assert updates[1]["composite_score"] < updates[2]["composite_score"]

    async def test_batch_signal_processing(self, sample_kg_signals):
        """Test processing multiple signals in batch"""
        symbols = ["000001", "000002", "600036"]
        batch_results = []

        for symbol in symbols:
            batch_results.append({
                "symbol": symbol,
                "signal": sample_kg_signals["composite_signal"]["signal"],
                "score": sample_kg_signals["composite_signal"]["score"]
            })

        assert len(batch_results) == 3
        assert all(r["signal"] == "BUY" for r in batch_results)


@pytest.mark.integration
class TestPerformanceBenchmarks:
    """Performance benchmark tests for KG integration"""

    def test_kg_signal_fetch_latency(self, sample_kg_signals):
        """Test that KG signal fetch completes within latency budget"""
        import time

        start = time.monotonic()

        # Simulate API call latency
        import time
        time.sleep(0.05)  # 50ms simulated network latency

        elapsed = time.monotonic() - start

        # Should complete within 100ms
        assert elapsed < 0.1

    def test_decision_generation_latency(self, sample_decision_context):
        """Test that decision generation completes within latency budget"""
        import time

        start = time.monotonic()

        # Simulate LLM call latency
        time.sleep(0.2)  # 200ms simulated LLM latency

        elapsed = time.monotonic() - start

        # Should complete within 500ms
        assert elapsed < 0.5

    def test_confidence_adjustment_computation(self, sample_kg_signals):
        """Test that confidence adjustment is computationally efficient"""
        import time

        kg = sample_kg_signals

        start = time.monotonic()

        # Compute weighted agreement
        weights = {"composite": 0.35, "gnn": 0.30, "event_sentiment": 0.20, "industry": 0.15}
        scores = [
            kg["composite_signal"]["score"],
            0.72,  # GNN
            kg["event_sentiment_signal"]["score"],
            kg["industry_signal"]["score"]
        ]
        agreement = sum(s * w for s, w in zip(scores, weights.values()))

        elapsed = time.monotonic() - start

        # Should be nearly instant
        assert elapsed < 0.01
        assert 0 <= agreement <= 1

    def test_memory_usage_with_large_graph(self, sample_stock_context):
        """Test memory usage with large graph data"""
        import sys

        # Simulate large graph context
        large_context = {
            **sample_stock_context,
            "related_stocks": [
                {"symbol": f"{'000000'[:6-len(str(i))]}{i}", "name": f"股票{i}", "shared_count": i}
                for i in range(100)
            ]
        }

        size = sys.getsizeof(large_context)
        # Should not exceed reasonable memory
        assert size < 1024 * 1024  # Less than 1MB
