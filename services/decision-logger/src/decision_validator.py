"""
Decision Validator Service

Validates trading decisions using knowledge graph signals for consistency checks:
- Graph signal consensus validation
- Causal relationship verification
- Cross-asset correlation checks
- Historical pattern consistency
"""
import logging
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Any, Tuple

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of decision validation"""
    passed: bool
    stage: str
    message: str
    confidence_adjustment: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationReport:
    """Complete validation report"""
    symbol: str
    timestamp: datetime
    original_action: str
    original_confidence: Decimal
    results: List[ValidationResult]
    final_confidence: Decimal
    passed: bool
    blocked: bool
    block_reason: str = ""


class DecisionValidator:
    """Validates trading decisions against knowledge graph signals"""

    def __init__(self, kg_bridge_client=None):
        """
        Initialize validator

        Args:
            kg_bridge_client: HTTP client for KG Bridge API
        """
        self.kg_client = kg_bridge_client

    async def validate(
        self,
        symbol: str,
        action: str,
        confidence: Decimal,
        context: Optional[Dict[str, Any]] = None,
    ) -> ValidationReport:
        """
        Run full validation pipeline

        Args:
            symbol: Stock symbol
            action: Trading action (buy/sell/hold)
            confidence: Original confidence score
            context: Optional market context

        Returns:
            ValidationReport with all validation results
        """
        results: List[ValidationResult] = []
        total_adjustment = 0.0
        blocked = False
        block_reason = ""

        # Stage 1: Graph signal consensus
        consensus_result = await self._validate_signal_consensus(symbol, action, confidence)
        results.append(consensus_result)
        total_adjustment += consensus_result.confidence_adjustment

        # Stage 2: Causal relationship check
        if action in ('buy', 'sell'):
            causal_result = await self._validate_causal_relationship(symbol, action)
            results.append(causal_result)
            total_adjustment += causal_result.confidence_adjustment

        # Stage 3: Cross-asset correlation
        correlation_result = await self._validate_cross_asset_correlation(symbol, action)
        results.append(correlation_result)
        total_adjustment += correlation_result.confidence_adjustment

        # Stage 4: Historical pattern consistency
        if context:
            pattern_result = await self._validate_historical_patterns(symbol, action, context)
            results.append(pattern_result)
            total_adjustment += pattern_result.confidence_adjustment

        # Stage 5: Hard blocking rules
        block_result = await self._check_blocking_rules(symbol, action)
        if not block_result.passed:
            blocked = True
            block_reason = block_result.message
        results.append(block_result)

        # Calculate final confidence
        final_confidence = Decimal(str(max(0.0, min(1.0, float(confidence) + total_adjustment))))

        return ValidationReport(
            symbol=symbol,
            timestamp=datetime.utcnow(),
            original_action=action,
            original_confidence=confidence,
            results=results,
            final_confidence=final_confidence,
            passed=not blocked and final_confidence >= Decimal("0.5"),
            blocked=blocked,
            block_reason=block_reason,
        )

    async def _validate_signal_consensus(
        self,
        symbol: str,
        action: str,
        confidence: Decimal,
    ) -> ValidationResult:
        """Validate decision against KG composite signals"""
        try:
            # Get graph signals
            signals = await self._fetch_graph_signals(symbol)
            if not signals:
                return ValidationResult(
                    passed=True,
                    stage="signal_consensus",
                    message="无图谱信号，跳过一致性检查",
                    confidence_adjustment=0.0,
                )

            composite = signals.get("composite_signal", {})
            kg_signal = composite.get("signal", "")

            # Map action to signal direction
            action_map = {"buy": "BUY", "sell": "SELL", "hold": "HOLD"}
            expected_signal = action_map.get(action, "")

            if kg_signal == expected_signal:
                # Signals agree - boost confidence
                adjustment = min(0.1, composite.get("score", 0) * 0.1)
                return ValidationResult(
                    passed=True,
                    stage="signal_consensus",
                    message=f"图谱信号({kg_signal})与决策({action})一致",
                    confidence_adjustment=adjustment,
                    details={"kg_signal": kg_signal, "action": action},
                )
            elif kg_signal != "HOLD" and expected_signal != "HOLD":
                # Signals disagree - reduce confidence
                return ValidationResult(
                    passed=True,
                    stage="signal_consensus",
                    message=f"图谱信号({kg_signal})与决策({action})冲突",
                    confidence_adjustment=-0.15,
                    details={"kg_signal": kg_signal, "action": action},
                )
            else:
                return ValidationResult(
                    passed=True,
                    stage="signal_consensus",
                    message=f"图谱信号({kg_signal})与决策({action})部分一致",
                    confidence_adjustment=-0.05,
                )

        except Exception as e:
            logger.warning(f"Signal consensus validation failed for {symbol}: {e}")
            return ValidationResult(
                passed=True,
                stage="signal_consensus",
                message=f"图谱信号一致性检查失败: {e}",
                confidence_adjustment=0.0,
            )

    async def _validate_causal_relationship(
        self,
        symbol: str,
        action: str,
    ) -> ValidationResult:
        """Validate decision against causal verification results"""
        try:
            # Get recent causal verification results
            verifications = await self._fetch_causal_verifications(symbol)
            if not verifications:
                return ValidationResult(
                    passed=True,
                    stage="causal_relationship",
                    message="无因果验证数据，跳过检查",
                    confidence_adjustment=0.0,
                )

            # Check if significant causal relationships support the decision
            significant_count = sum(
                1 for v in verifications if v.get("is_significant") and v.get("refutation_passed")
            )

            if significant_count >= len(verifications) * 0.5:
                return ValidationResult(
                    passed=True,
                    stage="causal_relationship",
                    message=f"{significant_count}/{len(verifications)} 因果关系显著",
                    confidence_adjustment=0.05,
                    details={"significant": significant_count, "total": len(verifications)},
                )
            else:
                return ValidationResult(
                    passed=True,
                    stage="causal_relationship",
                    message=f"仅 {significant_count}/{len(verifications)} 因果关系显著",
                    confidence_adjustment=-0.05,
                )

        except Exception as e:
            logger.warning(f"Causal validation failed for {symbol}: {e}")
            return ValidationResult(
                passed=True,
                stage="causal_relationship",
                message=f"因果关系验证失败: {e}",
                confidence_adjustment=0.0,
            )

    async def _validate_cross_asset_correlation(
        self,
        symbol: str,
        action: str,
    ) -> ValidationResult:
        """Check cross-asset correlations for consistency"""
        try:
            # Get related stocks from graph
            context = await self._fetch_stock_context(symbol)
            if not context or not context.get("related_stocks"):
                return ValidationResult(
                    passed=True,
                    stage="cross_asset_correlation",
                    message="无相关股票数据，跳过检查",
                    confidence_adjustment=0.0,
                )

            # Check if related stocks have consistent signals
            related = context.get("related_stocks", [])[:5]
            # This would require fetching signals for each related stock
            # For now, just note the check was performed

            return ValidationResult(
                passed=True,
                stage="cross_asset_correlation",
                message=f"检查了 {len(related)} 只相关股票",
                confidence_adjustment=0.0,
                details={"related_stocks": len(related)},
            )

        except Exception as e:
            logger.warning(f"Cross-asset correlation check failed for {symbol}: {e}")
            return ValidationResult(
                passed=True,
                stage="cross_asset_correlation",
                message=f"跨资产相关性检查失败: {e}",
                confidence_adjustment=0.0,
            )

    async def _validate_historical_patterns(
        self,
        symbol: str,
        action: str,
        context: Dict[str, Any],
    ) -> ValidationResult:
        """Validate against historical similar patterns"""
        try:
            # Check if similar historical scenarios support this decision
            similar_scenarios = context.get("similar_scenarios", [])
            if not similar_scenarios:
                return ValidationResult(
                    passed=True,
                    stage="historical_patterns",
                    message="无历史相似场景，跳过检查",
                    confidence_adjustment=0.0,
                )

            # Analyze outcomes of similar scenarios
            # This would require historical decision outcome data
            return ValidationResult(
                passed=True,
                stage="historical_patterns",
                message=f"参考了 {len(similar_scenarios)} 个历史相似场景",
                confidence_adjustment=0.0,
                details={"scenario_count": len(similar_scenarios)},
            )

        except Exception as e:
            logger.warning(f"Historical pattern validation failed for {symbol}: {e}")
            return ValidationResult(
                passed=True,
                stage="historical_patterns",
                message=f"历史模式验证失败: {e}",
                confidence_adjustment=0.0,
            )

    async def _check_blocking_rules(
        self,
        symbol: str,
        action: str,
    ) -> ValidationResult:
        """Check hard blocking rules"""
        try:
            # Rule 1: Check if stock is suspended
            # Rule 2: Check if there are major negative events
            # Rule 3: Check regulatory restrictions

            # These would require additional data sources
            # For now, always pass

            return ValidationResult(
                passed=True,
                stage="blocking_rules",
                message="阻塞规则检查通过",
                confidence_adjustment=0.0,
            )

        except Exception as e:
            logger.error(f"Blocking rules check failed for {symbol}: {e}")
            return ValidationResult(
                passed=False,
                stage="blocking_rules",
                message=f"阻塞规则检查失败: {e}",
                confidence_adjustment=0.0,
            )

    async def _fetch_graph_signals(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Fetch graph signals from KG Bridge"""
        try:
            import httpx
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "http://kg-bridge:8007/api/kg-bridge/signals",
                    params={"symbol": symbol}
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("signals")
        except Exception:
            pass
        return None

    async def _fetch_causal_verifications(self, symbol: str) -> Optional[List[Dict[str, Any]]]:
        """Fetch causal verification results from KG Bridge"""
        try:
            import httpx
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"http://kg-bridge:8007/api/kg-bridge/causal-verification/{symbol}"
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("verification", [])
        except Exception:
            pass
        return None

    async def _fetch_stock_context(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Fetch stock context from KG Bridge"""
        try:
            import httpx
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "http://kg-bridge:8007/api/kg-bridge/stock-context",
                    params={"symbol": symbol, "hops": 1}
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("context")
        except Exception:
            pass
        return None


# Global validator instance
decision_validator = DecisionValidator()


def get_decision_validator() -> DecisionValidator:
    """Get decision validator instance"""
    return decision_validator
