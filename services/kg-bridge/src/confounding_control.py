"""
混淆因素控制模块

识别和控制因果推断中的混淆因素：
- 市场整体走势
- 行业轮动效应
- 宏观政策因素
- 时间趋势因素
"""
from typing import List, Dict, Any, Optional, Set
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ConfoundingController:
    """混淆因素控制器"""

    # 预定义的混淆因素
    CONFOUNDERS = {
        "market": {
            "name": "市场整体走势",
            "variables": ["shanghai_index_return", "shenzhen_index_return", "csi300_return"],
            "control_method": "include_as_covariate",
        },
        "industry": {
            "name": "行业轮动效应",
            "variables": ["industry_index_return", "industry_rotation_index"],
            "control_method": "include_as_covariate",
        },
        "macro": {
            "name": "宏观政策因素",
            "variables": ["lpr_change", "rrr_change", "m2_growth", "cpi_change"],
            "control_method": "include_as_covariate",
        },
        "time": {
            "name": "时间趋势因素",
            "variables": ["day_of_week", "month_effect", "quarter_effect"],
            "control_method": "fixed_effects",
        },
        "size": {
            "name": "市值因子",
            "variables": ["market_cap_log", "size_quintile"],
            "control_method": "stratification",
        },
        "momentum": {
            "name": "动量因子",
            "variables": ["past_return_1m", "past_return_3m", "past_return_6m"],
            "control_method": "include_as_covariate",
        },
    }

    def __init__(self, neo4j_connection=None):
        """
        初始化混淆因素控制器

        Args:
            neo4j_connection: Neo4j 连接实例
        """
        self.neo4j = neo4j_connection

    def identify_confounders(
        self,
        symbol: str,
        treatment: str,
        outcome: str,
    ) -> Dict[str, Any]:
        """
        识别相关混淆因素

        Args:
            symbol: 股票代码
            treatment: 处理变量
            outcome: 结果变量

        Returns:
            识别结果
        """
        identified = {
            "symbol": symbol,
            "treatment": treatment,
            "outcome": outcome,
            "confounders": [],
            "control_variables": [],
        }

        # 1. 市场因素总是需要控制
        identified["confounders"].append("market")
        identified["control_variables"].extend(
            self.CONFOUNDERS["market"]["variables"]
        )

        # 2. 根据股票特征识别其他混淆因素
        if self.neo4j and self.neo4j.driver:
            stock_info = self._get_stock_info(symbol)
            if stock_info:
                # 小市值股票需要控制市值因子
                market_cap = stock_info.get("market_cap", 0)
                if market_cap and market_cap < 100:  # 小于100亿
                    identified["confounders"].append("size")
                    identified["control_variables"].extend(
                        self.CONFOUNDERS["size"]["variables"]
                    )

                # 获取行业信息，控制行业轮动
                industry = stock_info.get("industry")
                if industry:
                    identified["confounders"].append("industry")
                    identified["control_variables"].extend(
                        self.CONFOUNDERS["industry"]["variables"]
                    )

        # 3. 根据处理变量类型识别
        if "event" in treatment.lower():
            # 事件研究需要控制时间趋势
            identified["confounders"].append("time")
            identified["control_variables"].extend(
                self.CONFOUNDERS["time"]["variables"]
            )

        if "macro" in treatment.lower():
            # 宏观因素研究需要控制其他宏观变量
            identified["confounders"].append("macro")
            identified["control_variables"].extend(
                self.CONFOUNDERS["macro"]["variables"]
            )

        # 4. 去重
        identified["control_variables"] = list(set(identified["control_variables"]))

        return identified

    def get_control_variables(
        self,
        symbol: str,
        treatment: str,
        outcome: str,
    ) -> List[str]:
        """
        获取需要控制的变量列表

        Args:
            symbol: 股票代码
            treatment: 处理变量
            outcome: 结果变量

        Returns:
            控制变量列表
        """
        identified = self.identify_confounders(symbol, treatment, outcome)
        return identified["control_variables"]

    def collect_confounder_data(
        self,
        symbol: str,
        confounders: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        """
        收集混淆因素数据

        Args:
            symbol: 股票代码
            confounders: 混淆因素列表
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            混淆因素数据
        """
        if not self.neo4j or not self.neo4j.driver:
            return self._mock_confounder_data(confounders)

        try:
            data = []

            # 收集市场指数数据
            if "market" in confounders:
                market_data = self._collect_market_data(start_date, end_date)
                if market_data:
                    data.extend(market_data)

            # 收集行业数据
            if "industry" in confounders:
                stock_info = self._get_stock_info(symbol)
                if stock_info and stock_info.get("industry"):
                    industry_data = self._collect_industry_data(
                        stock_info["industry"], start_date, end_date
                    )
                    if industry_data:
                        data.extend(industry_data)

            # 收集宏观数据
            if "macro" in confounders:
                macro_data = self._collect_macro_data(start_date, end_date)
                if macro_data:
                    data.extend(macro_data)

            return data if data else self._mock_confounder_data(confounders)

        except Exception as e:
            logger.error(f"收集混淆因素数据失败: {e}")
            return self._mock_confounder_data(confounders)

    def _collect_market_data(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
    ) -> Optional[List[Dict[str, Any]]]:
        """收集市场指数数据"""
        query = """
        MATCH (index:INDEX {name: '沪深300'})
        RETURN index.close_price as close_price,
               index.change_pct as return,
               index.date as date
        ORDER BY index.date DESC
        LIMIT 252
        """
        try:
            results = self.neo4j.execute_query(query)
            return [dict(r) for r in results]
        except Exception as e:
            logger.error(f"收集市场数据失败: {e}")
            return None

    def _collect_industry_data(
        self,
        industry: str,
        start_date: Optional[str],
        end_date: Optional[str],
    ) -> Optional[List[Dict[str, Any]]]:
        """收集行业指数数据"""
        query = """
        MATCH (i:INDUSTRY {name: $industry})
        OPTIONAL MATCH (i)-[:HAS_INDEX]->(idx:INDEX)
        RETURN idx.close_price as index_price,
               idx.change_pct as return,
               idx.date as date
        ORDER BY idx.date DESC
        LIMIT 252
        """
        try:
            results = self.neo4j.execute_query(query, parameters={"industry": industry})
            return [dict(r) for r in results if r.get("index_price")]
        except Exception as e:
            logger.error(f"收集行业数据失败: {e}")
            return None

    def _collect_macro_data(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
    ) -> Optional[List[Dict[str, Any]]]:
        """收集宏观数据"""
        query = """
        MATCH (m:MACRO)
        WHERE m.category IN ['LPR', 'CPI', 'PPI', 'M2']
        RETURN m.category as category,
               m.value as value,
               m.publish_time as date
        ORDER BY m.publish_time DESC
        LIMIT 100
        """
        try:
            results = self.neo4j.execute_query(query)
            return [dict(r) for r in results]
        except Exception as e:
            logger.error(f"收集宏观数据失败: {e}")
            return None

    def _get_stock_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """获取股票信息"""
        query = """
        MATCH (s:STOCK {symbol: $symbol})
        OPTIONAL MATCH (s)-[:BELONGS_TO]->(i:INDUSTRY)
        RETURN s.market_cap as market_cap,
               i.name as industry
        """
        try:
            results = self.neo4j.execute_query(query, parameters={"symbol": symbol})
            if results:
                return dict(results[0])
            return None
        except Exception as e:
            logger.error(f"获取股票信息失败: {e}")
            return None

    def _mock_confounder_data(self, confounders: List[str]) -> List[Dict[str, Any]]:
        """模拟混淆因素数据"""
        import random

        data = []
        for i in range(100):
            row = {}
            if "market" in confounders:
                row["shanghai_index_return"] = random.gauss(0, 0.015)
                row["csi300_return"] = random.gauss(0, 0.012)
            if "industry" in confounders:
                row["industry_index_return"] = random.gauss(0, 0.02)
            if "macro" in confounders:
                row["lpr_change"] = random.gauss(0, 0.001)
                row["m2_growth"] = random.gauss(0.08, 0.01)
            if "time" in confounders:
                row["day_of_week"] = random.randint(0, 4)
                row["month_effect"] = random.randint(1, 12)
            if "size" in confounders:
                row["market_cap_log"] = random.gauss(22, 1)
            if "momentum" in confounders:
                row["past_return_1m"] = random.gauss(0, 0.05)
                row["past_return_3m"] = random.gauss(0, 0.1)
            data.append(row)

        return data

    def compute_propensity_score(
        self,
        treatment: Dict[str, Any],
        control_variables: List[str],
    ) -> float:
        """
        计算倾向得分

        Args:
            treatment: 处理组数据
            control_variables: 控制变量

        Returns:
            倾向得分
        """
        # 简化的倾向得分计算
        import random

        score = 0.5  # 基准得分

        # 根据控制变量调整得分
        for var in control_variables:
            if var in treatment:
                value = treatment[var]
                if isinstance(value, (int, float)):
                    # 标准化后累加
                    score += value * 0.01

        return max(0.01, min(0.99, score))

    def get_confounder_report(
        self,
        symbol: str,
        treatment: str,
        outcome: str,
    ) -> Dict[str, Any]:
        """
        生成混淆因素报告

        Args:
            symbol: 股票代码
            treatment: 处理变量
            outcome: 结果变量

        Returns:
            混淆因素报告
        """
        identified = self.identify_confounders(symbol, treatment, outcome)
        confounder_data = self.collect_confounder_data(
            symbol,
            identified["confounders"],
        )

        report = {
            "symbol": symbol,
            "treatment": treatment,
            "outcome": outcome,
            "identified_confounders": [
                {
                    "key": key,
                    "name": self.CONFOUNDERS.get(key, {}).get("name", key),
                    "variables": self.CONFOUNDERS.get(key, {}).get("variables", []),
                    "control_method": self.CONFOUNDERS.get(key, {}).get("control_method", "unknown"),
                }
                for key in identified["confounders"]
            ],
            "control_variables": identified["control_variables"],
            "data_points": len(confounder_data) if confounder_data else 0,
        }

        return report


# 工厂函数
def get_confounding_controller(neo4j_connection=None):
    """获取混淆因素控制器实例"""
    return ConfoundingController(neo4j_connection)
