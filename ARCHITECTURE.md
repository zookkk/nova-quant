# ARCHITECTURE.md — 项目目录索引

> 用于 Claude 快速理解 quant-platform 的目录结构和模块职责

---

```
quant-platform/
├── .claude/
│   ├── hooks/
│   │   ├── architecture-inject.sh # architecture-inject.sh — Shell 脚本
│   │   ├── architecture-update.sh # architecture-update.sh — Shell 脚本
│   │   ├── skill-reminder.js # skill-reminder.js
│   │   └── skill-suggest.js # skill-suggest.js
│   ├── scripts/
│   │   └── update-architecture.js # update-architecture.js
│   ├── settings.json # 项目级 hook 和配置
│   └── settings.local.json # Claude Code 权限和技能访问配置
├── .github/
│   └── workflows/
│       └── ci.yml # CI/CD 自动化测试和构建流水线
├── .planning/
│   ├── 09-agent-decision-logging/
│   │   └── PLAN.md # PLAN.md — 文档
│   ├── phases/
│   │   ├── 10-knowledge-graph/
│   │   │   ├── DESIGN.md # DESIGN.md — 文档
│   │   │   ├── PLAN.md # PLAN.md — 文档
│   │   │   ├── REVIEW.md # REVIEW.md — 文档
│   │   │   └── SUMMARY.md # SUMMARY.md — 文档
│   │   ├── mysql-migration/
│   │   │   ├── 01-01-PLAN.md # 01-01-PLAN.md — 文档
│   │   │   ├── 01-02-PLAN.md # 01-02-PLAN.md — 文档
│   │   │   ├── 01-03-PLAN.md # 01-03-PLAN.md — 文档
│   │   │   ├── 01-04-PLAN.md # 01-04-PLAN.md — 文档
│   │   │   └── 01-05-PLAN.md # 01-05-PLAN.md — 文档
│   │   ├── 1.plan.md # 1.plan.md — 文档
│   │   └── 2.plan.md # 2.plan.md — 文档
│   ├── research/
│   │   └── tech-stack-research.md # tech-stack-research.md — 文档
│   ├── 01-infrastructure-setup-PLAN.md # 01-infrastructure-setup-PLAN.md — 文档
│   ├── 02-market-data-service-PLAN.md # 02-market-data-service-PLAN.md — 文档
│   ├── 03-backtest-engine-PLAN.md # 03-backtest-engine-PLAN.md — 文档
│   ├── 04-frontend-visualization-PLAN.md # 04-frontend-visualization-PLAN.md — 文档
│   ├── config.json # GSD 框架配置
│   ├── PROJECT.md # 项目章程和高层概述
│   ├── REQUIREMENTS.md # 详细需求规格
│   ├── ROADMAP.md # 项目路线图和里程碑
│   └── STATE.md # 当前项目状态和进度追踪
├── .vscode/
│   ├── keybindings.json # keybindings.json — 配置文件
│   └── settings.json # 项目级 hook 和配置
├── docs/
├── examples/
│   └── dual_ma_crossover.py # dual_ma_crossover.py — Python 模块
├── frontend/
│   ├── shared/
│   │   └── package.json # 根 monorepo 配置，workspace 脚本和共享依赖
│   ├── web/
│   │   ├── public/
│   │   │   ├── favicon.svg # favicon.svg
│   │   │   └── icons.svg # icons.svg
│   │   ├── src/
│   │   │   ├── assets/
│   │   │   ├── components/
│   │   │   ├── hooks/
│   │   │   ├── services/
│   │   │   ├── utils/
│   │   │   ├── App.css # App.css — 样式文件
│   │   │   ├── App.tsx # App.tsx — React 组件
│   │   │   ├── index.css # index.css — 样式文件
│   │   │   ├── main.tsx # main.tsx — React 组件
│   │   │   └── theme.ts # theme.ts — TypeScript 模块
│   │   ├── .gitignore # Git 忽略规则
│   │   ├── eslint.config.js # eslint.config.js
│   │   ├── index.html # index.html — HTML 模板
│   │   ├── package-lock.json # package-lock.json — 配置文件
│   │   ├── package.json # 根 monorepo 配置，workspace 脚本和共享依赖
│   │   ├── README.md # 项目概述和快速启动指南
│   │   ├── tsconfig.app.json # tsconfig.app.json — 配置文件
│   │   ├── tsconfig.json # tsconfig.json — 配置文件
│   │   ├── tsconfig.node.json # tsconfig.node.json — 配置文件
│   │   └── vite.config.ts # vite.config.ts — TypeScript 模块
│   ├── package-lock.json # package-lock.json — 配置文件
│   └── package.json # 根 monorepo 配置，workspace 脚本和共享依赖
├── infrastructure/
│   └── docker/
│       ├── init-db/
│       │   ├── 00-mysql-init.sql # 00-mysql-init.sql — SQL 脚本
│       │   ├── 01-market-data-mysql.sql # 01-market-data-mysql.sql — SQL 脚本
│       │   ├── 02-agent-decisions-mysql.sql # 02-agent-decisions-mysql.sql — SQL 脚本
│       │   ├── 02-market-data-extensions.sql # 02-market-data-extensions.sql — SQL 脚本
│       │   ├── 09-agent-decision-logging.sql # 09-agent-decision-logging.sql — SQL 脚本
│       │   └── init.sql # init.sql — SQL 脚本
│       ├── docker-compose.full.yml # docker-compose.full.yml — YAML 配置
│       └── docker-compose.yml # docker-compose.yml — YAML 配置
├── packages/
│   ├── sdk-python/
│   │   ├── quant/
│   │   │   └── __init__.py # 包初始化
│   │   └── setup.py # setup.py — Python 模块
│   ├── shared-types/
│   │   ├── src/
│   │   │   ├── types/
│   │   │   ├── utils/
│   │   │   └── index.ts # index.ts — TypeScript 类型定义
│   │   ├── package-lock.json # package-lock.json — 配置文件
│   │   ├── package.json # 根 monorepo 配置，workspace 脚本和共享依赖
│   │   └── tsconfig.json # tsconfig.json — 配置文件
│   ├── shared-utils/
│   │   ├── src/
│   │   │   ├── date/
│   │   │   └── index.ts # index.ts — 工具函数
│   │   └── package.json # 根 monorepo 配置，workspace 脚本和共享依赖
│   └── strategy-sdk/
│       ├── src/
│       │   └── strategy_sdk/
│       ├── tests/
│       └── setup.py # setup.py — Python 模块
├── services/
│   ├── api-gateway/
│   │   ├── apps/
│   │   │   └── web/
│   │   ├── src/
│   │   │   ├── models/
│   │   │   ├── routes/
│   │   │   ├── __init__.py # 包初始化
│   │   │   ├── config.py # 配置管理
│   │   │   ├── database.py # database.py — Python 模块
│   │   │   └── main.py # 应用入口
│   │   ├── .env # .env
│   │   ├── .env.example # .env.example
│   │   ├── Dockerfile # Dockerfile
│   │   └── requirements.txt # requirements.txt — 文本文件
│   ├── backtest/
│   │   ├── src/
│   │   │   ├── __init__.py # 包初始化
│   │   │   ├── celery_app.py # celery_app.py — Python 模块
│   │   │   ├── config.py # 配置管理
│   │   │   ├── engine.py # 核心引擎
│   │   │   ├── models.py # 数据模型
│   │   │   └── tasks.py # Celery 任务定义
│   │   ├── tests/
│   │   │   └── __init__.py # 包初始化
│   │   ├── Dockerfile # Dockerfile
│   │   └── requirements.txt # requirements.txt — 文本文件
│   ├── decision-logger/
│   │   ├── src/
│   │   │   ├── models/
│   │   │   ├── __init__.py # 包初始化
│   │   │   ├── compression.py # compression.py — Python 模块
│   │   │   ├── config.py # 配置管理
│   │   │   ├── context_collector.py # context_collector.py — Python 模块
│   │   │   ├── database.py # database.py — Python 模块
│   │   │   ├── decision_logger.py # decision_logger.py — Python 模块
│   │   │   ├── decision_validator.py # decision_validator.py — Python 模块
│   │   │   ├── llm_engine.py # llm_engine.py — Python 模块
│   │   │   ├── main.py # 应用入口
│   │   │   ├── migrate.py # migrate.py — Python 模块
│   │   │   └── reproducer.py # reproducer.py — Python 模块
│   │   ├── tests/
│   │   ├── .env.example # .env.example
│   │   ├── DEPLOYMENT.md # 部署说明
│   │   ├── Dockerfile # Dockerfile
│   │   └── requirements.txt # requirements.txt — 文本文件
│   ├── kg-bridge/
│   │   ├── src/
│   │   │   ├── repositories/
│   │   │   ├── routes/
│   │   │   ├── __init__.py # 包初始化
│   │   │   ├── causal_verifier.py # causal_verifier.py — Python 模块
│   │   │   ├── config.py # 配置管理
│   │   │   ├── confounding_control.py # confounding_control.py — Python 模块
│   │   │   ├── context_service.py # context_service.py — Python 模块
│   │   │   ├── gnn_model.py # gnn_model.py — Python 模块
│   │   │   ├── gnn_signal_generator.py # gnn_signal_generator.py — Python 模块
│   │   │   ├── gnn_trainer.py # gnn_trainer.py — Python 模块
│   │   │   ├── graph_analytics.py # graph_analytics.py — Python 模块
│   │   │   ├── graph_dataset.py # graph_dataset.py — Python 模块
│   │   │   ├── incremental_updater.py # incremental_updater.py — Python 模块
│   │   │   ├── llama_index_config.py # llama_index_config.py — Python 模块
│   │   │   ├── main.py # 应用入口
│   │   │   ├── rag_search.py # rag_search.py — Python 模块
│   │   │   ├── signal_generator.py # signal_generator.py — Python 模块
│   │   │   ├── streaming_service.py # streaming_service.py — Python 模块
│   │   │   └── websocket_broadcaster.py # websocket_broadcaster.py — Python 模块
│   │   ├── tests/
│   │   │   ├── __init__.py # 包初始化
│   │   │   ├── test_causal.py # test_causal.py — Python 模块
│   │   │   ├── test_gnn.py # test_gnn.py — Python 模块
│   │   │   └── test_health.py # test_health.py — Python 模块
│   │   ├── Dockerfile # Dockerfile
│   │   └── requirements.txt # requirements.txt — 文本文件
│   ├── knowledge-graph/
│   │   ├── src/
│   │   │   ├── models/
│   │   │   ├── repositories/
│   │   │   ├── routes/
│   │   │   ├── services/
│   │   │   ├── tasks/
│   │   │   ├── __init__.py # 包初始化
│   │   │   ├── config.py # 配置管理
│   │   │   └── main.py # 应用入口
│   │   ├── tests/
│   │   ├── Dockerfile # Dockerfile
│   │   └── requirements.txt # requirements.txt — 文本文件
│   ├── market-data/
│   │   ├── src/
│   │   │   ├── data_sources/
│   │   │   ├── repositories/
│   │   │   ├── services/
│   │   │   ├── utils/
│   │   │   ├── __init__.py # 包初始化
│   │   │   └── config.py # 配置管理
│   │   ├── tests/
│   │   │   ├── __init__.py # 包初始化
│   │   │   └── test_integration.py # test_integration.py — Python 模块
│   │   ├── .env.example # .env.example
│   │   ├── Dockerfile # Dockerfile
│   │   └── requirements.txt # requirements.txt — 文本文件
│   ├── order-execution/
│   │   ├── src/
│   │   │   ├── __init__.py # 包初始化
│   │   │   ├── config.py # 配置管理
│   │   │   ├── models.py # 数据模型
│   │   │   └── service.py # 业务逻辑服务
│   │   ├── Dockerfile # Dockerfile
│   │   └── requirements.txt # requirements.txt — 文本文件
│   ├── risk-management/
│   │   ├── src/
│   │   │   ├── __init__.py # 包初始化
│   │   │   ├── config.py # 配置管理
│   │   │   └── risk_engine.py # risk_engine.py — Python 模块
│   │   ├── Dockerfile # Dockerfile
│   │   └── requirements.txt # requirements.txt — 文本文件
│   └── worker/
│       ├── src/
│       │   ├── __init__.py # 包初始化
│       │   ├── celery_app.py # celery_app.py — Python 模块
│       │   ├── config.py # 配置管理
│       │   └── tasks.py # Celery 任务定义
│       ├── .env.example # .env.example
│       ├── Dockerfile # Dockerfile
│       └── requirements.txt # requirements.txt — 文本文件
├── tests/
│   ├── e2e/
│   └── integration/
│       ├── __init__.py # 包初始化
│       ├── conftest.py # conftest.py — Python 模块
│       ├── test_decision_engine_integration.py # test_decision_engine_integration.py — Python 模块
│       ├── test_end_to_end_pipeline.py # test_end_to_end_pipeline.py — Python 模块
│       └── test_kg_bridge_integration.py # test_kg_bridge_integration.py — Python 模块
├── tools/
│   ├── cli/
│   └── scripts/
├── .editorconfig # 编辑器统一配置
├── .env.example # .env.example
├── .eslintrc.json # 共享 ESLint 配置（TypeScript/React）
├── .gitignore # Git 忽略规则
├── .prettierrc # 代码格式化规则
├── API.md # API 端点文档
├── ARCHITECTURE.md # 本文件 — 项目目录索引
├── CLAUDE.md # CLAUDE.md — 文档
├── CODING-SPEC.md # CODING-SPEC.md — 文档
├── complete-start.sh # complete-start.sh — Shell 脚本
├── DEPLOYMENT.md # 部署说明
├── DOMAIN.md # DOMAIN.md — 文档
├── Makefile # Makefile
├── MYSQL_MIGRATION_SUMMARY.md # MYSQL_MIGRATION_SUMMARY.md — 文档
├── package-lock.json # package-lock.json — 配置文件
├── package.json # 根 monorepo 配置，workspace 脚本和共享依赖
├── pnpm-workspace.yaml # PNPM workspace 定义（apps/、packages/、services/）
├── PROJECT_SUMMARY.md # 完整项目总结（技术栈、API 文档）
├── QUICK_START.md # QUICK_START.md — 文档
├── README.md # 项目概述和快速启动指南
├── start-all.sh # start-all.sh — Shell 脚本
├── start.dev.sh # start.dev.sh — Shell 脚本
├── start.full.sh # start.full.sh — Shell 脚本
├── START.md # START.md — 文档
├── start.sh # start.sh — Shell 脚本
├── STARTUP.txt # STARTUP.txt — 文本文件
├── test.txt # test.txt — 文本文件
└── tsconfig.base.json # tsconfig.base.json — 配置文件
```


---

## 技术栈

| 层级 | 技术 |
|------|------|
| **前端** | React 19 + TypeScript + Vite + ECharts 6.0 |
| **后端** | FastAPI + Python 3.10 |
| **数据库** | PostgreSQL 15 + TimescaleDB |
| **缓存/队列** | Redis + Celery |
| **回测引擎** | Vn.py |
| **数据源** | Tushare Pro（主） + AKShare（辅） |
| **部署** | Docker Compose |
| **包管理** | pnpm（Node） + pip（Python） |

## 项目状态

- **Milestone**: v1（全部 8 阶段已完成）
- **架构模式**: 微服务 + monorepo
- **代码语言**: TypeScript + Python
