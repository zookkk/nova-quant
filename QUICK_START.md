# 🚀 快速启动指南

> 最简单的方式启动整个项目

---

## 📌 一句话快速启动

### 方案 1：仅启动前端 + 数据库（快速开发）

```bash
# 系统 1：启动数据库和缓存
docker-compose -f infrastructure/docker/docker-compose.yml up postgres redis

# 系统 2：启动后端 API（需要 Python）
cd services/api-gateway
python -m venv venv
source venv/bin/activate  # 或 venv\Scripts\activate (Windows)
pip install -r requirements.txt
python -m uvicorn src.main:app --reload --port 8000

# 系统 3：启动前端（需要 Node.js）
npm install --prefix frontend/web
npm run dev --prefix frontend/web
```

访问：
- 🎨 前端: http://localhost:5173
- 🔌 API: http://localhost:8000
- 📚 文档: http://localhost:8000/docs

---

### 方案 2：使用 Docker 一键启动（所有服务）

```bash
# 启动所有 Docker 服务
docker-compose -f infrastructure/docker/docker-compose.yml up

# 在新终端启动前端
npm run dev --prefix frontend/web
```

---

### 方案 3：传统方式（分三个终端）

**终端 1 - 数据库**
```bash
docker-compose -f infrastructure/docker/docker-compose.yml up postgres redis
```

**终端 2 - 后端 API（Python）**
```bash
cd services/api-gateway
python -m uvicorn src.main:app --reload --port 8000
```

**终端 3 - 前端（Node.js）**
```bash
npm run dev --prefix frontend/web
```

---

## 🔧 环境要求

- ✅ **Node.js** >= 18 (用于前端)
- ✅ **Python** >= 3.10 (用于后端)
- ✅ **Docker** (用于数据库和缓存)
- ✅ **pnpm** 或 npm (包管理)

---

## 📚 可用的 npm 命令

```bash
# 启动特定部分
npm run dev:api           # 仅启动 API
npm run dev:web           # 仅启动前端
npm run dev:infra         # 仅启动数据库

# 基础设施管理
npm run start:infra       # 启动 Docker (后台)
npm run start:infra:down  # 停止 Docker
npm run start:infra:logs  # 查看 Docker 日志

# 构建和检查
npm run build             # 构建所有项目
npm run lint              # 代码检查
npm run typecheck         # TypeScript 检查
```

---

## 💡 最常用场景

### 我想快速开发前端

```bash
# 终端 1
docker-compose -f infrastructure/docker/docker-compose.yml up postgres redis

# 终端 2
npm run dev --prefix frontend/web
```

访问 http://localhost:5173

---

### 我想调试后端 API

```bash
# 终端 1
docker-compose -f infrastructure/docker/docker-compose.yml up postgres redis

# 终端 2
cd services/api-gateway
python -m uvicorn src.main:app --reload --port 8000
```

访问 http://localhost:8000/docs (Swagger UI)

---

### 我想启动完整系统

```bash
docker-compose -f infrastructure/docker/docker-compose.yml up
npm run dev --prefix frontend/web
```

---

## ❌ 常见问题

### 错误：`port already in use`

```bash
# 查找占用端口的进程
lsof -i :8000
lsof -i :5173

# 杀死进程
kill -9 <PID>
```

### 错误：`Python not found`

```bash
# 安装 Python 3.10+
python3 --version

# 或使用 pyenv/conda
pyenv install 3.10.0
```

### 错误：`Docker daemon not running`

```bash
# 启动 Docker Desktop (Mac/Windows)
# 或在 Linux 上
sudo systemctl start docker
```

### 前端无法连接 API

```bash
# 确保 API 在运行
curl http://localhost:8000/health

# 检查前端的 .env 配置
cat frontend/web/.env
```

---

## 📖 更多文档

- [START.md](./START.md) - 详细启动指南
- [ARCHITECTURE.md](./ARCHITECTURE.md) - 项目架构
- [API.md](./API.md) - API 文档

---

**提示**：加个书签方便下次查看！😊
