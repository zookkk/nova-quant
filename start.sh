#!/bin/bash

# 🚀 Quant Platform - 完整启动脚本
# 用途：一条命令启动整个项目（开发环境）
# 用法：./start.sh 或 bash start.sh

set -e

echo "🚀 Quant Platform 启动中..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 1️⃣ 检查依赖
echo -e "${BLUE}[1/5]${NC} 检查环境依赖..."
command -v node >/dev/null 2>&1 || { echo "❌ Node.js not installed"; exit 1; }
command -v pnpm >/dev/null 2>&1 || { echo "❌ pnpm not installed"; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "⚠️  Docker not installed (需要 Docker 启动数据库)"; }
echo -e "${GREEN}✅ 依赖检查完成${NC}"

# 2️⃣ 安装 Node 依赖
echo ""
echo -e "${BLUE}[2/5]${NC} 安装 Node 依赖..."
if [ ! -d "node_modules" ]; then
    pnpm install
    echo -e "${GREEN}✅ 依赖安装完成${NC}"
else
    echo -e "${GREEN}✅ 依赖已安装${NC}"
fi

# 3️⃣ 启动基础设施（Docker）
echo ""
echo -e "${BLUE}[3/5]${NC} 启动基础设施 (PostgreSQL, Redis)..."
if command -v docker >/dev/null 2>&1; then
    cd infrastructure/docker/compose || exit 1
    docker-compose up -d
    echo -e "${GREEN}✅ 基础设施已启动${NC}"
    cd - > /dev/null
    sleep 3  # 等待数据库启动
else
    echo -e "${YELLOW}⚠️  跳过 Docker（需要手动启动 PostgreSQL:5432 和 Redis:6379）${NC}"
fi

# 4️⃣ 启动后端服务
echo ""
echo -e "${BLUE}[4/5]${NC} 启动后端服务..."
echo -e "${YELLOW}提示：在新终端窗口中运行以下命令：${NC}"
echo ""
echo "  📌 API 网关:"
echo "     npm run dev --prefix services/api-gateway"
echo ""
echo "  📌 所有后端服务（在一个新终端）:"
echo "     pnpm dev"
echo ""

# 5️⃣ 启动前端
echo ""
echo -e "${BLUE}[5/5]${NC} 启动前端应用..."
echo -e "${GREEN}✅ 启动前端（React Web 应用）...${NC}"
echo ""
npm run dev --prefix frontend/web

echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}🎉 项目已启动！${NC}"
echo ""
echo "📱 前端：http://localhost:5173"
echo "🔌 API：http://localhost:8000"
echo "📊 Swagger：http://localhost:8000/docs"
echo ""
