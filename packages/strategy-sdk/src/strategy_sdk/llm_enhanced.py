"""
LLM Enhanced Strategy Framework
Combines Mode 2 (Confidence Adjustment), Mode 3 (Ensemble), and Mode 4 (Regime Detection)
"""
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Type
import json

from .base import StrategyContext
from .strategy import BaseStrategy
from .data import Bar, DataFeed


# ============================================
# Enums and Data Classes
# ============================================

class MarketRegime(Enum):
    """Market regime types"""
    TRENDING_UP = "trending_up"
    TRENDING_DOWN = "trending_down"
    RANGING = "ranging"
    HIGH_VOLATILITY = "high_volatility"
    LOW_VOLATILITY = "low_volatility"
    TRANSITIONING = "transitioning"


@dataclass
class RegimeResult:
    """Market regime detection result"""
    regime: MarketRegime
    confidence: float
    evidence: Dict[str, float]
    secondary_regime: Optional[MarketRegime] = None


@dataclass
class StrategySignal:
    """Signal from an individual strategy"""
    strategy_name: str
    action: Literal["buy", "sell", "hold"]
    confidence: float
    quantity: Optional[int] = None
    reasoning: str = ""
    metadata: Dict = field(default_factory=dict)


@dataclass
class EnsembleDecision:
    """Ensemble decision from multiple strategies"""
    action: Literal["buy", "sell", "hold"]
    confidence: float
    contributing_strategies: List[str]
    strategy_weights: Dict[str, float]
    reasoning: str


@dataclass
class FinalSignal:
    """Final adjusted signal"""
    action: Literal["buy", "sell", "hold"]
    confidence: float
    quantity: int
    regime: MarketRegime
    reasoning: str
    adjustments: Dict[str, float] = field(default_factory=dict)


@dataclass
class LLMEnhancedConfig:
    """Configuration for LLM enhanced strategies"""
    # Mode 4: Regime detection
    regime_min_confidence: float = 0.6

    # Mode 3: Ensemble
    ensemble_min_strategies: int = 2
    ensemble_consensus_threshold: float = 0.7

    # Mode 2: Confidence adjustment
    max_position_pct: float = 0.3
    min_confidence: float = 0.4

    # Position sizing
    base_position_pct: float = 0.1  # 10% base position

    # Regime-specific weights
    regime_weights: Dict[str, float] = field(default_factory=lambda: {
        "trending_up": 1.2,
        "trending_down": 0.8,
        "ranging": 1.0,
        "high_volatility": 0.7,
        "low_volatility": 1.1,
        "transitioning": 0.9
    })


# ============================================
# Mode 4: Market Regime Detector
# ============================================

class MarketRegimeDetector:
    """
    Mode 4: Detects market regime using technical indicators
    and optional LLM classification
    """

    REGIME_DEFINITIONS = {
        MarketRegime.TRENDING_UP: {
            "description": "上涨趋势",
            "conditions": {
                "price_above_ma20": True,
                "price_above_ma50": True,
                "ma20_above_ma50": True,
                "rsi_range": (50, 70)
            }
        },
        MarketRegime.TRENDING_DOWN: {
            "description": "下跌趋势",
            "conditions": {
                "price_above_ma20": False,
                "price_above_ma50": False,
                "ma20_above_ma50": False,
                "rsi_range": (30, 50)
            }
        },
        MarketRegime.RANGING: {
            "description": "震荡",
            "conditions": {
                "price_near_ma20": True,
                "bollinger_narrow": True,
                "rsi_range": (40, 60)
            }
        },
        MarketRegime.HIGH_VOLATILITY: {
            "description": "高波动",
            "conditions": {
                "atr_elevated": True,
                "bollinger_wide": True,
                "intraday_range": 0.03
            }
        },
        MarketRegime.LOW_VOLATILITY: {
            "description": "低波动",
            "conditions": {
                "atr_low": True,
                "bollinger_narrow": True,
                "intraday_range": 0.01
            }
        },
        MarketRegime.TRANSITIONING: {
            "description": "状态转换",
            "conditions": {
                "mixed_signals": True,
                "ma_entangled": True,
                "rsi_range": (45, 55)
            }
        }
    }

    def __init__(self):
        pass

    def detect(self, indicators: Dict[str, float],
              price_data: Dict[str, float]) -> RegimeResult:
        """
        Detect market regime from technical indicators

        Args:
            indicators: Technical indicators (MA, RSI, MACD, ATR, etc.)
            price_data: Price data (open, high, low, close)

        Returns:
            RegimeResult with detected regime and confidence
        """
        scores = {}

        for regime, definition in self.REGIME_DEFINITIONS.items():
            score = self._calculate_regime_score(regime, definition, indicators, price_data)
            scores[regime] = score

        # Find highest scoring regime
        primary_regime = max(scores, key=scores.get)
        primary_score = scores[primary_regime]

        # Check for secondary regime (transitioning)
        sorted_scores = sorted(scores.values(), reverse=True)
        secondary_regime = None
        if len(sorted_scores) > 1 and sorted_scores[0] - sorted_scores[1] < 0.15:
            secondary_regime = list(scores.keys())[1]

        # Low confidence → transitioning
        if primary_score < 0.5:
            primary_regime = MarketRegime.TRANSITIONING
            primary_score = 0.5

        return RegimeResult(
            regime=primary_regime,
            confidence=primary_score,
            evidence={k: v for k, v in indicators.items()},
            secondary_regime=secondary_regime
        )

    def _calculate_regime_score(self, regime: MarketRegime,
                               definition: Dict,
                               indicators: Dict[str, float],
                               price_data: Dict[str, float]) -> float:
        """Calculate score for a specific regime"""
        score = 0.0
        conditions = definition["conditions"]

        # Price vs MA checks
        if "price_above_ma20" in conditions:
            price_vs_ma20 = (price_data.get("close", 0) - indicators.get("ma_20", 0)) / indicators.get("ma_20", 1)
            if conditions["price_above_ma20"]:
                score += 0.25 if price_vs_ma20 > 0.02 else 0.1 if price_vs_ma20 > 0 else 0
            else:
                score += 0.25 if price_vs_ma20 < -0.02 else 0.1 if price_vs_ma20 < 0 else 0

        if "price_above_ma50" in conditions:
            price_vs_ma50 = (price_data.get("close", 0) - indicators.get("ma_50", 0)) / indicators.get("ma_50", 1)
            if conditions["price_above_ma50"]:
                score += 0.2 if price_vs_ma50 > 0.02 else 0.1 if price_vs_ma50 > 0 else 0
            else:
                score += 0.2 if price_vs_ma50 < -0.02 else 0.1 if price_vs_ma50 < 0 else 0

        # MA crossover check
        if "ma20_above_ma50" in conditions:
            ma_diff = indicators.get("ma_20", 0) - indicators.get("ma_50", 0)
            if conditions["ma20_above_ma50"]:
                score += 0.2 if ma_diff > 0 else 0
            else:
                score += 0.2 if ma_diff < 0 else 0

        # RSI check
        if "rsi_range" in conditions:
            rsi = indicators.get("rsi_14", 50)
            low, high = conditions["rsi_range"]
            if low <= rsi <= high:
                score += 0.2
            elif low - 5 <= rsi <= high + 5:
                score += 0.1

        # ATR/volatility checks
        if "atr_elevated" in conditions:
            atr_ratio = indicators.get("atr_ratio", 1)
            if atr_ratio > 1.5:
                score += 0.2
            elif atr_ratio > 1.2:
                score += 0.1

        if "atr_low" in conditions:
            atr_ratio = indicators.get("atr_ratio", 1)
            if atr_ratio < 0.8:
                score += 0.2
            elif atr_ratio < 1.0:
                score += 0.1

        # Intraday range check
        if "intraday_range" in conditions:
            intraday = price_data.get("intraday_range", 0)
            threshold = conditions["intraday_range"]
            if intraday > threshold:
                score += 0.15

        return min(1.0, score)


# ============================================
# Mode 3: Ensemble Engine
# ============================================

class EnsembleEngine:
    """
    Mode 3: Combines signals from multiple strategies
    """

    def __init__(self):
        pass

    def combine(self, signals: List[StrategySignal],
               market_context: Dict[str, Any]) -> EnsembleDecision:
        """
        Combine multiple strategy signals into one decision

        Args:
            signals: List of signals from different strategies
            market_context: Market context data

        Returns:
            EnsembleDecision with combined action and confidence
        """
        if not signals:
            return EnsembleDecision(
                action="hold",
                confidence=1.0,
                contributing_strategies=[],
                strategy_weights={},
                reasoning="无可用信号"
            )

        if len(signals) == 1:
            return EnsembleDecision(
                action=signals[0].action,
                confidence=signals[0].confidence,
                contributing_strategies=[signals[0].strategy_name],
                strategy_weights={signals[0].strategy_name: 1.0},
                reasoning=signals[0].reasoning
            )

        # Count votes
        buy_signals = [s for s in signals if s.action == "buy"]
        sell_signals = [s for s in signals if s.action == "sell"]
        hold_signals = [s for s in signals if s.action == "hold"]

        # Weighted confidence calculation
        buy_confidence = sum(s.confidence for s in buy_signals) / max(len(buy_signals), 1)
        sell_confidence = sum(s.confidence for s in sell_signals) / max(len(sell_signals), 1)

        # Determine action
        if len(buy_signals) > len(sell_signals):
            action = "buy"
            confidence = buy_confidence * (len(buy_signals) / len(signals))
        elif len(sell_signals) > len(buy_signals):
            action = "sell"
            confidence = sell_confidence * (len(sell_signals) / len(signals))
        else:
            action = "hold"
            confidence = 0.8  # Hold by default when tied

        # Calculate strategy weights
        weights = {}
        for signal in signals:
            weights[signal.strategy_name] = signal.confidence / sum(s.confidence for s in signals)

        # Build reasoning
        reasoning = (
            f"策略信号汇总: {len(buy_signals)}买入, {len(sell_signals)}卖出, {len(hold_signals)}观望\n"
            f"买入平均置信度: {buy_confidence:.2f}\n"
            f"卖出平均置信度: {sell_confidence:.2f}"
        )

        return EnsembleDecision(
            action=action,
            confidence=confidence,
            contributing_strategies=[s.strategy_name for s in signals],
            strategy_weights=weights,
            reasoning=reasoning
        )


# ============================================
# Mode 2: Confidence Adjuster
# ============================================

class ConfidenceAdjuster:
    """
    Mode 2: Dynamically adjusts signal confidence based on
    market regime, volatility, and data quality
    """

    def __init__(self, config: LLMEnhancedConfig):
        self.config = config

    def adjust(self, signal: StrategySignal,
              regime: RegimeResult,
              market_context: Dict[str, Any]) -> FinalSignal:
        """
        Adjust signal confidence and calculate position size

        Args:
            signal: Original strategy signal
            regime: Detected market regime
            market_context: Market context data (may include kg_signals)

        Returns:
            FinalSignal with adjusted confidence and quantity
        """
        adjustments = {}

        # Regime compatibility adjustment
        regime_factor = self._regime_compatibility(signal, regime)
        adjustments["regime"] = regime_factor

        # Volatility adjustment
        volatility_factor = self._volatility_adjustment(market_context)
        adjustments["volatility"] = volatility_factor

        # Data quality adjustment
        data_quality_factor = self._data_quality_adjustment(market_context)
        adjustments["data_quality"] = data_quality_factor

        # Signal strength adjustment
        signal_strength_factor = self._signal_strength_adjustment(signal)
        adjustments["signal_strength"] = signal_strength_factor

        # KG signal agreement adjustment (NEW)
        kg_factor = self._kg_signal_agreement(signal, market_context)
        adjustments["kg_agreement"] = kg_factor

        # Calculate total adjustment
        total_adjustment = 1.0
        for factor in adjustments.values():
            total_adjustment *= factor

        # Apply adjustment
        final_confidence = signal.confidence * total_adjustment

        # Skip if below minimum confidence
        if final_confidence < self.config.min_confidence:
            return FinalSignal(
                action="hold",
                confidence=1.0,
                quantity=0,
                regime=regime.regime,
                reasoning=f"调整后置信度 {final_confidence:.2f} 低于阈值 {self.config.min_confidence}",
                adjustments=adjustments
            )

        # Calculate position size
        quantity = self._calculate_position_size(
            final_confidence,
            market_context.get("account_balance", 100000),
            market_context.get("current_price", 10)
        )

        reasoning = (
            f"原始置信度: {signal.confidence:.2f}\n"
            + "\n".join(f"{k}: {v:.2f}" for k, v in adjustments.items())
            + f"\n综合调整: {total_adjustment:.2f}\n"
            f"最终置信度: {final_confidence:.2f}"
        )

        return FinalSignal(
            action=signal.action,
            confidence=final_confidence,
            quantity=quantity,
            regime=regime.regime,
            reasoning=reasoning,
            adjustments=adjustments
        )

    def _regime_compatibility(self, signal: StrategySignal,
                             regime: RegimeResult) -> float:
        """Adjust based on regime compatibility"""
        return self.config.regime_weights.get(regime.regime.value, 1.0)

    def _volatility_adjustment(self, context: Dict) -> float:
        """Adjust based on volatility"""
        atr_ratio = context.get("atr_ratio", 1.0)
        if atr_ratio > 2.0:
            return 0.7
        elif atr_ratio > 1.5:
            return 0.85
        return 1.0

    def _data_quality_adjustment(self, context: Dict) -> float:
        """Adjust based on data quality"""
        quality = context.get("data_quality_score", 1.0)
        return max(0.5, quality)

    def _signal_strength_adjustment(self, signal: StrategySignal) -> float:
        """Adjust based on signal confidence"""
        if signal.confidence > 0.8:
            return 1.1
        elif signal.confidence < 0.5:
            return 0.9
        return 1.0

    def _calculate_position_size(self, confidence: float,
                                balance: float,
                                price: float) -> int:
        """Calculate position size using simplified Kelly criterion"""
        base_position = balance * self.config.base_position_pct
        adjusted_position = base_position * confidence

        # A-share: must be multiple of 100
        quantity = int(adjusted_position / price / 100) * 100

        # Max position limit
        max_quantity = int(balance * self.config.max_position_pct / price / 100) * 100

        return min(quantity, max_quantity)

    def _kg_signal_agreement(self, signal: StrategySignal,
                            context: Dict) -> float:
        """Adjust confidence based on KG signal agreement (NEW)"""
        kg_signals = context.get("kg_signals")
        gnn_signals = context.get("gnn_signals")

        if not kg_signals and not gnn_signals:
            return 1.0  # No KG data, no adjustment

        # Map signal actions to compare with KG signals
        action_map = {"buy": "BUY", "sell": "SELL", "hold": "HOLD"}
        signal_kg = action_map.get(signal.action, "HOLD")

        agreement_score = 0.0
        weight_total = 0.0

        # Check KG composite signal agreement
        if kg_signals and kg_signals.get("composite_signal"):
            composite = kg_signals["composite_signal"]
            kg_action = composite.get("signal", "HOLD")
            kg_score = composite.get("score", 0.5)

            if kg_action == signal_kg:
                # Agreement: boost confidence proportionally to KG confidence
                agreement_score += kg_score * 0.35  # 35% weight for composite
            elif kg_action != "HOLD" and signal_kg != "HOLD":
                # Disagreement: reduce confidence
                agreement_score -= (1 - kg_score) * 0.20  # 20% penalty
            weight_total += 0.35

        # Check GNN signal agreement
        if gnn_signals and gnn_signals.get("signal"):
            gnn_action = gnn_signals["signal"]
            gnn_score = gnn_signals.get("score", 0.5)

            if gnn_action == signal_kg:
                agreement_score += gnn_score * 0.30  # 30% weight for GNN
            elif gnn_action != "HOLD" and signal_kg != "HOLD":
                agreement_score -= (1 - gnn_score) * 0.15  # 15% penalty
            weight_total += 0.30

        # Check KG event sentiment agreement
        if kg_signals and kg_signals.get("event_sentiment_signal"):
            event_sig = kg_signals["event_sentiment_signal"]
            event_action = event_sig.get("signal", "HOLD")
            event_score = event_sig.get("score", 0.5)

            if event_action == signal_kg:
                agreement_score += event_score * 0.20  # 20% weight
            elif event_action != "HOLD" and signal_kg != "HOLD":
                agreement_score -= (1 - event_score) * 0.10
            weight_total += 0.20

        # Check KG industry signal agreement
        if kg_signals and kg_signals.get("industry_signal"):
            ind_sig = kg_signals["industry_signal"]
            ind_action = ind_sig.get("signal", "HOLD")
            ind_score = ind_sig.get("score", 0.5)

            if ind_action == signal_kg:
                agreement_score += ind_score * 0.15  # 15% weight
            elif ind_action != "HOLD" and signal_kg != "HOLD":
                agreement_score -= (1 - ind_score) * 0.10
            weight_total += 0.15

        if weight_total == 0:
            return 1.0

        # Convert agreement score to adjustment factor
        # Range: -0.5 to +0.5 -> factor 0.8 to 1.2
        normalized = agreement_score / weight_total
        factor = 1.0 + normalized

        # Clamp to reasonable range
        return max(0.8, min(1.2, factor))


# ============================================
# Unified LLM Enhanced Strategy
# ============================================

class LLMEnhancedStrategy(BaseStrategy):
    """
    Unified LLM enhanced strategy combining all three modes:
    - Mode 4: Market regime detection
    - Mode 3: Ensemble signal fusion
    - Mode 2: Confidence adjustment

    Usage:
        config = LLMEnhancedConfig()
        strategies = {
            MarketRegime.TRENDING_UP: TrendFollowingStrategy(context),
            MarketRegime.RANGING: MeanReversionStrategy(context),
            ...
        }
        enhanced = LLMEnhancedStrategy(strategies, config)
    """

    name = "LLM Enhanced Strategy"
    version = "1.0.0"

    def __init__(self, strategies: Dict[MarketRegime, BaseStrategy],
                 config: LLMEnhancedConfig):
        self.strategies = strategies
        self.config = config
        self.regime_detector = MarketRegimeDetector()
        self.ensemble_engine = EnsembleEngine()
        self.confidence_adjuster = ConfidenceAdjuster(config)
        self.last_regime: Optional[RegimeResult] = None
        self.last_decision: Optional[FinalSignal] = None

    def initialize(self):
        """Initialize all sub-strategies"""
        for strategy in self.strategies.values():
            strategy.initialize()
        self._initialized = True

    def on_bar(self, bar: Bar):
        """
        Main strategy loop

        Flow:
        1. Detect market regime (Mode 4)
        2. Select and run strategies based on regime
        3. Combine signals with ensemble (Mode 3)
        4. Adjust confidence (Mode 2)
        5. Execute final decision
        """
        # Get technical indicators
        indicators = self._get_indicators(bar)
        price_data = {
            "open": float(bar.open),
            "high": float(bar.high),
            "low": float(bar.low),
            "close": float(bar.close),
            "intraday_range": (float(bar.high) - float(bar.low)) / float(bar.open)
            if bar.open else 0
        }

        # Step 1: Detect market regime (Mode 4)
        self.last_regime = self.regime_detector.detect(indicators, price_data)
        self.notify(f"市场状态: {self.last_regime.regime.value} "
                   f"(置信度: {self.last_regime.confidence:.2f})")

        # Step 2: Select strategies based on regime
        selected_strategies = self._select_strategies(self.last_regime.regime)

        # Step 3: Generate signals from selected strategies
        signals = []
        for strategy in selected_strategies:
            # Run each strategy
            strategy.on_bar(bar)

            # Extract signal (strategies should implement get_signal())
            if hasattr(strategy, "get_signal"):
                signal = strategy.get_signal()
                if signal and signal.action != "hold":
                    signals.append(signal)

        if not signals:
            self.notify("所有策略观望，无操作")
            return

        # Step 4: Ensemble fusion (Mode 3)
        ensemble_decision = self.ensemble_engine.combine(
            signals=signals,
            market_context={"indicators": indicators, "price": price_data}
        )
        self.notify(f"元策略决策: {ensemble_decision.action} "
                   f"(置信度: {ensemble_decision.confidence:.2f})")

        # Step 5: Confidence adjustment (Mode 2)
        # Create a StrategySignal from ensemble decision
        ensemble_signal = StrategySignal(
            strategy_name="ensemble",
            action=ensemble_decision.action,
            confidence=ensemble_decision.confidence,
            reasoning=ensemble_decision.reasoning
        )

        market_context = {
            "indicators": indicators,
            "price_data": price_data,
            "atr_ratio": indicators.get("atr_ratio", 1.0),
            "data_quality_score": 1.0,
            "account_balance": self.context.cash + sum(
                self.context.positions.get(s, 0) * float(bar.close)
                for s in self.context.positions
            ),
            "current_price": float(bar.close)
        }

        self.last_decision = self.confidence_adjuster.adjust(
            signal=ensemble_signal,
            regime=self.last_regime,
            market_context=market_context
        )

        self.notify(f"最终信号: {self.last_decision.action} "
                   f"(置信度: {self.last_decision.confidence:.2f}, "
                   f"数量: {self.last_decision.quantity})")

        # Step 6: Execute decision
        if self.last_decision.action == "buy" and self.last_decision.quantity > 0:
            self.context.buy(
                self.context.symbol,
                self.context.exchange,
                self.last_decision.quantity,
                float(bar.close)
            )
        elif self.last_decision.action == "sell" and self.last_decision.quantity > 0:
            self.context.sell(
                self.context.symbol,
                self.context.exchange,
                self.last_decision.quantity,
                float(bar.close)
            )

    def _select_strategies(self, regime: MarketRegime) -> List[BaseStrategy]:
        """Select strategies based on market regime"""
        strategies = []

        # Primary strategy for current regime
        if regime in self.strategies:
            strategies.append(self.strategies[regime])

        # If transitioning, run all strategies (ensemble will decide)
        if regime == MarketRegime.TRANSITIONING:
            strategies.extend(self.strategies.values())

        return strategies

    def _get_indicators(self, bar: Bar) -> Dict[str, float]:
        """Calculate technical indicators from bar data"""
        # In production, these would be pre-calculated
        return {
            "ma_20": float(bar.close),  # Placeholder
            "ma_50": float(bar.close) * 0.99,  # Placeholder
            "rsi_14": 50.0,  # Placeholder
            "macd": 0.0,  # Placeholder
            "atr_ratio": 1.0,  # Placeholder
        }

    def get_decision_data(self) -> Optional[Dict[str, Any]]:
        """Get the last decision data for logging"""
        if not self.last_decision or not self.last_regime:
            return None

        return {
            "action": self.last_decision.action,
            "confidence": self.last_decision.confidence,
            "quantity": self.last_decision.quantity,
            "regime": self.last_regime.regime.value,
            "regime_confidence": self.last_regime.confidence,
            "reasoning": self.last_decision.reasoning,
            "adjustments": self.last_decision.adjustments,
            "evidence": self.last_regime.evidence
        }


# ============================================
# Exports
# ============================================

__all__ = [
    "MarketRegime",
    "RegimeResult",
    "StrategySignal",
    "EnsembleDecision",
    "FinalSignal",
    "LLMEnhancedConfig",
    "MarketRegimeDetector",
    "EnsembleEngine",
    "ConfidenceAdjuster",
    "LLMEnhancedStrategy",
]
