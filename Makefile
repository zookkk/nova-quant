.PHONY: help start start-all start-infra start-api start-web stop logs clean install build lint typecheck

# 🚀 Quant Platform Makefile
# 用法：make [target]

help:
	@echo "🚀 Quant Platform - 启动命令"
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo ""
	@echo "启动命令："
	@echo "  make start          🟢 启动前后端（推荐开发用）"
	@echo "  make start-all      🟢 完全启动（后台运行）"
	@echo "  make start-api      🔵 仅启动后端 API 网关"
	@echo "  make start-web      🎨 仅启动前端应用"
	@echo "  make start-infra    🐳 启动 Docker 基础设施"
	@echo ""
	@echo "基础设施管理："
	@echo "  make stop           ⏹️  停止所有 Docker 服务"
	@echo "  make logs           📋 查看 Docker 日志"
	@echo ""
	@echo "开发命令："
	@echo "  make install        📦 安装依赖"
	@echo "  make build          🔨 构建所有模块"
	@echo "  make lint           🔍 代码检查"
	@echo "  make typecheck      ✅ TypeScript 类型检查"
	@echo ""
	@echo "清理命令："
	@echo "  make clean          🧹 删除 build 文件和缓存"
	@echo ""

# ━━━━━━━━━━━━━━━━━━━ 启动命令 ━━━━━━━━━━━━━━━━━━━

start:
	@echo "🚀 启动前后端服务..."
	@pnpm dev

start-all:
	@echo "🚀 完全启动所有服务..."
	@bash start.full.sh

start-api:
	@echo "🔵 启动 API 网关..."
	@npm run dev --prefix services/api-gateway

start-web:
	@echo "🎨 启动前端应用..."
	@npm run dev --prefix frontend/web

start-infra:
	@echo "🐳 启动基础设施 (PostgreSQL, Redis)..."
	@docker-compose -f infrastructure/docker/docker-compose.yml up -d
	@echo "✅ 基础设施已启动"
	@echo "   PostgreSQL: localhost:5432"
	@echo "   Redis: localhost:6379"
	@echo "   PgAdmin: http://localhost:5050"

# ━━━━━━━━━━━━━━━━━━━ 基础设施管理 ━━━━━━━━━━━━━━━━━━━

stop:
	@echo "⏹️ 停止所有服务..."
	@docker-compose -f infrastructure/docker/docker-compose.yml down
	@echo "✅ 所有服务已停止"

logs:
	@echo "📋 显示基础设施日志..."
	@docker-compose -f infrastructure/docker/docker-compose.yml logs -f

# ━━━━━━━━━━━━━━━━━━━ 开发命令 ━━━━━━━━━━━━━━━━━━━

install:
	@echo "📦 安装依赖..."
	@pnpm install
	@echo "✅ 依赖安装完成"

build:
	@echo "🔨 构建所有模块..."
	@pnpm build
	@echo "✅ 构建完成"

lint:
	@echo "🔍 代码检查..."
	@pnpm lint
	@echo "✅ 检查完成"

typecheck:
	@echo "✅ TypeScript 类型检查..."
	@pnpm typecheck
	@echo "✅ 类型检查完成"

# ━━━━━━━━━━━━━━━━━━━ 清理命令 ━━━━━━━━━━━━━━━━━━━

clean:
	@echo "🧹 清理缓存和构建文件..."
	@find . -type d -name "dist" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "build" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".venv" -exec rm -rf {} + 2>/dev/null || true
	@rm -rf .turbo
	@echo "✅ 清理完成"
