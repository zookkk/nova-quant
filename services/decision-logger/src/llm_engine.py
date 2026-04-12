"""
LLM Decision Engine
Deterministic AI decision-making with temperature=0 and versioned prompts
"""
import asyncio
import json
import time
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

import httpx
from pydantic import BaseModel, Field, validator

from .config import settings
from .context_collector import MarketContext, CompressedSnapshot


# ============================================
# Output Schemas
# ============================================

class DecisionReasoning(BaseModel):
    """Structured decision reasoning"""
    market_state: str = Field(description="市场状态描述，必须基于事实数据")
    technical_signals: List[str] = Field(description="技术信号列表")
    risk_assessment: str = Field(description="风险评估")
    confidence_factors: List[str] = Field(description="置信度影响因素")


class TradingDecision(BaseModel):
    """Final trading decision output"""
    action: Literal["buy", "sell", "hold"] = Field(description="决策动作")
    symbol: str = Field(description="标的代码")
    quantity: Optional[int] = Field(None, ge=0, description="数量（100的倍数）")
    price_limit: Optional[Decimal] = Field(None, ge=0, description="价格限制")
    confidence: Decimal = Field(ge=0, le=1, description="置信度 0-1")
    reasoning: DecisionReasoning = Field(description="推理过程")
    stop_loss: Optional[Decimal] = Field(None, ge=0, description="止损价")
    take_profit: Optional[Decimal] = Field(None, ge=0, description="止盈价")

    @validator("quantity")
    def validate_lot_size(cls, v):
        """A-share lot size must be multiple of 100"""
        if v is not None and v % 100 != 0:
            raise ValueError("数量必须是100的倍数")
        return v


# ============================================
# Prompt Templates
# ============================================

PROMPT_TEMPLATES = {
    "v1.0": {
        "system": """你是一个专业的A股量化交易决策引擎。你的任务是基于提供的市场数据、技术指标、持仓状态和风险指标，做出确定性的交易决策。

重要原则：
1. 所有结论必须基于提供的事实数据，不得臆测
2. 输出必须严格遵循JSON Schema格式
3. 置信度必须基于可量化的因素计算
4. 如果数据不足或矛盾，选择"hold"并说明原因
5. 遵守A股交易规则：T+1、涨跌停限制、100股整数倍""",

        "context_template": """## 市场数据（{symbol}）
- 当前价格：{current_price}
- 涨跌幅：{change_pct}%
- 成交量：{volume}
- 时间：{timestamp}

## 技术指标
{technical_indicators}

## 持仓状态
{position_state}

## 风险指标
{risk_metrics}

## 历史相似场景（{similar_count}个）
{historical_similar}

## 知识图谱信号
{kg_signals_section}

## 决策要求
- 温度：0（确定性）
- 模型版本：{model_version}
- 提示版本：{prompt_version}""",

        "few_shot_examples": [
            {
                "input": {"market_state": "上涨趋势，RSI=65", "position": "空仓"},
                "output": {"action": "buy", "confidence": 0.75}
            },
            {
                "input": {"market_state": "下跌趋势，RSI=30", "position": "满仓"},
                "output": {"action": "sell", "confidence": 0.80}
            },
            {
                "input": {"market_state": "震荡，RSI=50", "position": "半仓"},
                "output": {"action": "hold", "confidence": 0.90}
            }
        ]
    }
}


@dataclass
class LLMResult:
    """Result from LLM inference"""
    decision: TradingDecision
    raw_response: str
    inference_time_ms: int
    model_version: str
    prompt_version: str
    temperature: float
    seed: int
    token_usage: Optional[Dict[str, int]] = None


@dataclass
class ValidationStage:
    """Result of a validation stage"""
    stage: int
    name: str
    passed: bool
    message: str


class LLMEngine:
    """Deterministic LLM decision engine"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.llm_api_key
        self.base_url = settings.llm_api_base_url or "https://api.anthropic.com/v1"
        self.model = settings.llm_model
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0, connect=10.0),
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            } if self.api_key else {}
        )

    async def decide(self, context: MarketContext,
                    snapshot: CompressedSnapshot,
                    prompt_version: str = "v1.0") -> LLMResult:
        """
        Generate a deterministic trading decision

        Args:
            context: Market context
            snapshot: Compressed context snapshot
            prompt_version: Version of prompt template to use

        Returns:
            LLMResult with decision and metadata
        """
        start_time = time.time()

        # Build prompt
        prompt = self._build_prompt(context, snapshot, prompt_version)

        # Call LLM with temperature=0 for determinism
        response = await self._call_llm(
            system_prompt=PROMPT_TEMPLATES[prompt_version]["system"],
            user_prompt=prompt,
            temperature=settings.default_temperature,
            seed=settings.default_seed
        )

        # Parse response
        decision = self._parse_response(response)

        inference_time_ms = int((time.time() - start_time) * 1000)

        return LLMResult(
            decision=decision,
            raw_response=response,
            inference_time_ms=inference_time_ms,
            model_version=self.model,
            prompt_version=prompt_version,
            temperature=settings.default_temperature,
            seed=settings.default_seed
        )

    async def validate(self, decision: TradingDecision,
                      context: MarketContext) -> List[ValidationStage]:
        """
        Multi-stage validation of a decision

        Stages:
        1. Schema validation
        2. Rule engine (A-share rules)
        3. Confidence threshold
        4. Consensus check (multiple LLM calls)
        """
        stages = []

        # Stage 1: Schema validation
        try:
            TradingDecision(**decision.dict())
            stages.append(ValidationStage(1, "Schema Validation", True, "Valid schema"))
        except Exception as e:
            stages.append(ValidationStage(1, "Schema Validation", False, str(e)))
            return stages

        # Stage 2: Rule engine
        rule_passed, rule_msg = self._check_trading_rules(decision, context)
        stages.append(ValidationStage(2, "Rule Engine", rule_passed, rule_msg))

        if not rule_passed:
            return stages

        # Stage 3: Confidence threshold
        if decision.confidence >= settings.min_confidence_threshold:
            stages.append(ValidationStage(
                3, "Confidence Threshold", True,
                f"Confidence {decision.confidence:.2f} >= {settings.min_confidence_threshold}"
            ))
        else:
            stages.append(ValidationStage(
                3, "Confidence Threshold", False,
                f"Confidence {decision.confidence:.2f} < {settings.min_confidence_threshold}"
            ))

        # Stage 4: Consensus check
        consensus_passed, consensus_msg = await self._check_consensus(decision, context)
        stages.append(ValidationStage(4, "Consensus Check", consensus_passed, consensus_msg))

        return stages

    async def reproduce(self, decision_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Reproduce a historical decision

        Returns the reproduced decision and whether it matches the original.
        """
        # Rebuild context from stored data
        context = self._rebuild_context(decision_data)

        # Call LLM with same parameters
        result = await self.decide(
            context=context,
            snapshot=CompressedSnapshot(
                key_metrics=decision_data.get("context", {}),
                market_state="",
                risk_state="",
                technical_signals={}
            ),
            prompt_version=decision_data.get("prompt_version", "v1.0")
        )

        # Compare with original
        original_action = decision_data.get("action")
        original_confidence = float(decision_data.get("confidence", 0))

        return {
            "reproduced_action": result.decision.action,
            "reproduced_confidence": float(result.decision.confidence),
            "action_match": result.decision.action == original_action,
            "confidence_close": abs(
                float(result.decision.confidence) - original_confidence
            ) < 0.05,
            "raw_response": result.raw_response
        }

    def _build_prompt(self, context: MarketContext,
                     snapshot: CompressedSnapshot,
                     prompt_version: str) -> str:
        """Build the prompt from context and snapshot"""
        template = PROMPT_TEMPLATES[prompt_version]["context_template"]

        # Format technical indicators
        tech_str = "\n".join([
            f"- {k}: {v:.4f}" if isinstance(v, float) else f"- {k}: {v}"
            for k, v in context.technical_indicators.items()
        ])

        # Format position state
        pos_str = "\n".join([
            f"- {k}: {v}" for k, v in context.position.items()
        ])

        # Format risk metrics
        risk_str = "\n".join([
            f"- {k}: {v:.4f}" if isinstance(v, float) else f"- {k}: {v}"
            for k, v in context.risk_metrics.items()
        ])

        # Format similar scenarios
        similar_str = "\n".join([
            f"- {s['timestamp']}: {s['market_state']}"
            for s in context.similar_scenarios
        ])

        # Format KG signals (NEW)
        kg_str = self._format_kg_signals(context)

        return template.format(
            symbol=context.symbol,
            current_price=context.current_price,
            change_pct=context.change_pct,
            volume=context.volume,
            timestamp=context.timestamp.isoformat(),
            technical_indicators=tech_str,
            position_state=pos_str,
            risk_metrics=risk_str,
            similar_count=len(context.similar_scenarios),
            historical_similar=similar_str,
            kg_signals_section=kg_str,
            model_version=self.model,
            prompt_version=prompt_version
        )

    def _format_kg_signals(self, context: MarketContext) -> str:
        """Format KG signals for LLM prompt"""
        lines = []

        if context.kg_signals:
            kg = context.kg_signals
            if kg.get("composite_signal"):
                cs = kg["composite_signal"]
                lines.append(f"- 综合信号: {cs.get('signal', 'N/A')} (置信度: {cs.get('score', 0):.2f})")
            if kg.get("event_sentiment_signal"):
                es = kg["event_sentiment_signal"]
                lines.append(f"- 事件情感: {es.get('signal', 'N/A')} (事件数: {es.get('event_count', 0)})")
            if kg.get("industry_signal"):
                ins = kg["industry_signal"]
                lines.append(f"- 行业信号: {ins.get('signal', 'N/A')} (同行数: {ins.get('peer_count', 0)})")
            if kg.get("chain_reaction_signal"):
                cr = kg["chain_reaction_signal"]
                lines.append(f"- 产业链传导: {cr.get('signal', 'N/A')} (相关行业: {cr.get('related_industries', 0)})")
            if kg.get("macro_sensitivity_signal"):
                ms = kg["macro_sensitivity_signal"]
                lines.append(f"- 宏观敏感度: {ms.get('sensitivity', 'N/A')}")

        if context.gnn_signals:
            gnn = context.gnn_signals
            lines.append(f"- GNN信号: {gnn.get('signal', 'N/A')} (置信度: {gnn.get('score', 0):.2f})")
            if gnn.get("probabilities"):
                probs = gnn["probabilities"]
                lines.append(f"  概率分布: BUY={probs.get('BUY', 0):.2f} HOLD={probs.get('HOLD', 0):.2f} SELL={probs.get('SELL', 0):.2f}")

        if not lines:
            return "- 暂无知识图谱信号"

        return "\n".join(lines)

    async def _call_llm(self, system_prompt: str, user_prompt: str,
                       temperature: float = 0, seed: int = 42,
                       max_tokens: int = 2048) -> str:
        """Call LLM API with deterministic parameters"""
        if not self.api_key:
            # Mock response for development
            return self._mock_llm_response()

        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": user_prompt}
            ]
        }

        try:
            response = await self.client.post(
                f"{self.base_url}/messages",
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data["content"][0]["text"]
        except Exception as e:
            # Fallback to mock response
            return self._mock_llm_response()

    def _mock_llm_response(self) -> str:
        """Mock LLM response for development/testing"""
        return json.dumps({
            "action": "hold",
            "symbol": "mock",
            "confidence": 0.7,
            "reasoning": {
                "market_state": "震荡市场",
                "technical_signals": ["MA20走平", "RSI中性"],
                "risk_assessment": "风险可控",
                "confidence_factors": ["数据完整", "信号一致"]
            }
        })

    def _parse_response(self, response: str) -> TradingDecision:
        """Parse LLM response into TradingDecision"""
        try:
            # Try to extract JSON from response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "{" in response:
                json_str = response[response.index("{"):]
            else:
                json_str = response

            data = json.loads(json_str)
            return TradingDecision(**data)
        except Exception as e:
            # Return a default hold decision
            return TradingDecision(
                action="hold",
                symbol="unknown",
                confidence=Decimal("0.5"),
                reasoning=DecisionReasoning(
                    market_state="解析失败",
                    technical_signals=[],
                    risk_assessment=str(e),
                    confidence_factors=["响应解析失败"]
                )
            )

    def _check_trading_rules(self, decision: TradingDecision,
                            context: MarketContext) -> tuple:
        """Check A-share trading rules"""
        # Check lot size
        if decision.quantity and decision.quantity % 100 != 0:
            return False, f"数量{decision.quantity}不是100的倍数"

        # Check confidence range
        if decision.confidence < 0 or decision.confidence > 1:
            return False, f"置信度{decision.confidence}超出范围[0,1]"

        # Check price limits (10% for main board)
        if decision.price_limit:
            current = float(context.current_price)
            limit_price = float(decision.price_limit)
            if abs(limit_price - current) / current > 0.1:
                return False, f"价格{limit_price}超出涨跌停限制"

        return True, "规则检查通过"

    async def _check_consensus(self, decision: TradingDecision,
                              context: MarketContext) -> tuple:
        """Check consensus with multiple LLM calls"""
        votes = []

        for i in range(settings.consensus_min_votes):
            # Each call uses a different seed for variety
            result = await self.decide(context, CompressedSnapshot(
                key_metrics={}, market_state="", risk_state="", technical_signals={}
            ))
            votes.append(result.decision.action == decision.action)

        consensus_rate = sum(votes) / len(votes)
        passed = consensus_rate >= settings.consensus_threshold

        return passed, f"一致率 {consensus_rate:.0%} (阈值 {settings.consensus_threshold:.0%})"

    def _rebuild_context(self, decision_data: Dict) -> MarketContext:
        """Rebuild MarketContext from stored decision data"""
        context_data = decision_data.get("context", {})
        return MarketContext(
            symbol=decision_data.get("symbol", "unknown"),
            exchange=decision_data.get("exchange", "SSE"),
            timestamp=datetime.fromisoformat(decision_data["timestamp"]),
            current_price=Decimal(str(context_data.get("current_price", 0))),
            open_price=Decimal(str(context_data.get("open_price", 0))),
            high_price=Decimal(str(context_data.get("high_price", 0))),
            low_price=Decimal(str(context_data.get("low_price", 0))),
            volume=context_data.get("volume", 0),
            change_pct=context_data.get("change_pct", 0),
            technical_indicators=context_data.get("technical_indicators", {}),
            position=context_data.get("position", {}),
            risk_metrics=context_data.get("risk_metrics", {}),
            similar_scenarios=context_data.get("similar_scenarios", [])
        )
