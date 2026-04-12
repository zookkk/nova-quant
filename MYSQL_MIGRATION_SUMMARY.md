# MySQL 数据库迁移总结

## 迁移概述

**迁移时间**: 2026-04-12
**迁移原因**: 技术栈统一（公司其他系统都使用 MySQL，需要统一技术栈）
**目标版本**: MySQL 8.4

## 已完成的变更

### 1. Docker 基础设施

**文件**: `infrastructure/docker/docker-compose.yml`

- 将 `timescale/timescaledb:latest-pg16` 替换为 `mysql:8.4`
- 容器名称从 `quant-postgres` 改为 `quant-mysql`
- 环境变量从 `POSTGRES_*` 改为 `MYSQL_*`
- 健康检查从 `pg_isready` 改为 `mysqladmin ping`
- pgadmin 替换为 adminer
- 所有服务的数据库连接 URL 从 `postgresql://` 改为 `mysql+aiomysql://`
- 端口从 5432 改为 3306

### 2. SQL 初始化脚本

**新建文件**:

- `00-mysql-init.sql` - MySQL 用户权限授予脚本
- `01-market-data-mysql.sql` - 市场数据表（使用 RANGE 分区替代 TimescaleDB 超表）
- `02-agent-decisions-mysql.sql` - Agent 决策表（物化视图改为普通表 + Event Scheduler）

**关键转换**:

| PostgreSQL 特性 | MySQL 替代方案 |
|---|---|
| TimescaleDB 超表 | MySQL RANGE 分区（按月） |
| pgvector | JSON 存储（暂缓向量搜索） |
| JSONB | JSON（MySQL 原生类型） |
| UUID + gen_random_uuid() | CHAR(36) + UUID() |
| TIMESTAMPTZ | DATETIME（UTC 存储） |
| 物化视图 | 普通表 + Event Scheduler |
| SERIAL | AUTO_INCREMENT |
| PL/pgSQL 函数 | MySQL DELIMITER 触发器 |

### 3. 服务配置

**更新的文件** (7个):

- `services/api-gateway/src/config.py`
- `services/market-data/src/config.py`
- `services/backtest/src/config.py`
- `services/order-execution/src/config.py`
- `services/risk-management/src/config.py`
- `services/decision-logger/src/config.py`

所有配置从 `POSTGRES_*` 环境变量改为 `MYSQL_*`，连接串改为 `mysql+aiomysql://`。

### 4. SQLAlchemy 模型

**更新的文件** (6个):

- `services/api-gateway/src/models/agent.py`
- `services/api-gateway/src/models/market_data.py`
- `services/decision-logger/src/models/agent.py`
- `services/order-execution/src/models.py`
- `services/backtest/src/models.py`

移除了 `sqlalchemy.dialects.postgresql` 导入（UUID、JSONB、TIMESTAMP），改为跨平台类型：
- `UUID` → `String(36)` + Python 端 `uuid.uuid4()`
- `JSONB` → `Text`（JSON 序列化为字符串）
- `TIMESTAMP(timezone=True)` → `DateTime`

### 5. Python 依赖

**更新的文件** (8个):

- `services/api-gateway/requirements.txt`
- `services/market-data/requirements.txt`
- `services/backtest/requirements.txt`
- `services/order-execution/requirements.txt`
- `services/risk-management/requirements.txt`
- `services/decision-logger/requirements.txt`
- `services/worker/requirements.txt`

依赖替换：
- `asyncpg>=0.29.0` → `aiomysql>=0.2.0`
- `psycopg2-binary>=2.9.9` → `pymysql>=1.1.0`

### 6. 数据库连接层

**更新的文件** (3个):

- `services/api-gateway/src/database.py`
- `services/decision-logger/src/database.py`

添加了 MySQL 特定的连接池配置：
- `pool_pre_ping=True` - 连接前 ping 检测
- `pool_recycle=3600` - 每小时回收连接

## 验证

```bash
# 验证 docker-compose 配置
cd infrastructure/docker && docker compose config > /dev/null && echo "VALID" || echo "INVALID"
# 输出: VALID
```

## 后续步骤

1. **启动 MySQL 容器**: `docker compose up -d mysql`
2. **验证数据库初始化**: `docker exec quant-mysql mysql -u quant -pquant_password -e "SHOW DATABASES;"`
3. **安装新的 Python 依赖**: `pip install -r services/*/requirements.txt`
4. **运行服务**: 所有服务应该能够正常连接到 MySQL

## 注意事项

1. **向量搜索**: pgvector 功能已暂缓，embedding 存储为 JSON。待 MySQL 8.4 Docker 镜像稳定后可升级到原生 VECTOR 类型。
2. **时区处理**: 所有时间字段使用 DATETIME，建议在应用层统一使用 UTC。
3. **分区维护**: 已配置 MySQL Event Scheduler 每月自动创建新分区。
4. **物化视图**: 改为普通表 + 定时刷新，数据实时性有轻微延迟。

## 回滚计划

如果需要回滚到 PostgreSQL：

1. 恢复 `docker-compose.yml` 中的 PostgreSQL 配置
2. 恢复原始 SQL 初始化脚本
3. 恢复 `asyncpg` 和 `psycopg2-binary` 依赖
4. 恢复模型文件中的 PostgreSQL 特定类型
