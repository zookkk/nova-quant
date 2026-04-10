# AI Agent 决策日志系统部署文档

## 概述

AI Agent 决策日志系统为量化交易平台提供完整的 AI 决策支持，包括：
- 结构化决策信息收集和持久化
- 数据压缩提炼和渐进式加载
- 决策理由完整记录
- 流式输出实时展示
- LLM 增强策略框架（市场状态检测 + 元策略 + 置信度加权）

## 前置要求

1. PostgreSQL 15 + TimescaleDB 运行中
2. Redis 运行中
3. LLM API 密钥（Claude/OpenAI）

## 部署步骤

### 1. 安装 pgvector 扩展

```bash
# 进入 PostgreSQL 容器
docker exec -it quant-postgres psql -U quant -d quant_platform

# 安装 pgvector 扩展
CREATE EXTENSION IF NOT EXISTS vector;

# 验证安装
SELECT * FROM pg_extension WHERE extname = 'vector';
```

### 2. 运行数据库迁移

```bash
# 方式一：通过 Docker Compose 自动迁移
docker compose up -d decision-logger

# 方式二：手动运行迁移脚本
docker exec -it quant-postgres psql -U quant -d quant_platform -f /docker-entrypoint-initdb.d/09-agent-decision-logging.sql
```

### 3. 配置环境变量

```bash
# 复制环境变量模板
cd services/decision-logger
cp .env.example .env

# 编辑 .env 文件，设置 LLM API 密钥
vi .env
# 设置 LLM_API_KEY=your_claude_api_key
```

### 4. 启动服务

```bash
# 启动所有服务
docker compose up -d decision-logger

# 查看日志
docker compose logs -f decision-logger

# 健康检查
curl http://localhost:8080/health
```

### 5. 验证部署

```bash
# 检查 pgvector 扩展
docker exec -it quant-postgres psql -U quant -d quant_platform -c "SELECT * FROM pg_extension WHERE extname = 'vector';"

# 检查决策表
docker exec -it quant-postgres psql -U quant -d quant_platform -c "SELECT COUNT(*) FROM agent.decisions;"

# 检查 HNSW 索引
docker exec -it quant-postgres psql -U quant -d quant_platform -c "SELECT indexname FROM pg_indexes WHERE indexdef LIKE '%hnsw%';"

# 健康检查
curl http://localhost:8080/health
```

## WebSocket 端点

### 决策实时推送
```
ws://localhost:8000/api/ws/agent/decisions
```

查询参数：
- `strategy_id`: 按策略ID过滤
- `symbol`: 按标的过滤

### 全部决策推送（管理面板）
```
ws://localhost:8000/api/ws/agent/decisions/all
```

## API 端点

决策日志 API 将在后续阶段实现，包括：
- `GET /api/agent/decisions` - 查询决策列表
- `GET /api/agent/decisions/{id}` - 获取决策详情
- `GET /api/agent/decisions/{id}/events` - 获取决策事件流
- `GET /api/agent/decisions/stats` - 获取决策统计
- `POST /api/agent/decisions/{id}/reproduce` - 重现决策

## 监控

### 关键指标

1. **决策延迟**: 从数据收集到决策生成的总时间
2. **LLM 推理时间**: LLM API 调用耗时
3. **决策一致性**: 相同输入产生相同输出的比例
4. **WebSocket 连接数**: 实时推送的活跃连接数

### 日志

```bash
# 查看服务日志
docker compose logs -f decision-logger

# 查看 PostgreSQL 日志
docker compose logs -f postgres

# 查看特定决策的审计日志
docker exec -it quant-postgres psql -U quant -d quant_platform -c "SELECT * FROM agent.decision_audit_log WHERE decision_id = 'uuid' ORDER BY sequence_num;"
```

## 故障排除

### pgvector 扩展安装失败

```sql
-- 检查是否已安装
SELECT * FROM pg_extension WHERE extname = 'vector';

-- 如果失败，尝试重新安装
DROP EXTENSION IF EXISTS vector;
CREATE EXTENSION vector;
```

### 决策表不存在

```sql
-- 检查表是否存在
SELECT tablename FROM pg_tables WHERE schemaname = 'agent';

-- 如果不存在，重新运行迁移
\i /docker-entrypoint-initdb.d/09-agent-decision-logging.sql
```

### WebSocket 连接失败

1. 检查 API 服务是否运行：`docker compose ps`
2. 检查端口是否开放：`netstat -tlnp | grep 8000`
3. 检查防火墙设置

## 备份和恢复

### 备份决策数据

```bash
# 备份决策表
docker exec -it quant-postgres pg_dump -U quant -d quant_platform -t agent.decisions -t agent.decision_events -t agent.decision_audit_log > decisions_backup.sql

# 备份上下文快照
docker exec -it quant-postgres pg_dump -U quant -d quant_platform -t agent.context_snapshots > context_backup.sql
```

### 恢复决策数据

```bash
docker exec -i quant-postgres psql -U quant -d quant_platform < decisions_backup.sql
```

## 性能优化

### 索引优化

决策表已配置以下索引：
- `(strategy_id, symbol, exchange, timestamp DESC)` - 常用查询
- `(confidence DESC)` - 高置信度过滤
- HNSW 向量索引 - 相似场景检索

### 压缩策略

TimescaleDB 自动压缩 7 天前的数据：
```sql
-- 查看压缩状态
SELECT * FROM timescaledb_information.compressed_hypertables;

-- 手动触发压缩
SELECT compress_chunk(chunk) FROM show_chunks('agent.decisions');
```

## 安全注意事项

1. **LLM API 密钥**: 通过环境变量注入，不要硬编码
2. **数据库密码**: 修改默认密码
3. **WebSocket 认证**: 生产环境添加 JWT 认证
4. **API 限流**: 添加请求频率限制防止滥用
