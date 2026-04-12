"""
关系抽取服务

使用 NLP 技术从文本中抽取股票相关关系：
- 客户/供应商关系
- 并购/投资关系
- 竞争/合作关系
- 产业链上下游关系
"""
from typing import List, Dict, Any, Optional, Tuple
import logging
import re

logger = logging.getLogger(__name__)


class RelationExtractor:
    """关系抽取器"""

    # 关系类型定义
    RELATION_TYPES = {
        "customer": "客户/供应商",
        "merger": "并购/投资",
        "competition": "竞争关系",
        "cooperation": "合作关系",
        "upstream": "上游供应商",
        "downstream": "下游客户",
        "subsidiary": "子公司",
        "parent": "母公司",
    }

    # 关系抽取关键词模式
    RELATION_PATTERNS = {
        "customer": [
            r"(?:成为|入围|中标)\s*(?:[\u4e00-\u9fa5]+公司)?(?:的)?(?:核心|重要|战略)?客户",
            r"(?:与|为)\s*([\u4e00-\u9fa5]+)\s*(?:提供|供应)\s*(?:产品 | 服务 | 解决方案)",
            r"(?:客户|甲方)\s*(?:包括|为|含)\s*([\u4e00-\u9fa5]+)",
            r"(?:供应商 | 供货商)\s*(?:包括|为|含)\s*([\u4e00-\u9fa5]+)",
        ],
        "merger": [
            r"(?:收购|并购|控股|参股)\s*([\u4e00-\u9fa5]+)",
            r"(?:拟|计划|宣布)\s*(?:收购|并购)\s*([\u4e00-\u9fa5]+)",
            r"(?:战略投资 | 财务投资)\s*([\u4e00-\u9fa5]+)",
            r"(?:被|获)\s*([\u4e00-\u9fa5]+)\s*(?:举牌 | 增持)",
        ],
        "cooperation": [
            r"(?:与|和)\s*([\u4e00-\u9fa5]+)\s*(?:签署|达成|签订)\s*(?:战略|框架|合作)协议",
            r"(?:与|和)\s*([\u4e00-\u9fa5]+)\s*(?:联合|共同)\s*(?:研发 | 开发 | 推出)",
            r"(?:合资|合作)\s*(?:设立 | 成立)\s*公司",
        ],
        "competition": [
            r"(?:与|和)\s*([\u4e00-\u9fa5]+)\s*(?:竞争 | 对标 | 直面竞争)",
            r"(?:主要竞争对手 | 竞品)\s*(?:包括 | 为)\s*([\u4e00-\u9fa5]+)",
        ],
        "upstream": [
            r"(?:上游)\s*(?:供应商 | 企业)\s*(?:包括 | 为)\s*([\u4e00-\u9fa5]+)",
            r"(?:原材料)\s*(?:来自 | 采购自)\s*([\u4e00-\u9fa5]+)",
        ],
        "downstream": [
            r"(?:下游)\s*(?:客户 | 应用领域)\s*(?:包括 | 为)\s*([\u4e00-\u9fa5]+)",
            r"(?:产品)\s*(?:应用于 | 销往)\s*([\u4e00-\u9fa5]+)",
        ],
    }

    # 产业链关键词
    INDUSTRY_CHAIN_KEYWORDS = {
        "半导体": {
            "upstream": ["硅片", "光刻胶", "电子特气", "靶材", "CMP抛光"],
            "midstream": ["IC设计", "晶圆制造", "封装测试"],
            "downstream": ["消费电子", "汽车电子", "工业控制", "通信设备"],
        },
        "新能源": {
            "upstream": ["锂矿", "钴矿", "镍矿", "稀土"],
            "midstream": ["正极材料", "负极材料", "隔膜", "电解液", "电池制造"],
            "downstream": ["新能源汽车", "储能系统", "电动工具"],
        },
        "医药": {
            "upstream": ["原料药", "医药中间体", "药用辅料"],
            "midstream": ["化学药", "生物药", "中药", "疫苗"],
            "downstream": ["医院", "药店", "电商平台"],
        },
        "银行": {
            "upstream": ["IT服务", "安防设备", "办公设备"],
            "midstream": ["存贷款业务", "中间业务", "投资业务"],
            "downstream": ["个人客户", "企业客户", "政府机构"],
        },
    }

    def __init__(self):
        """初始化关系抽取器"""
        pass

    def extract_relations_from_text(
        self,
        text: str,
        source_symbol: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """从文本中抽取关系"""
        relations = []

        for rel_type, patterns in self.RELATION_PATTERNS.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text)
                for match in matches:
                    # 提取目标公司名称
                    groups = match.groups()
                    if groups:
                        target_company = groups[0]
                    else:
                        target_company = match.group(0)

                    relation = {
                        "source_symbol": source_symbol,
                        "relation_type": rel_type,
                        "relation_label": self.RELATION_TYPES.get(rel_type, rel_type),
                        "target_company": target_company,
                        "target_symbol": None,  # 需要后续映射到股票代码
                        "confidence": 0.7,  # 基于规则的抽取置信度
                        "evidence_text": text[max(0, match.start() - 20): match.end() + 20],
                        "source": "nlp_extraction",
                    }
                    relations.append(relation)

        return relations

    def extract_industry_chain_relations(
        self,
        industry: str,
        company_name: str,
        symbol: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """基于产业链抽取关系"""
        relations = []

        if industry not in self.INDUSTRY_CHAIN_KEYWORDS:
            return relations

        chain_info = self.INDUSTRY_CHAIN_KEYWORDS[industry]

        for position, keywords in chain_info.items():
            for keyword in keywords:
                relation = {
                    "source_symbol": symbol,
                    "source_company": company_name,
                    "relation_type": position,
                    "relation_label": self.RELATION_TYPES.get(position, position),
                    "target_category": keyword,
                    "target_symbol": None,  # 需要后续匹配具体公司
                    "confidence": 0.5,  # 基于行业分类的推断置信度较低
                    "evidence_text": f"{company_name} 属于 {industry} 行业，{position} 包括 {keyword}",
                    "source": "industry_chain_inference",
                }
                relations.append(relation)

        return relations

    def extract_from_news_batch(
        self,
        news_items: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """批量从新闻中抽取关系"""
        all_relations = []

        for item in news_items:
            title = item.get("title", "")
            content = item.get("content", "")
            symbol = item.get("symbol")

            # 合并标题和内容进行抽取
            full_text = f"{title}。{content}"

            relations = self.extract_relations_from_text(full_text, source_symbol=symbol)

            # 添加来源信息
            for rel in relations:
                rel["source_news_title"] = title
                rel["source_news_time"] = item.get("publish_time")

            all_relations.extend(relations)

        return all_relations

    def resolve_symbol_mapping(
        self,
        relations: List[Dict[str, Any]],
        company_to_symbol: Dict[str, str],
    ) -> List[Dict[str, Any]]:
        """将公司名称映射到股票代码"""
        for rel in relations:
            target = rel.get("target_company", "")
            if target and target in company_to_symbol:
                rel["target_symbol"] = company_to_symbol[target]
                rel["confidence"] = min(0.9, rel["confidence"] + 0.1)

            # 尝试部分匹配
            if not rel.get("target_symbol"):
                for company_name, symbol in company_to_symbol.items():
                    if target in company_name or company_name in target:
                        rel["target_symbol"] = symbol
                        rel["confidence"] = min(0.8, rel["confidence"] + 0.05)
                        break

        return relations

    def get_relation_stats(
        self,
        relations: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """关系统计"""
        stats = {
            "total": len(relations),
            "by_type": {},
            "avg_confidence": 0.0,
            "resolved_symbols": 0,
        }

        if not relations:
            return stats

        for rel in relations:
            rel_type = rel.get("relation_type", "unknown")
            if rel_type not in stats["by_type"]:
                stats["by_type"][rel_type] = 0
            stats["by_type"][rel_type] += 1

            if rel.get("target_symbol"):
                stats["resolved_symbols"] += 1

        stats["avg_confidence"] = sum(
            r.get("confidence", 0) for r in relations
        ) / len(relations)

        return stats


# 全局抽取器实例
relation_extractor = RelationExtractor()


def get_relation_extractor() -> RelationExtractor:
    """获取关系抽取器实例"""
    return relation_extractor
