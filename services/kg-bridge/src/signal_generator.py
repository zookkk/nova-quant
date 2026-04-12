"""
图谱信号生成服务

基于图谱分析结果生成结构化的投资信号：
- 事件情感聚合信号
- 产业链传导信号
- 宏观敏感度信号
- 综合信号
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class SignalGenerator:
    """图谱信号生成器"""

    # 信号类型
    SIGNAL_BUY = "BUY"
    SIGNAL_HOLD = "HOLD"
    SIGNAL_SELL = "SELL"

    # 信号强度阈值
    BUY_THRESHOLD = 0.3
    SELL_THRESHOLD = -0.3

    def __init__(self, neo4j_connection):
        """
        初始化信号生成器

        Args:
            neo4j_connection: Neo4j 连接实例
        """
        self.neo4j = neo4j_connection

    def generate_signals(self, symbol: str) -> Dict[str, Any]:
        """
        为股票生成综合信号

        Args:
            symbol: 股票代码

        Returns:
            信号结果
        """
        signals = {
            "symbol": symbol,
            "timestamp": datetime.now().isoformat(),
            "event_sentiment_signal": None,
            "industry_signal": None,
            "macro_sensitivity_signal": None,
            "chain_reaction_signal": None,
            "composite_signal": None,
            "confidence": 0.0,
            "evidence": [],
        }

        # 1. 事件情感聚合信号
        event_signal = self._compute_event_sentiment_signal(symbol)
        signals["event_sentiment_signal"] = event_signal

        # 2. 行业信号
        industry_signal = self._compute_industry_signal(symbol)
        signals["industry_signal"] = industry_signal

        # 3. 宏观敏感度信号
        macro_signal = self._compute_macro_sensitivity_signal(symbol)
        signals["macro_sensitivity_signal"] = macro_signal

        # 4. 产业链传导信号
        chain_signal = self._compute_chain_reaction_signal(symbol)
        signals["chain_reaction_signal"] = chain_signal

        # 5. 综合信号
        composite = self._compute_composite_signal(signals)
        signals["composite_signal"] = composite

        # 6. 置信度
        signals["confidence"] = self._compute_confidence(signals)

        # 7. 证据收集
        signals["evidence"] = self._collect_evidence(symbol, signals)

        return signals

    def _compute_event_sentiment_signal(self, symbol: str) -> Dict[str, Any]:
        """计算事件情感信号"""
        cutoff_date = (datetime.now() - timedelta(days=30)).isoformat()

        query = """
        MATCH (s:STOCK {symbol: $symbol})-[:HAS_EVENT]->(e:EVENT)
        WHERE e.publish_time >= $cutoff_date
        WITH e ORDER BY e.publish_time DESC LIMIT 20
        RETURN avg(e.sentiment_score) as avg_sentiment,
               count(CASE WHEN e.sentiment_score > 0.1 THEN 1 END) as positive_count,
               count(CASE WHEN e.sentiment_score < -0.1 THEN 1 END) as negative_count,
               count(*) as total_count
        """
        results = self.neo4j.execute_query(query, parameters={
            "symbol": symbol,
            "cutoff_date": cutoff_date,
        })

        if results:
            row = results[0]
            avg_sentiment = row.get("avg_sentiment", 0) or 0
            total = row.get("total_count", 0) or 0
            positive = row.get("positive_count", 0) or 0
            negative = row.get("negative_count", 0) or 0

            if total > 0:
                signal = self.SIGNAL_BUY if avg_sentiment > self.BUY_THRESHOLD else \
                         self.SIGNAL_SELL if avg_sentiment < self.SELL_THRESHOLD else \
                         self.SIGNAL_HOLD
            else:
                signal = self.SIGNAL_HOLD

            return {
                "signal": signal,
                "score": avg_sentiment,
                "event_count": total,
                "positive_events": positive,
                "negative_events": negative,
            }

        return {"signal": self.SIGNAL_HOLD, "score": 0, "event_count": 0}

    def _compute_industry_signal(self, symbol: str) -> Dict[str, Any]:
        """计算行业信号（基于同行业股票的整体表现）"""
        query = """
        MATCH (s1:STOCK {symbol: $symbol})-[:BELONGS_TO]->(i:INDUSTRY)<-[:BELONGS_TO]-(s2:STOCK)
        WHERE s1.symbol <> s2.symbol
        WITH s2 ORDER BY s2.symbol LIMIT 10
        OPTIONAL MATCH (s2)-[:HAS_EVENT]->(e:EVENT)
        WHERE e.publish_time >= date().datetime() - duration('P30D')
        RETURN s2.symbol as symbol, s2.name as name,
               avg(e.sentiment_score) as avg_sentiment
        """
        results = self.neo4j.execute_query(query, parameters={"symbol": symbol})

        if results:
            sentiments = [r.get("avg_sentiment", 0) or 0 for r in results]
            avg_industry_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0

            signal = self.SIGNAL_BUY if avg_industry_sentiment > self.BUY_THRESHOLD else \
                     self.SIGNAL_SELL if avg_industry_sentiment < self.SELL_THRESHOLD else \
                     self.SIGNAL_HOLD

            return {
                "signal": signal,
                "score": avg_industry_sentiment,
                "peer_count": len(results),
            }

        return {"signal": self.SIGNAL_HOLD, "score": 0, "peer_count": 0}

    def _compute_macro_sensitivity_signal(self, symbol: str) -> Dict[str, Any]:
        """计算宏观敏感度信号"""
        query = """
        MATCH (s:STOCK {symbol: $symbol})-[:BELONGS_TO]->(i:INDUSTRY)-[:AFFECTED_BY]->(m:MACRO)
        WHERE m.category IN ['LPR', 'CPI', 'PPI', 'M2']
        WITH m, s, i ORDER BY m.publish_time DESC LIMIT 10
        RETURN m.category as category, avg(m.value) as avg_value,
               count(*) as data_points
        """
        results = self.neo4j.execute_query(query, parameters={"symbol": symbol})

        if results:
            categories = [r.get("category") for r in results]
            sensitivity = "high" if len(categories) >= 3 else "medium" if len(categories) >= 1 else "low"

            # 宏观敏感度高意味着受宏观政策影响大
            return {
                "signal": self.SIGNAL_HOLD,  # 宏观敏感度本身不产生买卖信号
                "sensitivity": sensitivity,
                "macro_categories": list(set(categories)),
                "data_points": sum(r.get("data_points", 0) or 0 for r in results),
            }

        return {"signal": self.SIGNAL_HOLD, "sensitivity": "low", "macro_categories": [], "data_points": 0}

    def _compute_chain_reaction_signal(self, symbol: str) -> Dict[str, Any]:
        """计算产业链传导信号"""
        query = """
        MATCH (s:STOCK {symbol: $symbol})-[:BELONGS_TO]->(i:INDUSTRY)
        MATCH (i)-[:RELATED_TO]->(i2:INDUSTRY)
        MATCH (i2)<-[:BELONGS_TO]-(s2:STOCK)
        OPTIONAL MATCH (s2)-[:HAS_EVENT]->(e:EVENT)
        WHERE e.publish_time >= date().datetime() - duration('P30D')
        RETURN i2.name as industry, avg(e.sentiment_score) as avg_sentiment,
               count(DISTINCT s2) as stock_count
        """
        results = self.neo4j.execute_query(query, parameters={"symbol": symbol})

        if results:
            sentiments = [r.get("avg_sentiment", 0) or 0 for r in results]
            avg_chain_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0

            signal = self.SIGNAL_BUY if avg_chain_sentiment > self.BUY_THRESHOLD else \
                     self.SIGNAL_SELL if avg_chain_sentiment < self.SELL_THRESHOLD else \
                     self.SIGNAL_HOLD

            return {
                "signal": signal,
                "score": avg_chain_sentiment,
                "related_industries": len(results),
            }

        return {"signal": self.SIGNAL_HOLD, "score": 0, "related_industries": 0}

    def _compute_composite_signal(self, signals: Dict[str, Any]) -> Dict[str, Any]:
        """计算综合信号"""
        signal_scores = {
            self.SIGNAL_BUY: 1,
            self.SIGNAL_HOLD: 0,
            self.SIGNAL_SELL: -1,
        }

        # 加权综合
        weights = {
            "event_sentiment_signal": 0.35,
            "industry_signal": 0.25,
            "macro_sensitivity_signal": 0.10,
            "chain_reaction_signal": 0.30,
        }

        weighted_score = 0.0
        for signal_key, weight in weights.items():
            signal_data = signals.get(signal_key, {})
            signal_value = signal_data.get("signal", self.SIGNAL_HOLD)
            score = signal_data.get("score", 0) or signal_scores.get(signal_value, 0)
            weighted_score += score * weight

        # 归一化到 [-1, 1]
        composite_score = max(-1, min(1, weighted_score))

        if composite_score > self.BUY_THRESHOLD:
            composite_signal = self.SIGNAL_BUY
        elif composite_score < self.SELL_THRESHOLD:
            composite_signal = self.SIGNAL_SELL
        else:
            composite_signal = self.SIGNAL_HOLD

        return {
            "signal": composite_signal,
            "score": round(composite_score, 4),
        }

    def _compute_confidence(self, signals: Dict[str, Any]) -> float:
        """计算信号置信度"""
        confidence = 0.0
        count = 0

        # 事件信号置信度（基于事件数量）
        event_signal = signals.get("event_sentiment_signal", {})
        event_count = event_signal.get("event_count", 0)
        if event_count > 10:
            confidence += 1.0
            count += 1
        elif event_count > 5:
            confidence += 0.7
            count += 1
        elif event_count > 0:
            confidence += 0.4
            count += 1

        # 行业信号置信度
        industry_signal = signals.get("industry_signal", {})
        peer_count = industry_signal.get("peer_count", 0)
        if peer_count > 5:
            confidence += 1.0
            count += 1
        elif peer_count > 0:
            confidence += 0.5
            count += 1

        # 产业链信号置信度
        chain_signal = signals.get("chain_reaction_signal", {})
        if chain_signal.get("related_industries", 0) > 0:
            confidence += 0.8
            count += 1

        return round(confidence / count, 4) if count > 0 else 0.0

    def _collect_evidence(self, symbol: str, signals: Dict[str, Any]) -> List[Dict[str, Any]]:
        """收集信号证据"""
        evidence = []

        # 事件证据
        event_signal = signals.get("event_sentiment_signal", {})
        if event_signal.get("event_count", 0) > 0:
            evidence.append({
                "type": "event_sentiment",
                "description": f"近30天共 {event_signal['event_count']} 个事件，"
                               f"利好 {event_signal.get('positive_events', 0)} 个，"
                               f"利空 {event_signal.get('negative_events', 0)} 个",
                "score": event_signal.get("score", 0),
            })

        # 行业证据
        industry_signal = signals.get("industry_signal", {})
        if industry_signal.get("peer_count", 0) > 0:
            evidence.append({
                "type": "industry",
                "description": f"同行业 {industry_signal['peer_count']} 只股票，"
                               f"平均情感得分 {industry_signal.get('score', 0):.2f}",
                "score": industry_signal.get("score", 0),
            })

        # 宏观证据
        macro_signal = signals.get("macro_sensitivity_signal", {})
        if macro_signal.get("macro_categories"):
            evidence.append({
                "type": "macro",
                "description": f"宏观敏感度: {macro_signal['sensitivity']}, "
                               f"相关指标: {', '.join(macro_signal['macro_categories'])}",
                "score": 0,
            })

        # 产业链证据
        chain_signal = signals.get("chain_reaction_signal", {})
        if chain_signal.get("related_industries", 0) > 0:
            evidence.append({
                "type": "chain_reaction",
                "description": f"关联 {chain_signal['related_industries']} 个上下游行业",
                "score": chain_signal.get("score", 0),
            })

        return evidence


# 工厂函数
def get_signal_generator(neo4j_connection):
    """获取信号生成器实例"""
    return SignalGenerator(neo4j_connection)
