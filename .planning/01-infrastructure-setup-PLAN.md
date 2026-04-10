# Phase 1: Infrastructure Setup - Implementation Plan

## Overview

**目标**：建立项目骨架，配置开发环境和数据库

**预计工期**：2-3天（1人）

**前置条件**：
- Node.js 18+ 和 npm/pnpm
- Python 3.10+
- Docker 和 Docker Compose 已安装

## Task Dependencies

```
Task 1 (项目结构) ──┬──> Task 2 (Docker Compose)
                   ├──> Task 3 (FastAPI 后端)
                   └──> Task 4 (React 前端)
Task 3 + Task 4 ────────> Task 5 (共享类型包)
Task 1-5 ────────────────> Task 6 (CI/CD)
```

---

## Task 1: 初始化项目目录结构

### 1.1 创建 Monorepo 根结构

创建以下目录树：

```
quant-platform/
├── apps/
│   ├── web/
│   ├── api/
│   └── worker/
├── packages/
│   ├── shared/
│   └── strategy-sdk/
├── services/
│   ├── market-data/
│   ├── backtest/
│   ├── order-execution/
│   └── risk-management/
├── infrastructure/
│   └── docker/
├── .github/
│   └── workflows/
├── .editorconfig
├── .gitignore
├── .prettierrc
├── package.json
├── pnpm-workspace.yaml
└── README.md
```

### 1.2 创建根 package.json

```json
{
  "name": "quant-platform",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "concurrently \"npm run dev:api\" \"npm run dev:web\"",
    "dev:api": "npm run dev --prefix apps/api",
    "dev:web": "npm run dev --prefix apps/web",
    "build": "npm run build --workspaces",
    "lint": "eslint apps/**/*.{ts,tsx} packages/**/*.{ts,tsx}",
    "typecheck": "tsc --noEmit --project packages/shared"
  },
  "devDependencies": {
    "concurrently": "^8.2.2",
    "eslint": "^8.56.0",
    "prettier": "^3.1.1",
    "typescript": "^5.3.3"
  },
  "engines": {
    "node": ">=18",
    "npm": ">=9"
  }
}
```

### 1.3 创建 pnpm-workspace.yaml

```yaml
packages:
  - 'apps/*'
  - 'packages/*'
  - 'services/*'
```

### 1.4 创建 .gitignore 和 .editorconfig

**.gitignore** 需覆盖 node_modules、dist、env、Python缓存、Docker等。
**.editorconfig** 统一缩进（TS用2空格，Python用4空格）。

**验证**：
- `ls -R` 确认目录结构
- `pnpm install` 确保workspace被正确识别

---

## Task 2: 配置 Docker Compose

### 2.1 创建 docker-compose.yml

**文件**：`infrastructure/docker/docker-compose.yml`

```yaml
version: '3.8'

services:
  postgres:
    image: timescale/timescaledb:latest-pg16
    container_name: quant-postgres
    environment:
      POSTGRES_USER: quant
      POSTGRES_PASSWORD: quant_password
      POSTGRES_DB: quant_platform
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init-db:/docker-entrypoint-initdb.d
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U quant -d quant_platform"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - quant-network

  redis:
    image: redis:7-alpine
    container_name: quant-redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - quant-network

  pgadmin:
    image: dpage/pgadmin4:latest
    container_name: quant-pgadmin
    environment:
      PGADMIN_DEFAULT_EMAIL: admin@quant.com
      PGADMIN_DEFAULT_PASSWORD: admin
    ports:
      - "5050:80"
    depends_on:
      - postgres
    networks:
      - quant-network

volumes:
  postgres_data:
    driver: local
  redis_data:
    driver: local

networks:
  quant-network:
    driver: bridge
```

### 2.2 创建数据库初始化脚本

**文件**：`infrastructure/docker/init-db/init.sql`

启用 TimescaleDB 扩展，创建 OHLCV 超表、复权因子表、用户表等基础schema。

**验证**：
- `docker compose -f infrastructure/docker/docker-compose.yml up -d`
- `docker ps` 确认容器运行
- `docker exec quant-postgres psql -U quant -d quant_platform -c "\dt"`
- `docker exec quant-redis redis-cli ping` 返回 PONG

---

## Task 3: 搭建 FastAPI 后端骨架

### 3.1 创建项目结构

```
apps/api/
├── src/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── routes/
│   │   └── health.py
│   └── models/
│       └── __init__.py
├── requirements.txt
├── Dockerfile
├── .env
├── .env.example
└── pyproject.toml
```

### 3.2 核心文件

**main.py** — FastAPI 应用入口，配置 CORS，注册 health router

**config.py** — 使用 pydantic-settings 管理配置（数据库、Redis、CORS）

**database.py** — SQLAlchemy 异步会话管理，init_db 初始化

**routes/health.py** — 健康检查接口（`/api/health`、`/api/health/db`）

**requirements.txt**：
```
fastapi==0.109.0
uvicorn[standard]==0.27.0
pydantic==2.5.3
pydantic-settings==2.1.0
sqlalchemy[asyncio]==2.0.25
asyncpg==0.29.0
alembic==1.13.1
psycopg2-binary==2.9.9
redis==5.0.1
python-multipart==0.0.6
```

**.env**：
```
DEBUG=True
POSTGRES_USER=quant
POSTGRES_PASSWORD=quant_password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=quant_platform
REDIS_HOST=localhost
REDIS_PORT=6379
```

**验证**：
- `cd apps/api && pip install -r requirements.txt`
- `uvicorn src.main:app --reload`
- `http://localhost:8000` 返回 API 信息
- `http://localhost:8000/api/health` 返回健康状态
- `http://localhost:8000/api/health/db` 确认数据库连接
- `http://localhost:8000/docs` 显示 Swagger UI

---

## Task 4: 搭建 React + TypeScript 前端骨架

### 4.1 使用 Vite 创建项目

```bash
cd apps
npm create vite@latest web -- --template react-ts
```

### 4.2 配置 Vite

**vite.config.ts** — 配置路径别名 `@`，API 代理到 `http://localhost:8000`

**package.json** — 添加依赖：react-router-dom, echarts, axios

### 4.3 创建核心组件

**App.tsx** — 路由配置，根路径渲染 HomePage

**pages/HomePage.tsx** — 展示平台标题，调用 `/api/health` 显示系统状态

**App.css** — 基础样式

**验证**：
- `cd apps/web && npm install`
- `npm run dev`
- `http://localhost:3000` 显示 "Quant Platform" 页面
- 页面正确显示后端健康状态
- `npm run build` 无错误

---

## Task 5: 配置共享类型包

### 5.1 创建包结构

```
packages/shared/
├── src/
│   ├── index.ts
│   ├── types/
│   │   ├── market.ts
│   │   ├── order.ts
│   │   └── common.ts
│   └── utils/
│       └── format.ts
├── package.json
└── tsconfig.json
```

### 5.2 核心类型定义

**market.ts** — OHLCV, Stock, MarketDataQuery, Frequency

**order.ts** — OrderSide, OrderType, OrderStatus, Order, Trade

**common.ts** — ApiResponse, PaginatedResponse, PaginationParams

### 5.3 包配置

**package.json**：
```json
{
  "name": "@quant-platform/shared",
  "version": "0.1.0",
  "main": "./dist/index.js",
  "types": "./dist/index.d.ts",
  "scripts": {
    "build": "tsc",
    "dev": "tsc --watch",
    "typecheck": "tsc --noEmit"
  },
  "devDependencies": {
    "typescript": "^5.3.3"
  }
}
```

**验证**：
- `cd packages/shared && npm install && npm run build`
- 确认 `dist/` 目录生成
- 在 apps/api 或 apps/web 中可 import 类型

---

## Task 6: 配置 CI/CD 基础流程

### 6.1 GitHub Actions 工作流

**文件**：`.github/workflows/ci.yml`

包含以下 job：
- **lint-and-typecheck** — Node.js 18，运行 lint 和 typecheck
- **test-backend** — Python 3.10，启动 PostgreSQL + Redis 服务，运行 pytest
- **docker-build** — 构建 Docker 镜像

### 6.2 代码质量工具

**.eslintrc.json** — TypeScript ESLint 配置
**.prettierrc** — 代码格式化配置

**验证**：
- 推送到分支后 GitHub Actions 自动运行
- 所有 job 通过

---

## 验收标准清单

- [ ] `docker compose -f infrastructure/docker/docker-compose.yml up -d` 启动 PostgreSQL、Redis、pgAdmin
- [ ] `docker exec quant-postgres psql -U quant -d quant_platform -c "SELECT 1"` 成功
- [ ] `docker exec quant-redis redis-cli ping` 返回 PONG
- [ ] 后端 `http://localhost:8000` 返回 API 信息
- [ ] 后端 `http://localhost:8000/api/health` 返回健康状态
- [ ] 后端 `http://localhost:8000/api/health/db` 确认数据库连接
- [ ] 前端 `http://localhost:3000` 显示 "Quant Platform" 页面
- [ ] 前端正确显示 API 健康状态
- [ ] `pnpm install` 在根目录正常工作
- [ ] `pnpm run lint` 通过
- [ ] `pnpm run typecheck` 通过
- [ ] GitHub Actions CI 流水线在推送时成功运行
