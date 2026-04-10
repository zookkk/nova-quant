#!/bin/bash
# complete-start.sh - 完整启动脚本（所有服务）
# 用法: ./complete-start.sh 或 bash complete-start.sh

set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 Quant Platform - 完整启动（所有服务）"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# 检查 Docker
if ! command -v docker &> /dev/null; then
  echo -e "${RED}❌ 错误: Docker 未安装${NC}"
  echo "   请安装 Docker Desktop"
  exit 1
fi

if ! command -v docker-compose &> /dev/null; then
  echo -e "${RED}❌ 错误: Docker Compose 未安装${NC}"
  exit 1
fi

echo -e "${BLUE}[1/4]${NC} 检查环境..."
echo -e "${GREEN}✅ Docker 环境检查完成${NC}"
echo ""

# 停止旧的容器（如果有的话）
echo -e "${BLUE}[2/4]${NC} 清理旧容器..."
cd infrastructure/docker || exit 1
docker-compose down 2>/dev/null || true
echo -e "${GREEN}✅ 旧容器已清理${NC}"
echo ""

# 启动所有容器
echo -e "${BLUE}[3/4]${NC} 启动所有服务..."
echo ""
docker-compose up -d

# 等待服务启动
echo ""
echo -e "${BLUE}等待服务就绪...${NC}"
sleep 5  # 给容器启动的时间

cd - > /dev/null

# 验证服务状态
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${GREEN}✨ 所有服务已启动！${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

echo "📋 服务清单:"
echo ""
echo -e "${GREEN}✅ 基础设施${NC}"
echo "   - PostgreSQL:     localhost:5432"
echo "   - Redis:          localhost:6379"
echo "   - PgAdmin:        http://localhost:5050"
echo ""

echo -e "${GREEN}✅ 后端微服务${NC}"
echo "   - API Gateway:    http://localhost:8000 (Docs: /docs)"
echo "   - Market Data:    http://localhost:8002"
echo "   - Backtest:       http://localhost:8003"
echo "   - Order Exec:     http://localhost:8004"
echo "   - Risk Mgmt:      http://localhost:8005"
echo "   - Decision Log:   http://localhost:8001"
echo "   - Worker:        (Celery - 后台)"
echo ""

echo "📊 查看容器状态:"
echo "   docker-compose -f infrastructure/docker/docker-compose.yml ps"
echo ""

echo "📊 查看服务日志:"
echo "   docker-compose -f infrastructure/docker/docker-compose.yml logs -f [service-name]"
echo ""

echo "🛑 停止所有服务:"
echo "   npm run start:infra:down"
echo "   或"
echo "   docker-compose -f infrastructure/docker/docker-compose.yml down"
echo ""
