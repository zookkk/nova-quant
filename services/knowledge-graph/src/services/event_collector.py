"""
事件数据采集服务（增强版）

从 AKShare 等数据源采集股票相关事件：财报、公告、新闻、舆情、研报、龙虎榜、大宗交易
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging

import httpx
import pandas as pd

logger = logging.getLogger(__name__)


class EventCollector:
    """事件数据采集器"""

    def __init__(self):
        self.timeout = httpx.Timeout(30.0)

    def collect_financial_reports(
        self,
        symbol: Optional[str] = None,
        start_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """采集财报事件"""
        events = []
        try:
            import akshare as ak

            # 采集财报披露情况
            df = ak.stock_financial_report_sina(symbol=symbol or "601398")
            if df is not None and not df.empty:
                for _, row in df.head(limit).iterrows():
                    # 简单情感分析：基于财报类型
                    report_type = str(row.get("report_type", ""))
                    sentiment = 0.0
                    if "盈利" in report_type or "增长" in report_type or "预增" in report_type:
                        sentiment = 0.3
                    elif "亏损" in report_type or "下降" in report_type or "预减" in report_type:
                        sentiment = -0.3

                    events.append({
                        "type": "financial_report",
                        "title": f"{row.get('symbol', symbol)} 财报披露",
                        "content": str(row.to_dict()),
                        "publish_time": row.get("date", datetime.now().isoformat()),
                        "source": "sina",
                        "symbol": row.get("symbol", symbol),
                        "sentiment_score": sentiment,
                        "report_type": report_type,
                    })
        except (httpx.RequestError, httpx.TimeoutException) as e:
            logger.warning(f"采集财报数据失败 (网络错误): {e}")
        except Exception as e:
            logger.error(f"采集财报数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_announcements(
        self,
        symbol: Optional[str] = None,
        start_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """采集公司公告"""
        events = []
        try:
            import akshare as ak

            # 采集个股公告
            df = ak.stock_notice_report(symbol=symbol or "601398")
            if df is not None and not df.empty:
                for _, row in df.head(limit).iterrows():
                    events.append({
                        "type": "announcement",
                        "title": row.get("title", "公司公告"),
                        "content": row.get("content", ""),
                        "publish_time": row.get("publish_date", datetime.now().isoformat()),
                        "source": "sina",
                        "symbol": row.get("symbol", symbol),
                        "sentiment_score": 0.0
                    })
        except (httpx.RequestError, httpx.TimeoutException) as e:
            logger.warning(f"采集公告数据失败 (网络错误): {e}")
        except Exception as e:
            logger.error(f"采集公告数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_stock_news(
        self,
        symbol: Optional[str] = None,
        start_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """采集个股新闻"""
        events = []
        try:
            import akshare as ak

            # 采集个股新闻
            df = ak.stock_news_em(symbol=symbol or "601398")
            if df is not None and not df.empty:
                for _, row in df.head(limit).iterrows():
                    title = row.get("title", "")
                    sentiment = self._simple_sentiment(title)

                    events.append({
                        "type": "news",
                        "title": title,
                        "content": row.get("content", ""),
                        "publish_time": row.get("publish_date", datetime.now().isoformat()),
                        "source": row.get("source", "eastmoney"),
                        "symbol": row.get("symbol", symbol),
                        "sentiment_score": sentiment,
                        "url": row.get("url", "")
                    })
        except (httpx.RequestError, httpx.TimeoutException) as e:
            logger.warning(f"采集新闻数据失败 (网络错误): {e}")
        except Exception as e:
            logger.error(f"采集新闻数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_market_sentiment(
        self,
        date: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """采集市场舆情"""
        events = []
        try:
            import akshare as ak

            # 采集市场舆情数据
            df = ak.stock_js_weibo_report()
            if df is not None and not df.empty:
                for _, row in df.head(limit).iterrows():
                    events.append({
                        "type": "sentiment",
                        "title": f"市场舆情: {row.get('word', '热门')} 热度排行",
                        "content": f"热度: {row.get('hot', 'N/A')}",
                        "publish_time": row.get("date", datetime.now().isoformat()),
                        "source": "weibo",
                        "sentiment_score": 0.0
                    })
        except (httpx.RequestError, httpx.TimeoutException) as e:
            logger.warning(f"采集舆情数据失败 (网络错误): {e}")
        except Exception as e:
            logger.error(f"采集舆情数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_research_reports(
        self,
        symbol: Optional[str] = None,
        start_date: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """采集研报数据（新增）"""
        events = []
        try:
            import akshare as ak

            # 采集个股研报
            df = ak.stock_research_report_em(symbol=symbol or "601398")
            if df is not None and not df.empty:
                for _, row in df.head(limit).iterrows():
                    # 研报评级情感分析
                    rating = str(row.get("rating", ""))
                    sentiment = 0.0
                    if "买入" in rating or "增持" in rating or "推荐" in rating:
                        sentiment = 0.4
                    elif "中性" in rating or "持有" in rating:
                        sentiment = 0.0
                    elif "卖出" in rating or "减持" in rating:
                        sentiment = -0.4

                    events.append({
                        "type": "research_report",
                        "title": row.get("title", "研报"),
                        "content": row.get("summary", ""),
                        "publish_time": row.get("publish_date", datetime.now().isoformat()),
                        "source": row.get("org", "unknown"),
                        "symbol": row.get("symbol", symbol),
                        "sentiment_score": sentiment,
                        "rating": rating,
                        "analyst": row.get("analyst", ""),
                    })
        except (httpx.RequestError, httpx.TimeoutException) as e:
            logger.warning(f"采集研报数据失败 (网络错误): {e}")
        except Exception as e:
            logger.error(f"采集研报数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_block_trades(
        self,
        symbol: Optional[str] = None,
        start_date: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """采集大宗交易数据（新增）"""
        events = []
        try:
            import akshare as ak

            # 采集大宗交易数据
            df = ak.stock_block_trade()
            if df is not None and not df.empty:
                if symbol:
                    df = df[df["symbol"] == symbol]
                for _, row in df.head(limit).iterrows():
                    # 大宗交易折溢价分析
                    price = float(row.get("price", 0))
                    close_price = float(row.get("close_price", price))
                    if close_price > 0:
                        discount_rate = (price - close_price) / close_price
                    else:
                        discount_rate = 0.0

                    sentiment = 0.0
                    if discount_rate > 0.05:
                        sentiment = 0.2  # 溢价交易，正面
                    elif discount_rate < -0.05:
                        sentiment = -0.2  # 折价交易，负面

                    events.append({
                        "type": "block_trade",
                        "title": f"大宗交易: {row.get('symbol', symbol)} 成交价 {price}元",
                        "content": f"成交量: {row.get('volume', 'N/A')}万股, 成交额: {row.get('amount', 'N/A')}万元, 折溢价率: {discount_rate:.2%}",
                        "publish_time": row.get("trade_date", datetime.now().isoformat()),
                        "source": "exchange",
                        "symbol": row.get("symbol", symbol),
                        "sentiment_score": sentiment,
                        "trade_price": price,
                        "discount_rate": discount_rate,
                    })
        except (httpx.RequestError, httpx.TimeoutException) as e:
            logger.warning(f"采集大宗交易数据失败 (网络错误): {e}")
        except Exception as e:
            logger.error(f"采集大宗交易数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_stock_trading(
        self,
        symbol: Optional[str] = None,
        start_date: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """采集龙虎榜数据（新增）"""
        events = []
        try:
            import akshare as ak

            # 采集龙虎榜数据
            df = ak.stock_lhb_detail_em(symbol=symbol or "601398")
            if df is not None and not df.empty:
                for _, row in df.head(limit).iterrows():
                    net_amount = float(row.get("net_amount", 0))
                    sentiment = 0.0
                    if net_amount > 10000000:  # 净买入超1000万
                        sentiment = 0.3
                    elif net_amount < -10000000:  # 净卖出超1000万
                        sentiment = -0.3

                    events.append({
                        "type": "trading_data",
                        "title": f"龙虎榜: {row.get('symbol', symbol)} 净{'买入' if net_amount > 0 else '卖出'} {abs(net_amount):.0f}元",
                        "content": f"营业部: {row.get('branch', 'N/A')}, 买入: {row.get('buy_amount', 0)}, 卖出: {row.get('sell_amount', 0)}",
                        "publish_time": row.get("trade_date", datetime.now().isoformat()),
                        "source": "exchange",
                        "symbol": row.get("symbol", symbol),
                        "sentiment_score": sentiment,
                        "net_amount": net_amount,
                    })
        except (httpx.RequestError, httpx.TimeoutException) as e:
            logger.warning(f"采集龙虎榜数据失败 (网络错误): {e}")
        except Exception as e:
            logger.error(f"采集龙虎榜数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_all_events(
        self,
        symbols: Optional[List[str]] = None,
        limit_per_symbol: int = 20
    ) -> List[Dict[str, Any]]:
        """采集所有事件"""
        if not symbols:
            symbols = ["601398", "601939", "000001"]

        all_events = []
        for symbol in symbols:
            logger.info(f"采集股票 {symbol} 事件...")
            all_events.extend(self.collect_financial_reports(symbol, limit=limit_per_symbol))
            all_events.extend(self.collect_announcements(symbol, limit=limit_per_symbol))
            all_events.extend(self.collect_stock_news(symbol, limit=limit_per_symbol))
            all_events.extend(self.collect_research_reports(symbol, limit=limit_per_symbol))
            all_events.extend(self.collect_block_trades(symbol, limit=limit_per_symbol // 2))
            all_events.extend(self.collect_stock_trading(symbol, limit=limit_per_symbol // 2))

        all_events.extend(self.collect_market_sentiment(limit=limit_per_symbol))

        logger.info(f"事件采集完成: 共 {len(all_events)} 条")
        return all_events

    def _simple_sentiment(self, text: str) -> float:
        """简单情感分析"""
        positive_words = ["上涨", "增长", "利好", "突破", "创新高", "业绩大增", "扭亏", "盈利", "超预期", "涨停"]
        negative_words = ["下跌", "下降", "利空", "暴跌", "亏损", "下滑", "预警", "退市", "跌停", "暴雷"]

        score = 0.0
        for word in positive_words:
            if word in text:
                score += 0.1
        for word in negative_words:
            if word in text:
                score -= 0.1

        return max(-1.0, min(1.0, score))


# 全局采集器实例
event_collector = EventCollector()


def get_event_collector() -> EventCollector:
    """获取事件采集器实例"""
    return event_collector
