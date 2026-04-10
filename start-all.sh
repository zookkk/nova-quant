#!/bin/bash

# 🚀 Quant Platform - 一键启动（完全自动）
# 用途：在多个终端中启动所有服务（后台运行）
# 用法：bash start-all.sh

set -e

PROJECT_ROOT=$(pwd)
INFRA_DIR="$PROJECT_ROOT/infrastructure/docker/compose"

echo "🚀 Quant Platform - 完全启动"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 颜色
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 1️⃣ 启动基础设施
echo -e "${BLUE}[1/3]${NC} 启动 PostgreSQL 和 Redis..."
mkdir -p ~/.quant-platform/logs

if command -v docker >/dev/null 2>&1; then
    cd "$INFRA_DIR"
    docker-compose up -d
    cd "$PROJECT_ROOT"
    echo -e "${GREEN}✅ 数据库已启动${NC}"
    sleep 3
else
    echo -e "${YELLOW}⚠️  Docker 未安装，跳过基础设施${NC}"
fi

# 2️⃣ 启动后端服务（后台）
echo ""
echo -e "${BLUE}[2/3]${NC} 启动后端服务..."
mkdir -p ~/.quant-platform/logs

# 启动 API 网关
nohup npm run dev --prefix services/api-gateway > ~/.quant-platform/logs/api-gateway.log 2>&1 &
API_PID=$!
echo "  📌 API 网关 (PID: $API_PID)"

# 等待 API 网关启动
sleep 3

echo -e "${GREEN}✅ 后端服务已启动${NC}"
echo ""
echo "  日志位置："
echo "    • API Gateway: ~/.quant-platform/logs/api-gateway.log"

# 3️⃣ 启动前端（前台）
echo ""
echo -e "${BLUE}[3/3]${NC} 启动前端应用..."
echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "📱 前端开发服务器启动中..."
echo ""

cd "$PROJECT_ROOT/frontend/web"
npm run dev

# 注意：以下代码在 npm run dev 时不会执行（前台运行）
# 如需后台运行，可注释掉上面的 npm run dev，启用下面的代码：
# nohup npm run dev > ~/.quant-platform/logs/frontend.log 2>&1 &

echo ""
echo -e "${YELLOW}服务已停止${NC}"
