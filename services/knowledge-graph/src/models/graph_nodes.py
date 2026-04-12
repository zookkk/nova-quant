"""
Neo4j 图数据模型定义

节点类型：
- Stock (股票)
- Industry (行业)
- Concept (概念)
- Index (指数)
- Event (事件)
- Macro (宏观指标)

关系类型：
- BELONGS_TO (属于)
- RELATED_TO (相关)
- AFFECTED_BY (受影响)
- HAS_EVENT (发生事件)
"""
from datetime import datetime
from typing import Optional, List
from neomodel import (
    StructuredNode, StringProperty, IntegerProperty, FloatProperty,
    BooleanProperty, DateTimeProperty, JSONProperty, Relationship,
    RelationshipTo, RelationshipFrom, UniqueIdProperty
)


# ============== 节点类型 ==============

class Stock(StructuredNode):
    """股票节点"""
    __labels__ = ['STOCK']

    symbol = StringProperty(required=True, unique_index=True)  # 股票代码
    name = StringProperty()  # 股票名称
    exchange = StringProperty()  # 交易所 (SH/SZ/BJ)
    market_cap = FloatProperty()  # 市值
    pe_ratio = FloatProperty()  # 市盈率
    pb_ratio = FloatProperty()  # 市净率
    list_date = DateTimeProperty()  # 上市日期
    delist_date = DateTimeProperty()  # 退市日期
    status = StringProperty(default='active')  # 状态: active/suspended/delisted
    industry = StringProperty()  # 所属行业
    created_at = DateTimeProperty(default=datetime.utcnow)
    updated_at = DateTimeProperty(default=datetime.utcnow)

    # 关系
    belongs_to_industry = RelationshipTo('Industry', 'BELONGS_TO')
    belongs_to_concept = RelationshipTo('Concept', 'BELONGS_TO')
    belongs_to_index = RelationshipTo('Index', 'BELONGS_TO')
    has_event = RelationshipTo('Event', 'HAS_EVENT')
    affected_by_macro = RelationshipTo('Macro', 'AFFECTED_BY')
    related_to_stock = Relationship('Stock', 'RELATED_TO')


class Industry(StructuredNode):
    """行业节点"""
    __labels__ = ['INDUSTRY']

    code = StringProperty(required=True, unique_index=True)  # 行业代码
    name = StringProperty(required=True)  # 行业名称
    level = IntegerProperty()  # 行业层级 (1=一级, 2=二级, 3=三级)
    change_pct = FloatProperty()  # 涨跌幅
    pe_avg = FloatProperty()  # 行业平均PE
    stock_count = IntegerProperty()  # 成分股数量
    created_at = DateTimeProperty(default=datetime.utcnow)
    updated_at = DateTimeProperty(default=datetime.utcnow)

    # 关系
    parent = RelationshipTo('Industry', 'BELONGS_TO')  # 父行业
    has_event = RelationshipTo('Event', 'HAS_EVENT')
    affected_by_macro = RelationshipTo('Macro', 'AFFECTED_BY')


class Concept(StructuredNode):
    """概念板块节点"""
    __labels__ = ['CONCEPT']

    code = StringProperty(required=True, unique_index=True)  # 概念代码
    name = StringProperty(required=True)  # 概念名称
    source = StringProperty()  # 来源 (tushare/eastmoney/wind)
    stock_count = IntegerProperty()  # 成分股数量
    change_pct = FloatProperty()  # 涨跌幅
    created_at = DateTimeProperty(default=datetime.utcnow)
    updated_at = DateTimeProperty(default=datetime.utcnow)

    # 关系
    related_to_concept = Relationship('Concept', 'RELATED_TO')  # 概念联动
    has_event = RelationshipTo('Event', 'HAS_EVENT')


class Index(StructuredNode):
    """指数节点"""
    __labels__ = ['INDEX']

    code = StringProperty(required=True, unique_index=True)  # 指数代码
    name = StringProperty(required=True)  # 指数名称
    exchange = StringProperty()  # 交易所
    base_point = FloatProperty()  # 基日点位
    publisher = StringProperty()  # 发布机构 (中证指数/上证所/深交所)
    change_pct = FloatProperty()  # 涨跌幅
    created_at = DateTimeProperty(default=datetime.utcnow)
    updated_at = DateTimeProperty(default=datetime.utcnow)

    # 关系
    has_constituent = RelationshipTo('Stock', 'BELONGS_TO')  # 成分股
    affected_by_macro = RelationshipTo('Macro', 'AFFECTED_BY')


class Event(StructuredNode):
    """事件节点"""
    __labels__ = ['EVENT']

    id = UniqueIdProperty()  # 事件ID
    type = StringProperty(required=True)  # 事件类型: financial_report/announcement/news/sentiment/policy
    title = StringProperty(required=True)  # 事件标题
    content = StringProperty()  # 事件内容
    publish_time = DateTimeProperty()  # 发布时间
    source = StringProperty()  # 来源
    sentiment_score = FloatProperty()  # 情感得分 (-1 ~ 1)
    impact_stocks = JSONProperty()  # 影响股票列表 [{"symbol": "xxx", "impact_score": 0.8}]
    embedding = JSONProperty()  # 向量嵌入 (768维)
    created_at = DateTimeProperty(default=datetime.utcnow)
    updated_at = DateTimeProperty(default=datetime.utcnow)

    # 关系
    related_to_event = Relationship('Event', 'RELATED_TO')  # 连锁事件


class Macro(StructuredNode):
    """宏观指标节点"""
    __labels__ = ['MACRO']

    code = StringProperty(required=True, unique_index=True)  # 指标代码
    name = StringProperty(required=True)  # 指标名称
    category = StringProperty()  # 类别: GDP/CPI/PPI/M2/interest_rate/reserve_ratio
    frequency = StringProperty()  # 频率: monthly/quarterly/yearly
    unit = StringProperty()  # 单位
    publisher = StringProperty()  # 发布机构: 统计局/央行/海关总署
    impact_level = StringProperty()  # 影响程度: high/medium/low
    created_at = DateTimeProperty(default=datetime.utcnow)
    updated_at = DateTimeProperty(default=datetime.utcnow)

    # 关系
    affected_industry = RelationshipTo('Industry', 'AFFECTED_BY')
    affected_stock = RelationshipTo('Stock', 'AFFECTED_BY')

