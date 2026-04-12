# Phase 10.6: 知识图谱破坏性重构 — 前沿框架集成

## 目标

构建一个全新的知识图谱系统，采用前沿开源框架（LlamaIndex Graph RAG、DoWhy、PyTorch Geometric、Bytewax），实现全局知识图谱与自选股个体图谱的分层架构，通过 Graph RAG 技术增强 Agent 决策能力。

## 核心设计决策

### 1. 技术栈统一

- **唯一图数据库**: Neo4j 5-community（全局图谱 + 个体图谱 + 决策历史）
- **Graph RAG**: LlamaIndex ≥0.10.0 + Neo4j GraphStore
- **GNN**: PyTorch Geometric ≥2.4.0
- **因果推断**: DoWhy ≥0.10 + EconML ≥0.14
- **流式处理**: Bytewax ≥0.18
- **向量化**: sentence-transformers ≥2.2.0 (BAAI/bge-m3)

### 2. 架构决策

- **个体图谱混合构建**: 自选股预计算 + 冷门按需构建
- **GNN 每天重训**: 收盘后 18:00 批量训练
- **每次决策实时因果验证**: DoWhy 验证每笔决策
- **事件驱动数据一致性**: 全局图谱更新时失效相关缓存

### 3. 布局设计

- **自选股视图** (默认): 左右分栏 — 自选栏 (280px) + 个体图谱
- **全局图谱视图**: 全屏 — 全市场知识结构
- 通过顶部导航切换，支持从全局图谱钻取到个体图谱

## 实施阶段划分

### Phase 10.6.1: 基础设施搭建 (预计 3 天)

**目标**: 搭建新服务骨架，配置 Neo4j 和依赖

**任务**:
1. 创建 `services/kg-bridge/` 服务骨架
2. 配置 Neo4j Docker 服务（增加内存和 JVM 参数）
3. 安装新依赖（LlamaIndex, PyTorch Geometric, DoWhy, Bytewax）
4. 配置环境变量和 `.env` 文件
5. 创建基础配置文件

**交付物**:
```
services/kg-bridge/
├── src/
│   ├── __init__.py
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # 配置管理
│   └── routes/
│       ├── __init__.py
│       └── health.py        # 健康检查
├── tests/
├── Dockerfile
└── requirements.txt
```

**验证标准**:
- [ ] `docker-compose up` 能启动所有服务
- [ ] Neo4j 浏览器可访问 (http://localhost:7474)
- [ ] kg-bridge 服务健康检查通过
- [ ] 所有新依赖安装成功

---

### Phase 10.6.2: 全局图谱服务重构 (预计 4 天)

**目标**: 重构 knowledge-graph 服务，增强数据采集和关系抽取

**任务**:
1. 增强 EventCollector（支持更多数据源）
2. 新增 RelationExtractor（NLP 关系抽取）
3. 增强 MacroCollector（更多宏观指标）
4. 优化 SyncService（增量同步）
5. 添加 GraphAnalyticsService（PageRank, Louvain）

**交付物**:
```
services/knowledge-graph/src/services/
├── event_collector.py       # 增强版
├── macro_collector.py       # 增强版
├── sync_service.py          # 增强版
├── relation_extractor.py    # 新增
├── graph_analytics.py       # 新增
└── embedding_service.py     # 新增
```

**验证标准**:
- [ ] 事件采集覆盖财报、公告、新闻、舆情
- [ ] 宏观指标包含 CPI、PPI、M2、LPR、GDP、存款准备金率
- [ ] 关系抽取能从文本中提取客户/供应商/并购关系
- [ ] PageRank 和 Louvain 算法能正常运行
- [ ] 向量嵌入能正确生成并存储到 Neo4j

---

### Phase 10.6.3: LlamaIndex Graph RAG 集成 (预计 5 天)

**目标**: 实现 Graph RAG 混合检索，将图谱数据转化为决策上下文

**任务**:
1. 配置 LlamaIndex + Neo4j GraphStore
2. 实现混合检索（语义 + 图谱）
3. 构建股票上下文查询服务
4. 实现产业链传导分析
5. 实现图谱信号生成

**交付物**:
```
services/kg-bridge/src/
├── llama_index_config.py       # LlamaIndex 配置
├── context_service.py          # 图谱上下文服务
├── rag_search.py               # Graph RAG 检索
├── signal_generator.py         # 图谱信号生成
└── routes/
    ├── context.py              # 上下文查询 API
    ├── rag_search.py           # Graph RAG 搜索 API
    └── signals.py              # 图谱信号 API
```

**核心 API**:
```python
POST /api/kg-bridge/rag-search
{
  "query": "找出受LPR下调影响且估值低的银行股",
  "symbol": "601398.SH",
  "limit": 10
}

GET /api/kg-bridge/stock-context?symbol=601398.SH

GET /api/kg-bridge/gnn-signals?symbol=601398.SH
```

**验证标准**:
- [ ] Graph RAG 能理解自然语言查询
- [ ] 混合检索结果包含语义匹配和图谱推理
- [ ] 股票上下文查询返回完整的图谱关系
- [ ] 图谱信号生成正确的 BUY/HOLD/SELL 分类

---

### Phase 10.6.4: 因果推断模块 (预计 4 天)

**目标**: 集成 DoWhy + EconML，实现实时因果验证

**任务**:
1. 配置 DoWhy 因果推断框架
2. 实现事件→股价因果验证
3. 实现宏观→行业因果验证
4. 集成混淆因素排除
5. 实现因果强度量化

**交付物**:
```
services/kg-bridge/src/
├── causal_verifier.py          # DoWhy 因果验证
├── confounding_control.py      # 混淆因素控制
└── routes/
    └── causal.py               # 因果验证 API
```

**核心 API**:
```python
GET /api/kg-bridge/causal-verification?symbol=601398.SH&event_ids=evt_001,evt_002

POST /api/kg-bridge/causal-verification/verify
{
  "symbol": "601398.SH",
  "treatment": "event_sentiment",
  "outcome": "stock_return_5d",
  "common_causes": ["market_return", "industry_return", "macro_factors"]
}
```

**验证标准**:
- [ ] 因果验证能正确识别事件对股价的因果影响
- [ ] 混淆因素（大盘走势、行业轮动）被正确排除
- [ ] 置信度评分在 0-1 范围内
- [ ] 每次决策都能实时完成因果验证（< 500ms）

---

### Phase 10.6.5: GNN 信号模块 (预计 5 天)

**目标**: 使用 PyTorch Geometric 训练图注意力网络，生成股票信号

**任务**:
1. 配置 PyTorch Geometric
2. 实现图数据加载器（从 Neo4j 加载）
3. 训练 GAT（图注意力网络）模型
4. 生成节点嵌入和信号
5. 实现每日重训调度

**交付物**:
```
services/kg-bridge/src/
├── gnn_model.py              # GAT 模型定义
├── gnn_trainer.py            # 训练器
├── gnn_signal_generator.py   # 信号生成器
├── graph_dataset.py          # 图数据加载器
└── routes/
    └── gnn.py                # GNN 信号 API
```

**训练调度**:
```python
# Celery Beat 配置
@celery.on_after_finalize.connect
def setup_periodic_tasks(sender, **kwargs):
    # 每天 18:00 重训
    sender.add_periodic_task(
        crontab(hour=18, minute=0),
        train_gnn_model.s()
    )
```

**验证标准**:
- [ ] GAT 模型能正确训练并收敛
- [ ] 节点嵌入能正确生成并存储到 Neo4j
- [ ] GNN 信号（BUY/HOLD/SELL）能正确分类
- [ ] 每日重训调度能正常运行
- [ ] 训练时间 < 30 分钟

---

### Phase 10.6.6: 流式更新模块 (预计 4 天)

**目标**: 使用 Bytewax 实现实时图谱更新和推送

**任务**:
1. 配置 Bytewax 流式处理
2. 实现事件流接入
3. 实现增量图谱更新
4. 实现 WebSocket 实时推送
5. 实现增量 PageRank 计算

**交付物**:
```
services/kg-bridge/src/
├── streaming_service.py      # Bytewax 流式处理
├── incremental_updater.py    # 增量更新器
├── websocket_broadcaster.py  # WebSocket 推送
└── routes/
    └── streaming.py          # 流式 API
```

**WebSocket 事件**:
```python
# 图谱更新事件
{
  "type": "graph_update",
  "symbol": "601398.SH",
  "change_type": "node_added|node_updated|relation_added",
  "data": {...},
  "timestamp": "2026-04-12T14:32:05Z"
}
```

**验证标准**:
- [ ] 事件流能正确处理
- [ ] 增量更新不需要全量同步
- [ ] WebSocket 推送延迟 < 2s
- [ ] 增量 PageRank 计算结果与全量计算误差 < 5%

---

### Phase 10.6.7: 前端组件开发 (预计 5 天)

**目标**: 实现双视图布局（自选股 + 全局图谱）和所有新组件

**任务**:
1. 实现自选栏组件（分组管理、快速切换）
2. 实现个体图谱可视化（力导向图）
3. 实现全局图谱可视化
4. 实现 Graph RAG 搜索组件
5. 实现因果验证展示组件
6. 实现 GNN 信号可视化组件
7. 实现实时流式更新组件
8. 实现多股对比功能

**交付物**:
```
frontend/web/src/components/knowledge-graph/
├── WatchlistPanel.tsx           # 自选栏
├── WatchlistStockItem.tsx       # 自选股列表项
├── WatchlistManager.tsx         # 自选股管理
├── GlobalKnowledgeGraph.tsx     # 全局图谱视图
├── StockKnowledgeGraph.tsx      # 个体图谱视图
├── ForceGraph.tsx               # 力导向图可视化
├── GraphRAGSearch.tsx           # Graph RAG 搜索
├── CausalVerificationPanel.tsx  # 因果验证展示
├── GNNSignalIndicator.tsx       # GNN 信号可视化
├── StreamingUpdates.tsx         # 实时流式更新
├── StockComparisonView.tsx      # 多股对比
├── NodeDetailPanel.tsx          # 节点详情（增强版）
├── KGDecisionEvidence.tsx       # 决策证据展示
├── api.ts                       # API 客户端（增强版）
├── types.ts                     # TypeScript 类型（增强版）
└── index.ts                     # 模块导出
```

**验证标准**:
- [ ] 自选栏能正确显示分组和股票
- [ ] 点击自选股能切换右侧图谱
- [ ] 全局图谱和个体图谱视图能正确切换
- [ ] Graph RAG 搜索能理解自然语言
- [ ] 因果验证结果能正确展示
- [ ] GNN 信号可视化清晰易懂
- [ ] 实时流式更新延迟 < 2s
- [ ] 多股对比功能正常工作

---

### Phase 10.6.8: 决策引擎集成 (预计 3 天)

**目标**: 将知识图谱集成到决策引擎，增强决策能力

**任务**:
1. 增强 ContextCollector（添加图谱上下文）
2. 增强 LLMEngine（添加图谱 Prompt）
3. 增强 DecisionValidator（添加图谱一致性验证）
4. 增强 DecisionLogger（添加图谱记录）

**交付物**:
```
services/decision-logger/src/
├── context_collector.py       # 增强版（添加 kg_context）
├── llm_engine.py              # 增强版（添加图谱 Prompt）
├── decision_validator.py      # 增强版（添加图谱验证）
└── decision_logger.py         # 增强版（添加图谱记录）
```

**验证标准**:
- [ ] 决策上下文包含完整的图谱信息
- [ ] LLM Prompt 包含图谱分析结果
- [ ] 决策验证包含图谱信号一致性检查
- [ ] 决策记录能正确存储到 Neo4j

---

### Phase 10.6.9: 集成测试与性能优化 (预计 4 天)

**目标**: 完整链路测试，性能优化，准备上线

**任务**:
1. 端到端功能测试
2. 性能基准测试
3. 负载测试
4. 安全测试
5. 文档编写
6. 部署脚本编写

**验证标准**:
- [ ] 所有 API 通过功能测试
- [ ] Graph RAG 搜索响应 < 1s
- [ ] 个体图谱构建 < 500ms
- [ ] 因果验证 < 500ms
- [ ] 流式更新延迟 < 2s
- [ ] 全局图谱渲染 5000+ 节点流畅 (60fps)
- [ ] 并发用户 100+ 时系统稳定
- [ ] 安全扫描无高危漏洞
- [ ] 完整的 API 文档和用户手册
- [ ] 一键部署脚本可用

---

## 实施计划总览

| 阶段 | 任务 | 预计天数 | 依赖 |
|------|------|---------|------|
| 10.6.1 | 基础设施搭建 | 3 | - |
| 10.6.2 | 全局图谱服务重构 | 4 | 10.6.1 |
| 10.6.3 | LlamaIndex Graph RAG 集成 | 5 | 10.6.2 |
| 10.6.4 | 因果推断模块 | 4 | 10.6.3 |
| 10.6.5 | GNN 信号模块 | 5 | 10.6.3 |
| 10.6.6 | 流式更新模块 | 4 | 10.6.2 |
| 10.6.7 | 前端组件开发 | 5 | 10.6.3, 10.6.4, 10.6.5 |
| 10.6.8 | 决策引擎集成 | 3 | 10.6.3, 10.6.4 |
| 10.6.9 | 集成测试与性能优化 | 4 | 所有前置阶段 |

**总计**: 37 天（约 7-8 周）

## 关键里程碑

1. **Week 1**: 基础设施搭建完成，Neo4j 和 kg-bridge 服务可用
2. **Week 2**: 全局图谱服务重构完成，数据采集和关系抽取可用
3. **Week 3**: Graph RAG 集成完成，混合检索可用
4. **Week 4**: 因果推断模块完成，实时验证可用
5. **Week 5**: GNN 信号模块完成，每日重训可用
6. **Week 6**: 流式更新模块完成，实时推送可用
7. **Week 7**: 前端组件开发完成，双视图布局可用
8. **Week 8**: 决策引擎集成完成，集成测试通过，准备上线

## 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| LlamaIndex 与 Neo4j 兼容性问题 | 集成失败 | 提前验证版本兼容性，准备备选方案 |
| GNN 训练资源消耗大 | 性能瓶颈 | 使用 mini-batch 训练，限制嵌入维度 |
| DoWhy 因果推断准确率低 | 信号不可靠 | 结合规则引擎，设置置信度阈值 |
| Bytewax 流式处理复杂度 | 开发延期 | 分阶段实施，先批量后流式 |
| 前端大量节点渲染卡顿 | 体验差 | 分层渲染、LOD、Web Worker 布局计算 |
| Neo4j 内存占用高 | 服务不稳定 | 限制堆内存，定期监控，设置 JVM 参数 |

## 文件变更清单

### 新增服务
```
services/kg-bridge/                    # 新增桥接服务
```

### 新增前端组件
```
frontend/web/src/components/knowledge-graph/
├── WatchlistPanel.tsx
├── WatchlistStockItem.tsx
├── WatchlistManager.tsx
├── GlobalKnowledgeGraph.tsx
├── StockKnowledgeGraph.tsx
├── GraphRAGSearch.tsx
├── CausalVerificationPanel.tsx
├── GNNSignalIndicator.tsx
├── StreamingUpdates.tsx
├── StockComparisonView.tsx
├── KGDecisionEvidence.tsx
├── ResizableDivider.tsx
└── BottomPanel.tsx
```

### 修改服务
```
services/knowledge-graph/src/          # 增强现有服务
services/decision-logger/src/          # 增强决策引擎
frontend/web/src/App.tsx               # 更新路由和布局
frontend/web/src/components/knowledge-graph/  # 重构现有组件
```

## 验证标准

### 功能验证
- [ ] 全局图谱能展示行业/概念/宏观/事件的完整关系
- [ ] 自选栏能正确管理分组和股票
- [ ] 点击自选股能切换右侧图谱
- [ ] Graph RAG 搜索能理解自然语言查询
- [ ] 因果验证能给出置信度评分
- [ ] GNN 信号能生成 BUY/HOLD/SELL 分类
- [ ] 实时流式更新延迟 < 2s
- [ ] 多股对比功能正常工作

### 性能验证
- [ ] 全局图谱渲染 5000+ 节点流畅 (60fps)
- [ ] Graph RAG 搜索响应 < 1s
- [ ] 个体图谱构建 < 500ms
- [ ] 因果验证 < 500ms
- [ ] 流式更新延迟 < 2s

### 数据验证
- [ ] 全局图谱包含所有 A 股股票 (~5000+)
- [ ] 行业分类正确 (申万一级/二级/三级)
- [ ] 近 30 天事件完整
- [ ] 宏观指标数据正确
- [ ] GNN 嵌入能正确生成
