#!/bin/bash
# start.full.sh - 完整堆栈启动脚本（所有微服务 + Docker）
# 用法: ./start.full.sh 或 bash start.full.sh

set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 Quant Platform - 完整堆栈启动"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 检查 Docker
if ! command -v docker &> /dev/null; then
  echo "❌ 错误: Docker 未安装"
  echo "   请安装 Docker Desktop"
  exit 1
fi

if ! command -v docker-compose &> /dev/null; then
  echo "❌ 错误: Docker Compose 未安装"
  exit 1
fi

if ! command -v pnpm &> /dev/null; then
  echo "❌ 错误: pnpm 未安装"
  echo "   请运行: npm install -g pnpm"
  exit 1
fi

echo "✅ 环境检查完成"
echo ""

# 1. 启动所有 Docker 容器
echo "🐳 启动 Docker 容器..."
cd infrastructure/docker/compose
docker-compose up -d

echo "✅ Docker 容器已启动:"
echo "   - PostgreSQL: localhost:5432"
echo "   - Redis: localhost:6379"
echo "   - PgAdmin: http://localhost:5050"
echo ""

cd ../../..

# 2. 构建前端
echo "🏗️  构建前端应用..."
npm run build --prefix frontend/web
echo "✅ 前端构建完成"
echo ""

# 3. 启动 nginx 服务前端（可选）
# echo "🎨 启动前端（Nginx）..."
# docker build -f frontend/web/Dockerfile -t quant-web .
# docker run -d -p 3000:80 --name quant-web quant-web
# echo "✅ 前端已启动: http://localhost:3000"

# 简化版：启动开发服务器
echo "🎨 启动前端开发服务器..."
npm run dev --prefix frontend/web &
WEB_PID=$!
echo "✅ 前端已启动 (PID: $WEB_PID)"
echo ""

# 4. 启动所有后端服务
echo "🔧 启动后端微服务..."
echo ""

# 安装依赖
for service in services/*/; do
  service_name=$(basename "$service")
  if [ -f "$service/requirements.txt" ]; then
    echo "   📦 $service_name - 安装依赖..."
    (cd "$service" && pip install -q -r requirements.txt 2>/dev/null || true)
  fi
done
echo ""

# 启动每个微服务
echo "   🚀 启动服务:"
echo "   - API Gateway"
(cd services/api-gateway && python -m uvicorn src.main:app --host 0.0.0.0 --port 8000) &
API_PID=$!

# 其他服务（如果有的话，根据需要添加）
# echo "   - Market Data Service"
# (cd services/market-data && python -m src.main) &

# echo "   - Worker (Celery)"
# (cd services/worker && celery -A src.celery_app worker --loglevel=info) &

echo "✅ 后端服务已启动"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ 完整堆栈已启动！"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📝 访问链接:"
echo "   前端:      http://localhost:5173"
echo "   API:       http://localhost:8000"
echo "   Docs:      http://localhost:8000/docs"
echo "   PgAdmin:   http://localhost:5050"
echo ""
echo "🛑 停止所有服务:"
echo "   1. Press Ctrl+C 停止前端和 API"
echo "   2. docker-compose down (停止容器)"
echo ""

wait $WEB_PID $API_PID
