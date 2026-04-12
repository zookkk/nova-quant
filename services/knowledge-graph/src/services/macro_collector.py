"""
宏观数据采集服务
采集 CPI、PPI、M2、LPR、存款准备金率等宏观指标
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MacroCollector:
    """宏观数据采集器"""

    def __init__(self):
        pass

    def collect_cpi_ppi(
        self,
        start_date: Optional[str] = None,
        limit: int = 24
    ) -> List[Dict[str, Any]]:
        """采集 CPI 和 PPI 数据"""
        events = []
        try:
            import akshare as ak

            # CPI 数据
            df_cpi = ak.macro_china_cpi()
            if df_cpi is not None and not df_cpi.empty:
                for _, row in df_cpi.tail(limit).iterrows():
                    events.append({
                        "type": "macro",
                        "category": "CPI",
                        "title": f"CPI 同比: {row.get('cpi', 'N/A')}%",
                        "content": f"中国居民消费价格指数(CPI)同比变化",
                        "publish_time": row.get("month", datetime.now().isoformat()),
                        "source": "国家统计局",
                        "value": float(row.get("cpi", 0)),
                        "unit": "%",
                        "frequency": "monthly",
                        "impact_level": "high"
                    })

            # PPI 数据
            df_ppi = ak.macro_china_ppi()
            if df_ppi is not None and not df_ppi.empty:
                for _, row in df_ppi.tail(limit).iterrows():
                    events.append({
                        "type": "macro",
                        "category": "PPI",
                        "title": f"PPI 同比: {row.get('ppi', 'N/A')}%",
                        "content": f"中国工业生产者出厂价格指数(PPI)同比变化",
                        "publish_time": row.get("month", datetime.now().isoformat()),
                        "source": "国家统计局",
                        "value": float(row.get("ppi", 0)),
                        "unit": "%",
                        "frequency": "monthly",
                        "impact_level": "high"
                    })
        except Exception as e:
            logger.error(f"采集 CPI/PPI 数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_m2(
        self,
        start_date: Optional[str] = None,
        limit: int = 24
    ) -> List[Dict[str, Any]]:
        """采集 M2 货币供应量数据"""
        events = []
        try:
            import akshare as ak

            df = ak.macro_china_money_supply()
            if df is not None and not df.empty:
                for _, row in df.tail(limit).iterrows():
                    events.append({
                        "type": "macro",
                        "category": "M2",
                        "title": f"M2 同比增长: {row.get('m2', 'N/A')}%",
                        "content": f"中国广义货币供应量(M2)同比变化",
                        "publish_time": row.get("month", datetime.now().isoformat()),
                        "source": "中国人民银行",
                        "value": float(row.get("m2", 0)),
                        "unit": "%",
                        "frequency": "monthly",
                        "impact_level": "high"
                    })
        except Exception as e:
            logger.error(f"采集 M2 数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_lpr(
        self,
        start_date: Optional[str] = None,
        limit: int = 24
    ) -> List[Dict[str, Any]]:
        """采集 LPR 贷款市场报价利率"""
        events = []
        try:
            import akshare as ak

            df = ak.macro_china_loan_prime_rate()
            if df is not None and not df.empty:
                for _, row in df.tail(limit).iterrows():
                    # 1年期 LPR
                    events.append({
                        "type": "macro",
                        "category": "LPR",
                        "title": f"1年期 LPR: {row.get('1y', 'N/A')}%",
                        "content": f"1年期贷款市场报价利率(LPR)",
                        "publish_time": row.get("month", datetime.now().isoformat()),
                        "source": "全国银行间同业拆借中心",
                        "value": float(row.get("1y", 0)),
                        "unit": "%",
                        "frequency": "monthly",
                        "impact_level": "high"
                    })
                    # 5年期 LPR
                    events.append({
                        "type": "macro",
                        "category": "LPR",
                        "title": f"5年期 LPR: {row.get('5y', 'N/A')}%",
                        "content": f"5年期贷款市场报价利率(LPR)",
                        "publish_time": row.get("month", datetime.now().isoformat()),
                        "source": "全国银行间同业拆借中心",
                        "value": float(row.get("5y", 0)),
                        "unit": "%",
                        "frequency": "monthly",
                        "impact_level": "high"
                    })
        except Exception as e:
            logger.error(f"采集 LPR 数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_reserve_ratio(
        self,
        start_date: Optional[str] = None,
        limit: int = 24
    ) -> List[Dict[str, Any]]:
        """采集存款准备金率"""
        events = []
        try:
            import akshare as ak

            df = ak.macro_china_bank_financing()
            if df is not None and not df.empty:
                for _, row in df.tail(limit).iterrows():
                    events.append({
                        "type": "macro",
                        "category": "reserve_ratio",
                        "title": f"存款准备金率: {row.get('value', 'N/A')}%",
                        "content": f"金融机构存款准备金率调整",
                        "publish_time": row.get("date", datetime.now().isoformat()),
                        "source": "中国人民银行",
                        "value": float(row.get("value", 0)),
                        "unit": "%",
                        "frequency": "quarterly",
                        "impact_level": "high"
                    })
        except Exception as e:
            logger.error(f"采集存款准备金率数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_gdp(
        self,
        start_date: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """采集 GDP 数据"""
        events = []
        try:
            import akshare as ak

            df = ak.macro_china_gdp()
            if df is not None and not df.empty:
                for _, row in df.tail(limit).iterrows():
                    events.append({
                        "type": "macro",
                        "category": "GDP",
                        "title": f"GDP 同比增长: {row.get('gdp', 'N/A')}%",
                        "content": f"中国国内生产总值(GDP)同比变化",
                        "publish_time": row.get("quarter", datetime.now().isoformat()),
                        "source": "国家统计局",
                        "value": float(row.get("gdp", 0)),
                        "unit": "%",
                        "frequency": "quarterly",
                        "impact_level": "high"
                    })
        except Exception as e:
            logger.error(f"采集 GDP 数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_all_macro(self, limit_per_type: int = 12) -> List[Dict[str, Any]]:
        """采集所有宏观数据"""
        logger.info("开始采集宏观数据...")

        all_events = []
        all_events.extend(self.collect_cpi_ppi(limit=limit_per_type))
        all_events.extend(self.collect_m2(limit=limit_per_type))
        all_events.extend(self.collect_lpr(limit=limit_per_type))
        all_events.extend(self.collect_reserve_ratio(limit=limit_per_type))
        all_events.extend(self.collect_gdp(limit=limit_per_type))
        all_events.extend(self.collect_pmi(limit=limit_per_type))
        all_events.extend(self.collect_social_financing(limit=limit_per_type))

        logger.info(f"宏观数据采集完成: 共 {len(all_events)} 条")
        return all_events

    def collect_pmi(
        self,
        start_date: Optional[str] = None,
        limit: int = 24
    ) -> List[Dict[str, Any]]:
        """采集 PMI 采购经理指数（新增）"""
        events = []
        try:
            import akshare as ak

            # 制造业 PMI
            df = ak.macro_china_pmi()
            if df is not None and not df.empty:
                for _, row in df.tail(limit).iterrows():
                    value = float(row.get("pmi", 0))
                    # PMI 50 是荣枯线
                    sentiment = 0.1 if value > 50 else -0.1

                    events.append({
                        "type": "macro",
                        "category": "PMI",
                        "title": f"制造业 PMI: {value}%",
                        "content": f"中国制造业采购经理指数(PMI)，荣枯线: 50%",
                        "publish_time": row.get("month", datetime.now().isoformat()),
                        "source": "国家统计局",
                        "value": value,
                        "unit": "%",
                        "frequency": "monthly",
                        "impact_level": "medium",
                        "sentiment_score": sentiment,
                    })
        except Exception as e:
            logger.error(f"采集 PMI 数据失败 (意外错误): {type(e).__name__} - {e}")

        return events

    def collect_social_financing(
        self,
        start_date: Optional[str] = None,
        limit: int = 24
    ) -> List[Dict[str, Any]]:
        """采集社会融资规模（新增）"""
        events = []
        try:
            import akshare as ak

            # 社会融资规模增量
            df = ak.macro_china_shrzgm()
            if df is not None and not df.empty:
                for _, row in df.tail(limit).iterrows():
                    events.append({
                        "type": "macro",
                        "category": "social_financing",
                        "title": f"社会融资规模增量: {row.get('shrzgm', 'N/A')}亿元",
                        "content": f"中国社会融资规模增量变化",
                        "publish_time": row.get("month", datetime.now().isoformat()),
                        "source": "中国人民银行",
                        "value": float(row.get("shrzgm", 0)),
                        "unit": "亿元",
                        "frequency": "monthly",
                        "impact_level": "medium",
                    })
        except Exception as e:
            logger.error(f"采集社会融资规模数据失败 (意外错误): {type(e).__name__} - {e}")

        return events


# 全局采集器实例
macro_collector = MacroCollector()


def get_macro_collector() -> MacroCollector:
    """获取宏观数据采集器实例"""
    return macro_collector
