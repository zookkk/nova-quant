# START.md — 项目启动指南

快速启动 Quant Platform 的完整指南。

---

## 🚀 快速开始（5 分钟）

### 方式一：npm scripts（推荐）

```bash
# 启动前后端开发服务
npm start

# 或者用 pnpm
pnpm start
```

✅ 这会启动：
- API 网关: http://localhost:8000
- Web 应用: http://localhost:5173

### 方式二：Make 命令（如果安装了 make）

```bash
# 启动开发环境
make start

# 或者启动所有服务（包括 Docker）
make start-all
```

### 方式三：直接运行脚本

```bash
# 快速开发启动（推荐日常开发）
bash start.dev.sh

# 完整堆栈启动（所有微服务）
bash start.full.sh
```

---

## 📋 启动命令详解

# 开发命令
make build              # 构建
make lint               # 检查
make typecheck          # TS 类型检查
make clean              # 清理缓存
```

### 3️⃣ **使用 Bash 脚本**（自动化）

```bash
# 完整启动（在一个终端）
bash start.sh

# 完全自动化（后台运行所有服务）
bash start-all.sh
```

---

## 🔄 完整启动流程

### 步骤 1：安装依赖
```bash
pnpm install
```

### 步骤 2：启动基础设施（PostgreSQL + Redis）
```bash
# 选项 A：Docker（推荐）
docker-compose -f infrastructure/docker/compose/docker-compose.yml up -d

# 选项 B：本地安装
# 手动启动 PostgreSQL (localhost:5432) 和 Redis (localhost:6379)
```

### 步骤 3：启动后端服务
```bash
# 在终端 1 中
npm run dev:api

# 如或果需要启动所有后端服务
npm run dev --prefix services/api-gateway
npm run dev --prefix services/market-data    # 可选
npm run dev --prefix services/worker         # 可选
```

### 步骤 4：启动前端应用
```bash
# 在终端 2 中
npm run dev:web
```

### 步骤 5：访问应用
```
📱 前端：http://localhost:5173
🔌 API：http://localhost:8000
📊 Swagger UI：http://localhost:8000/docs
🗄️  PgAdmin：http://localhost:5050 (admin/admin)
```

---

## 🛠️ 开发工作流

### 启动完整开发环境（一条命令）

```bash
# 前后端一起启动
npm run dev

# 前提：需要先启动数据库
npm run start:infra
```

### 仅启动特定服务
```bash
# 后端 API 网关
npm run dev:api

# 前端应用
npm run dev:web

# 特定后端服务
npm run dev --prefix services/market-data
npm run dev --prefix services/backtest
npm run dev --prefix services/worker
```

### 生产构建
```bash
# 构建所有模块
npm run build

# 构建特定模块
npm run build --prefix services/api-gateway
npm run build --prefix frontend/web
```

---

## 📊 完整启动时间表

| 步骤 | 命令 | 耗时 | 说明 |
|-----|------|------|------|
| 1 | `pnpm install` | 2-5 分钟 | 首次运行 |
| 2 | `npm run start:infra` | 30 秒 | Docker 启动 |
| 3 | `npm run dev:api` | 10 秒 | 后端启动 |
| 4 | `npm run dev:web` | 15 秒 | 前端启动 |
| **总计** | - | **1-2 分钟** | 完整启动 |

---

## 🐛 常见问题

### Q：端口被占用
```bash
# 查找占用端口的进程
lsof -i :8000    # API
lsof -i :5173    # 前端
lsof -i :5432    # PostgreSQL
lsof -i :6379    # Redis

# 杀死进程
kill -9 <PID>
```

### Q：数据库连接失败
```bash
# 检查 Docker 状态
docker-compose -f infrastructure/docker/compose/docker-compose.yml ps

# 查看日志
npm run start:infra:logs

# 重启
npm run start:infra:down && npm run start:infra
```

### Q：前端无法连接后端
```bash
# 确保后端在运行
curl http://localhost:8000/api/health

# 检查 CORS 配置
cat services/api-gateway/src/main.py | grep -i cors

# 重启后端
npm run dev:api
```

### Q：依赖安装失败
```bash
# 清理缓存
rm -rf node_modules pnpm-lock.yaml
pnpm install
```

---

## 🚨 停止服务

```bash
# 停止前端（Ctrl+C）
# 在终端中按 Ctrl+C

# 停止后端（Ctrl+C）
# 在终端中按 Ctrl+C

# 停止数据库
npm run start:infra:down

# 或
docker-compose -f infrastructure/docker/compose/docker-compose.yml down
```

---

## 📁 项目结构

```
quant-platform/
├── services/          # 后端微服务
│   ├── api-gateway/   # API 入口
│   ├── market-data/   # 数据服务
│   └── ...
├── frontend/          # 前端应用
│   ├── web/           # React Web 应用
│   └── shared/        # 共享组件
├── infrastructure/    # Docker 配置
└── startup scripts    # 启动脚本
    ├── start.sh       # 简单启动
    ├── start-all.sh   # 完全启动
    └── Makefile       # 快速命令
```

---

## 🔗 有用的链接

- 📚 [架构文档](./ARCHITECTURE.md)
- 📋 [API 文档](./API.md)
- 🛠️ [开发规范](./CLAUDE.md)
- 🐳 [Docker 配置](./infrastructure/docker/)

---

**提示：** 如果遇到问题，查看日志文件：
```bash
~/.quant-platform/logs/api-gateway.log
~/.quant-platform/logs/frontend.log
```
