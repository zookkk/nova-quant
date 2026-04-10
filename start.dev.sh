#!/bin/bash
# start.dev.sh - 改进版：正确启动 Python 后端和 Node.js 前端

set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 Quant Platform - 开发环境启动"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 清理函数（Ctrl+C 时运行）
cleanup() {
    echo ""
    echo "🛑 停止所有进程..."
    kill $POSTGRES_PID $REDIS_PID $API_PID $WEB_PID 2>/dev/null || true
    wait $POSTGRES_PID $REDIS_PID $API_PID $WEB_PID 2>/dev/null || true
    echo "✅ 已停止"
    exit 0
}
trap cleanup SIGINT SIGTERM

# 1️⃣ 检查环境
echo "📋 检查环境..."
command -v docker &>/dev/null || { echo "❌ Docker 未安装"; exit 1; }
command -v python3 &>/dev/null || { echo "❌ Python 未安装"; exit 1; }
command -v pnpm &>/dev/null || { echo "❌ pnpm 未安装"; exit 1; }
echo "✅ 环境检查完成"
echo ""

# 2️⃣ 启动基础设施
echo "🐘 启动 PostgreSQL 和 Redis..."
docker-compose -f infrastructure/docker/docker-compose.yml up -d postgres redis 2>&1 | grep -v "already in use" || true
echo "✅ 基础设施已启动"
echo "   - PostgreSQL: localhost:5432"
echo "   - Redis: localhost:6379"
sleep 2
echo ""

# 3️⃣ 安装后端依赖
echo "📦 安装后端依赖..."
cd services/api-gateway
if [ ! -d "venv" ]; then
    python3 -m venv venv
    source venv/bin/activate
    pip install -q -r requirements.txt
else
    source venv/bin/activate
fi
cd - > /dev/null
echo "✅ 后端依赖已安装"
echo ""

# 4️⃣ 启动后端 API（Python）
echo "🔧 启动 API 网关..."
(
    source services/api-gateway/venv/bin/activate 2>/dev/null || true
    cd services/api-gateway
    python -m uvicorn src.main:app --reload --port 8000 --host 0.0.0.0
) &
API_PID=$!
echo "✅ API 网关启动 (PID: $API_PID)"
echo "   - API: http://localhost:8000"
echo "   - Docs: http://localhost:8000/docs"
sleep 2
echo ""

# 5️⃣ 启动前端（Node.js/React）
echo "🎨 启动 Web 应用..."
(
    cd frontend/web
    npm run dev
) &
WEB_PID=$!
echo "✅ Web 应用启动 (PID: $WEB_PID)"
echo "   - 前端: http://localhost:5173"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ 所有服务已启动！"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📝 快速链接:"
echo "   前端:  http://localhost:5173"
echo "   API:   http://localhost:8000"
echo "   Docs:  http://localhost:8000/docs"
echo ""
echo "🛑 停止所有服务: Ctrl+C"
echo ""

# 等待进程
wait
