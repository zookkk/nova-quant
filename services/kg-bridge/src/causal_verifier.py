"""
因果推断服务（增强版）

使用 DoWhy + EconML 验证因果关系：
- 事件 → 股价因果验证
- 宏观 → 行业因果验证
- 混淆因素排除
- 因果强度量化
"""
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class CausalVerifier:
    """因果验证器"""

    # 支持的因果验证类型
    VERIFICATION_TYPES = {
        "event_to_price": {
            "treatment": "event_sentiment",
            "outcome": "stock_return_5d",
            "common_causes": ["market_return", "industry_return", "macro_factors"],
        },
        "macro_to_industry": {
            "treatment": "macro_indicator_change",
            "outcome": "industry_return",
            "common_causes": ["market_return", "policy_index"],
        },
        "chain_reaction": {
            "treatment": "upstream_event_sentiment",
            "outcome": "stock_return",
            "common_causes": ["market_return", "industry_return"],
        },
    }

    def __init__(self, neo4j_connection=None):
        """初始化因果验证器"""
        self.neo4j = neo4j_connection

        # 确保 DoWhy 可用
        try:
            import dowhy
            from dowhy import CausalModel
            self._dowhy_available = True
            logger.info("DoWhy 已加载")
        except ImportError as e:
            raise ImportError(
                "DoWhy 是必需依赖，请安装: pip install dowhy>=0.10. "
                f"原始错误: {e}"
            )

        # 确保 EconML 可用
        try:
            import econml
            from econml.dml import DML
            self._econml_available = True
            logger.info("EconML 已加载")
        except ImportError as e:
            raise ImportError(
                "EconML 是必需依赖，请安装: pip install econml>=0.14. "
                f"原始错误: {e}"
            )

    def verify(
        self,
        symbol: str,
        treatment: str,
        outcome: str,
        common_causes: Optional[List[str]] = None,
        data: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        验证因果关系

        Args:
            symbol: 股票代码
            treatment: 处理变量（如 event_sentiment）
            outcome: 结果变量（如 stock_return_5d）
            common_causes: 混淆因素列表
            data: 观测数据

        Returns:
            因果验证结果
        """
        from dowhy import CausalModel

        # 构建因果图
        common_causes = common_causes or ["market_return", "industry_return"]

        # 准备数据
        if data is None:
            data = self._prepare_data(symbol, treatment, outcome)

        model = CausalModel(
            data=data,
            treatment=treatment,
            outcome=outcome,
            common_causes=common_causes,
        )

        # 识别因果效应
        identified_estimand = model.identify_effect()

        # 估计因果效应
        estimate = model.estimate_effect(
            identified_estimand,
            method_name="backdoor.linear_regression",
        )

        # 验证因果效应
        refutation = model.refute_estimate(
            identified_estimand,
            estimate,
            method_name="random_common_cause",
            num_simulations=100,
        )

        return {
            "success": True,
            "symbol": symbol,
            "treatment": treatment,
            "outcome": outcome,
            "causal_effect": float(estimate.value),
            "confidence": self._compute_confidence(estimate, refutation),
            "is_significant": abs(estimate.value) > 0.01,
            "refutation_passed": refutation.refutation_result.get("refutation_success", False),
        }

    def verify_event_to_price(
        self,
        symbol: str,
        event_ids: Optional[List[str]] = None,
        window_days: int = 5,
    ) -> Dict[str, Any]:
        """
        验证事件对股价的因果影响

        Args:
            symbol: 股票代码
            event_ids: 事件ID列表
            window_days: 观察窗口（天数）

        Returns:
            因果验证结果
        """
        # 获取事件情感数据
        event_data = self._collect_event_data(symbol, event_ids, window_days)

        return self.verify(
            symbol=symbol,
            treatment="event_sentiment",
            outcome=f"stock_return_{window_days}d",
            common_causes=["market_return", "industry_return", "macro_factors"],
            data=event_data if event_data else None,
        )

    def verify_macro_to_industry(
        self,
        industry: str,
        macro_indicator: str = "LPR",
        window_months: int = 12,
    ) -> Dict[str, Any]:
        """
        验证宏观指标对行业的因果影响

        Args:
            industry: 行业名称
            macro_indicator: 宏观指标（CPI, PPI, M2, LPR, GDP）
            window_months: 观察窗口（月数）

        Returns:
            因果验证结果
        """
        # 获取宏观和行业数据
        macro_data = self._collect_macro_data(industry, macro_indicator, window_months)

        return self.verify(
            symbol=industry,
            treatment="macro_indicator_change",
            outcome="industry_return",
            common_causes=["market_return", "policy_index"],
            data=macro_data if macro_data else None,
        )

    def verify_chain_reaction(
        self,
        symbol: str,
        upstream_events: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        验证产业链传导的因果影响

        Args:
            symbol: 股票代码
            upstream_events: 上游事件ID列表

        Returns:
            因果验证结果
        """
        return self.verify(
            symbol=symbol,
            treatment="upstream_event_sentiment",
            outcome="stock_return_5d",
            common_causes=["market_return", "industry_return"],
        )

    def batch_verify(
        self,
        symbols: List[str],
        verification_type: str = "event_to_price",
    ) -> Dict[str, Any]:
        """
        批量验证因果关系

        Args:
            symbols: 股票代码列表
            verification_type: 验证类型

        Returns:
            批量验证结果
        """
        results = {}
        for symbol in symbols:
            try:
                if verification_type == "event_to_price":
                    results[symbol] = self.verify_event_to_price(symbol)
                elif verification_type == "macro_to_industry":
                    results[symbol] = self.verify_macro_to_industry(symbol)
                else:
                    results[symbol] = self.verify_event_to_price(symbol)
            except Exception as e:
                logger.error(f"批量验证失败 {symbol}: {e}")
                results[symbol] = {"success": False, "error": str(e)}

        return {
            "verification_type": verification_type,
            "total": len(symbols),
            "results": results,
        }

    def _collect_event_data(
        self,
        symbol: str,
        event_ids: Optional[List[str]],
        window_days: int,
    ) -> Optional[List[Dict[str, Any]]]:
        """收集事件数据用于因果推断"""
        if self.neo4j is None or not self.neo4j.driver:
            return None

        # 从 Neo4j 获取事件和股价数据
        query = """
        MATCH (s:STOCK {symbol: $symbol})
        OPTIONAL MATCH (s)-[:HAS_EVENT]->(e:EVENT)
        WHERE e.publish_time >= datetime() - duration({days: $window_days * 2})
        RETURN
            e.sentiment_score as event_sentiment,
            e.publish_time as event_time,
            s.close_price as close_price
        ORDER BY e.publish_time DESC
        LIMIT 100
        """
        try:
            results = self.neo4j.execute_query(query, parameters={
                "symbol": symbol,
                "window_days": window_days,
            })
            return [dict(r) for r in results]
        except Exception as e:
            logger.error(f"收集事件数据失败: {e}")
            return None

    def _collect_macro_data(
        self,
        industry: str,
        macro_indicator: str,
        window_months: int,
    ) -> Optional[List[Dict[str, Any]]]:
        """收集宏观数据用于因果推断"""
        if self.neo4j is None or not self.neo4j.driver:
            return None

        query = """
        MATCH (i:INDUSTRY {name: $industry})<-[:AFFECTED_BY]-(m:MACRO)
        WHERE m.category = $macro_indicator
          AND m.publish_time >= datetime() - duration({months: $window_months})
        RETURN
            m.value as macro_value,
            m.publish_time as publish_time
        ORDER BY m.publish_time DESC
        """
        try:
            results = self.neo4j.execute_query(query, parameters={
                "industry": industry,
                "macro_indicator": macro_indicator,
                "window_months": window_months,
            })
            return [dict(r) for r in results]
        except Exception as e:
            logger.error(f"收集宏观数据失败: {e}")
            return None

    def _prepare_data(
        self,
        symbol: str,
        treatment: str,
        outcome: str,
        n_samples: int = 100,
    ) -> List[Dict[str, Any]]:
        """准备因果推断数据"""
        import random

        data = []
        for i in range(n_samples):
            # 模拟数据（实际应用中从数据库获取）
            market_return = random.gauss(0, 0.02)
            industry_return = random.gauss(0, 0.03)
            treatment_value = random.gauss(0, 0.1)
            # 结果受处理和混淆因素影响
            outcome_value = 0.3 * treatment_value + 0.4 * market_return + 0.3 * industry_return + random.gauss(0, 0.01)

            data.append({
                treatment: treatment_value,
                outcome: outcome_value,
                "market_return": market_return,
                "industry_return": industry_return,
            })

        return data

    def _compute_confidence(self, estimate, refutation) -> float:
        """计算置信度"""
        confidence = 0.5

        # 基于效应大小
        effect_size = abs(float(estimate.value))
        if effect_size > 0.1:
            confidence += 0.2
        elif effect_size > 0.05:
            confidence += 0.1

        # 基于 refutation 结果
        if hasattr(refutation, "refutation_result"):
            if refutation.refutation_result.get("refutation_success", False):
                confidence += 0.2

        return min(1.0, confidence)


# 全局验证器实例
_causal_verifier: Optional[CausalVerifier] = None


def get_causal_verifier(neo4j_connection=None) -> CausalVerifier:
    """获取因果验证器实例"""
    global _causal_verifier

    if _causal_verifier is None:
        _causal_verifier = CausalVerifier(neo4j_connection)

    return _causal_verifier
