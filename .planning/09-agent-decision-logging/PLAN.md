# 阶段 9：AI Agent 决策日志系统

## 目标

构建支持 AI Agent 实时交易决策的日志系统，包括：
1. 结构化决策信息收集和持久化
2. 数据压缩提炼和渐进式加载（应对 LLM 上下文窗口限制）
3. 决策理由完整记录
4. 流式输出实时展示
5. 与现有量化策略的 LLM 增强集成

## 验收标准

- [ ] Agent 决策所需的市场数据、持仓、风险状态等关键信息可被结构化收集和查询
- [ ] 支持数据压缩提炼，能够在 LLM 上下文窗口限制内提供决策所需信息
- [ ] 每个 Agent 决策的完整推理过程被持久化存储，包含决策依据、置信度、备选方案
- [ ] 前端支持决策日志的流式实时展示，包括决策理由、关键指标、执行结果
- [ ] 支持按时间、标的、决策类型进行索引和检索
- [ ] 数据分层存储：热数据快速访问，冷数据压缩归档
- [ ] LLM 决策与现有量化策略集成（市场状态检测 + 元策略 + 置信度加权）
- [ ] 决策确定性保障：相同输入产生相同输出，可重现验证

---

## 任务分解

### 任务 1：数据库扩展（pgvector + 决策表）

**文件**：`apps/api/src/database.py`, `infrastructure/docker/docker-compose.yml`

**任务**：
- [ ] 在 `docker-compose.yml` 中添加 pgvector 扩展配置
- [ ] 创建数据库迁移脚本，添加以下表：
  - `agent_decisions` - 决策记录主表
  - `decision_events` - 决策事件流
  - `context_snapshots` - 上下文快照（压缩后）
  - `decision_audit_log` - 审计日志（Merkle Tree）
  - `market_regimes` - 市场状态记录
  - `prompt_versions` - Prompt 模板版本控制
- [ ] 创建 pgvector HNSW 索引
- [ ] 配置 TimescaleDB 压缩策略（7天自动压缩）

**验收**：
```sql
-- 验证 pgvector 扩展
SELECT * FROM pg_extension WHERE extname = 'vector';

-- 验证决策表
SELECT COUNT(*) FROM agent_decisions;

-- 验证向量索引
SELECT indexname FROM pg_indexes WHERE indexdef LIKE '%hnsw%';
```

---

### 任务 2：决策上下文收集服务

**文件**：`services/decision-logger/src/context_collector.py`

**任务**：
- [ ] 实现 `ContextCollector` 类，收集以下数据：
  - 市场数据（从 TimescaleDB 获取 OHLCV）
  - 技术指标（MA、RSI、MACD、布林带等）
  - 持仓状态（从 order-execution 服务同步）
  - 风险状态（从 risk-management 服务同步）
  - 历史相似场景（通过 pgvector 检索）
- [ ] 实现数据压缩逻辑：
  - 关键指标提取（从原始数据中提取15-20个关键特征）
  - Embedding 生成（使用 text-embedding-3-small）
  - int8 量化（embedding 压缩）
- [ ] 实现上下文快照存储

**验收**：
```python
collector = ContextCollector()
snapshot = await collector.collect(symbol="000001.SZ", timestamp=datetime.utcnow())
assert snapshot.key_metrics  # 包含压缩后的关键指标
assert snapshot.embedding     # 包含量化后的 embedding
```

---

### 任务 3：决策日志服务

**文件**：`services/decision-logger/src/decision_logger.py`

**任务**：
- [ ] 实现 `DecisionLogger` 服务：
  - `log_decision()` - 记录决策
  - `get_decision()` - 查询决策
  - `stream_decisions()` - 流式推送决策
- [ ] 实现决策哈希生成（SHA256，用于可重现性验证）
- [ ] 实现审计日志（Merkle Tree 结构）
- [ ] 实现决策血缘追踪（输入特征哈希 + 模型版本 + 输出哈希）

**验收**：
```python
logger = DecisionLogger()
decision_id = await logger.log_decision(decision)
retrieved = await logger.get_decision(decision_id)
assert retrieved.action == decision.action
assert retrieved.checksum == decision.checksum  # 完整性验证
```

---

### 任务 4：确定性 LLM 决策引擎

**文件**：`services/decision-logger/src/llm_engine.py`

**任务**：
- [ ] 实现 `LLMEngine` 类：
  - `decide()` - 生成决策（temperature=0, seed=42）
  - `validate()` - 多阶段验证（Schema + 规则 + 置信度 + 共识）
  - `reproduce()` - 重现历史决策
- [ ] 实现版本化 Prompt 模板：
  - 系统提示（固定角色设定）
  - 上下文模板（标准化数据格式化）
  - Few-shot 示例（固定示例集）
  - 输出 Schema（Pydantic JSON Schema）
- [ ] 实现 RAG 事实锚定（从 PostgreSQL 检索可验证数据）
- [ ] 实现一致性检查（3次独立调用投票）

**验收**：
```python
engine = LLMEngine()
# 两次相同输入产生相同输出
decision1 = await engine.decide(context)
decision2 = await engine.decide(context)
assert decision1.action == decision2.action
assert decision1.confidence == decision2.confidence
```

---

### 任务 5：LLM 增强策略框架（模式2+3+4）

**文件**：`packages/strategy-sdk/src/strategy_sdk/llm_enhanced.py`

**任务**：
- [ ] 实现 `MarketRegimeDetector`（模式4：市场状态检测）
  - 检测6种市场状态：trending_up, trending_down, ranging, high_volatility, low_volatility, transitioning
  - 基于技术指标 + LLM 分类
- [ ] 实现 `EnsembleEngine`（模式3：元策略融合）
  - 多策略信号融合
  - 策略权重计算
- [ ] 实现 `ConfidenceAdjuster`（模式2：置信度加权）
  - 市场状态适配度调整
  - 波动率调整
  - 数据质量调整
  - 仓位计算（Kelly 简化版）
- [ ] 实现 `LLMEnhancedStrategy`（统一框架）
  - 组合三种模式的分层决策流水线

**验收**：
```python
strategy = LLMEnhancedStrategy(strategies, llm_engine, config)
await strategy.on_bar(bar, context)
# 验证决策包含完整推理链
assert context.last_decision.regime  # 市场状态
assert context.last_decision.adjustments  # 置信度调整明细
```

---

### 任务 6：WebSocket 实时推送

**文件**：`apps/api/src/routes/websocket_agent.py`

**任务**：
- [ ] 扩展现有 WebSocket `ConnectionManager`
- [ ] 实现新端点 `WS /api/ws/agent/decisions`
- [ ] 定义推送消息格式：
  ```json
  {
    "type": "decision_update",
    "phase": "context_collecting|analyzing|decided|executing",
    "decision_id": "uuid",
    "payload": { /* 阶段性数据 */ },
    "timestamp": "2026-04-10T10:30:00Z"
  }
  ```
- [ ] 实现决策事件广播（Celery 任务触发）
- [ ] 实现订阅管理（按策略ID、标的过滤）

**验收**：
```python
# 前端连接测试
ws = WebSocketClient("ws://localhost:8000/api/ws/agent/decisions?strategy_id=xxx")
await ws.connect()
message = await ws.receive()
assert message["type"] == "decision_update"
assert "decision_id" in message
```

---

### 任务 7：前端决策日志展示

**文件**：`apps/web/src/components/agent/`

**子组件**：

#### 7.1 决策日志列表 `DecisionLogList.tsx`
- [ ] 按时间倒序展示决策列表
- [ ] 支持按标的、决策类型（buy/sell/hold）、置信度范围过滤
- [ ] 支持按市场状态（regime）过滤
- [ ] 支持分页和无限滚动
- [ ] 决策卡片展示：时间、标的、动作、置信度、市场状态、简要理由
- [ ] 新决策动画提示（高亮 + 滑入效果）

#### 7.2 决策详情面板 `DecisionDetailPanel.tsx`
- [ ] 完整决策理由（markdown 渲染）
- [ ] 关键指标表格（价格、涨跌幅、成交量、技术指标）
- [ ] 置信度调整明细（市场状态系数、波动率系数、数据质量系数等）
- [ ] 历史相似场景列表（通过向量检索找到）
- [ ] 决策执行状态（pending → executing → completed）
- [ ] 决策哈希和验证状态

#### 7.3 实时决策流 `DecisionStream.tsx`
- [ ] WebSocket 连接管理（自动重连）
- [ ] 实时决策事件展示（时间线风格）
- [ ] 决策阶段状态更新（context_collecting → analyzing → decided → executing）
- [ ] 新决策通知（浏览器通知 + 声音提示，可配置）
- [ ] 暂停/恢复推送控制

#### 7.4 决策对比 `DecisionComparison.tsx`
- [ ] 选择多个决策进行对比
- [ ] 并排展示决策理由和关键指标
- [ ] 展示决策结果对比（盈亏、执行价格等）
- [ ] 差异高亮显示

#### 7.5 市场状态仪表盘 `MarketRegimeDashboard.tsx`
- [ ] 当前市场状态展示（大字体 + 颜色编码）
- [ ] 市场状态历史变化时间线
- [ ] 各市场状态下的策略表现统计
- [ ] 状态转换预警

**验收**：
- 决策列表流畅展示，无卡顿（60fps）
- 实时推送延迟 < 500ms
- 决策详情完整展示所有字段
- 支持按时间、标的、类型、市场状态筛选
- WebSocket 断线自动重连

---

### 任务 8：数据压缩和渐进式加载

**文件**：`services/decision-logger/src/compression.py`

**任务**：
- [ ] 实现三层数据压缩：
  - L1 热数据（0-7天）：原始数据 + 索引
  - L2 温数据（7-90天）：关键指标 + embedding
  - L3 冷数据（90天+）：统计摘要 + embedding 引用
- [ ] 实现渐进式加载策略：
  - 决策时先加载 L1 热数据
  - 根据决策类型动态加载 L2/L3
  - 通过向量相似度检索历史相似场景
- [ ] 实现 TimescaleDB 压缩策略配置
- [ ] 实现冷数据归档到 S3/Parquet

**验收**：
```python
compressor = DataCompressor()
# 验证压缩率
original_size = len(raw_data)
compressed = await compressor.compress(raw_data)
assert len(compressed) < original_size * 0.35  # 至少65%压缩率

# 验证解压后可用性
decompressed = await compressor.decompress(compressed)
assert decompressed.key_metrics == raw_data.key_metrics
```

---

### 任务 9：决策重现和验证系统

**文件**：`services/decision-logger/src/reproducer.py`

**任务**：
- [ ] 实现 `DecisionReproducer` 类：
  - `reproduce()` - 重现历史决策
  - `verify()` - 验证重现结果与原始决策一致
  - `batch_verify()` - 批量验证历史决策
- [ ] 实现决策完整性检查：
  - 输入特征哈希验证
  - 输出哈希验证
  - Merkle Tree 路径验证
- [ ] 实现定期一致性报告
  - 每日自动验证最近24小时决策
  - 生成一致性统计报告
  - 异常决策告警

**验收**：
```python
reproducer = DecisionReproducer()
result = await reproducer.reproduce(decision_id)
assert result.is_identical  # 重现结果与原始决策一致
assert result.hash_match    # 哈希验证通过
```

---

### 任务 10：配置和部署

**文件**：`services/decision-logger/config.yaml`, `infrastructure/docker/docker-compose.yml`

**任务**：
- [ ] 添加 decision-logger 服务到 docker-compose
- [ ] 配置 LLM API 密钥管理
- [ ] 配置 Celery 定时任务（决策验证、数据压缩、冷数据归档）
- [ ] 配置监控和告警
- [ ] 编写部署文档

**验收**：
```bash
docker compose up -d decision-logger
docker compose logs decision-logger  # 服务正常启动
```

---

## 依赖关系

```
任务1（数据库） → 任务2（上下文收集） → 任务3（决策日志）
                                    ↓
任务1（数据库） → 任务4（LLM引擎） → 任务5（增强策略） → 任务6（WebSocket）
                                    ↓
                              任务7（前端展示）

任务2 → 任务8（数据压缩）
任务3 → 任务9（决策重现）
任务10（部署）依赖所有其他任务
```

## 预计工作量

| 任务 | 预计时间 | 复杂度 |
|------|----------|--------|
| 任务1：数据库扩展 | 2小时 | 低 |
| 任务2：上下文收集 | 4小时 | 中 |
| 任务3：决策日志 | 3小时 | 中 |
| 任务4：LLM引擎 | 6小时 | 高 |
| 任务5：增强策略 | 8小时 | 高 |
| 任务6：WebSocket | 3小时 | 中 |
| 任务7：前端展示 | 10小时 | 高 |
| 任务8：数据压缩 | 4小时 | 中 |
| 任务9：决策重现 | 3小时 | 中 |
| 任务10：部署 | 2小时 | 低 |

**总计**：约 45 小时

## 风险

1. **LLM API 成本**：频繁调用可能产生较高费用
   - 缓解：使用缓存、批量调用、选择性调用
2. **决策延迟**：LLM 推理可能增加决策延迟
   - 缓解：异步处理、流式推送、超时控制
3. **数据一致性**：LLM 决策与策略执行可能不同步
   - 缓解：事务性写入、幂等性设计
4. **可重现性验证**：LLM 模型版本变化可能影响重现性
   - 缓解：模型版本锁定、定期回归测试
