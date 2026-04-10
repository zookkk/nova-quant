# Quant Platform - 项目总结

## 项目概述

这是一个面向专业量化研究员的**A股量化交易平台**，实现了从策略研究、历史回测、模拟交易到实盘执行的全流程覆盖。

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | React 18 + TypeScript + Vite + ECharts |
| 后端 | FastAPI + Python 3.10 |
| 数据库 | PostgreSQL + TimescaleDB |
| 缓存/消息 | Redis |
| 任务队列 | Celery |
| 回测引擎 | 自研 StrategyEngine（兼容Vn.py） |
| 数据源 | Tushare Pro + AKShare |
| 部署 | Docker Compose |

## 项目结构

```
quant-platform/
├── services/                   # 🔌 后端微服务
│   ├── api-gateway/            # FastAPI网关
│   ├── market-data/            # 行情数据服务
│   ├── backtest/               # 回测引擎服务
│   ├── order-execution/        # 订单执行服务
│   ├── risk-management/        # 风控服务
│   ├── decision-logger/        # 决策日志服务
│   └── worker/                 # Celery异步任务
├── frontend/                   # 🎨 前端应用
│   ├── web/                    # React Web应用
│   └── shared/                 # 前端共享组件库
├── packages/                   # 📦 共享库
│   ├── shared-types/           # TypeScript类型定义
│   ├── shared-utils/           # 工具函数库
│   └── sdk-python/             # Python SDK
├── infrastructure/
│   └── docker/                 # Docker Compose配置
├── examples/
│   └── dual_ma_crossover.py    # 双均线策略示例
├── .planning/                  # 项目规划文档
├── ARCHITECTURE.md             # 架构设计文档
├── API.md                      # API文档
└── README.md                   # 项目说明
```

## 核心功能

### 1. 行情中心
- 多周期K线展示（1分钟~月线）
- 技术指标叠加（MA、MACD、BOLL、KDJ、RSI）
- 实时行情WebSocket推送
- 自选股管理（分组、持久化）
- 股票搜索（代码/名称）

### 2. 策略研究
- 纯Python策略开发环境
- 动态策略加载
- 策略参数化配置
- 策略版本管理

### 3. 回测系统
- 基于Vn.py架构的回测引擎
- A股规则支持（T+1、涨跌停、手续费、印花税）
- 多只股票组合回测
- 参数优化（网格搜索）
- 完整绩效报告（收益曲线、夏普比率、最大回撤）

### 4. 实盘交易
- 模拟交易模式（Broker Simulation）
- 市价单、限价单
- 实时订单状态跟踪
- 持仓管理（成本价、浮动盈亏）
- 资金曲线展示

### 5. 风控管理
- 仓位限制（单股上限、总仓位上限）
- 止损止盈（固定、移动）
- 每日亏损限制
- 异常波动预警
- 风控事件日志

## 阶段完成情况

| 阶段 | 名称 | 状态 |
|------|------|------|
| 1 | 基础设施搭建 | ✅ 完成 |
| 2 | 行情数据服务 | ✅ 完成 |
| 3 | 回测引擎集成 | ✅ 完成 |
| 4 | 可视化前端（K线图表） | ✅ 完成 |
| 5 | 券商交易接入 | ✅ 完成 |
| 6 | 风控系统 | ✅ 完成 |
| 7 | 可视化前端（交易面板） | ✅ 完成 |
| 8 | 系统集成与优化 | ✅ 完成 |

## API端点

### 健康检查
- `GET /api/health` - 服务健康状态
- `GET /api/health/db` - 数据库连接状态

### 行情数据
- `GET /api/market/stocks` - 股票列表
- `GET /api/market/ohlcv` - K线数据
- `GET /api/market/calendar` - 交易日历

### 回测
- `POST /api/backtest/run` - 执行回测
- `POST /api/backtest/optimize` - 参数优化
- `GET /api/backtest/result/{task_id}` - 回测结果

### 交易
- `POST /api/trading/order/submit` - 提交订单
- `POST /api/trading/order/cancel/{order_id}` - 撤销订单
- `GET /api/trading/positions` - 持仓查询
- `GET /api/trading/account` - 账户查询

### 风控
- `POST /api/risk/rules` - 创建风控规则
- `GET /api/risk/events` - 风控事件

### WebSocket
- `WS /api/ws/market/realtime` - 实时行情推送

## 快速启动

```bash
# 1. 启动基础设施
docker compose -f infrastructure/docker/docker-compose.yml up -d

# 2. 安装依赖
pnpm install

# 3. 启动后端
npm run dev --prefix services/api-gateway

# 4. 启动前端
npm run dev --prefix frontend/web

# 5. 访问
# 前端: http://localhost:3000
# API: http://localhost:8000
# Swagger: http://localhost:8000/docs
```

## 关键决策

1. **回测引擎**：选择Vn.py架构，原生支持A股市场规则
2. **数据库**：PostgreSQL + TimescaleDB，SQL兼容性对金融分析至关重要
3. **前端图表**：ECharts，中文文档完善，高度可定制
4. **数据源**：Tushare Pro为主，AKShare为辅
5. **策略语言**：纯Python，动态加载，最大灵活性
6. **部署**：Docker Compose，小团队最简部署

## 注意事项

1. **券商API**：机构API需要资质，MVP阶段使用模拟器
2. **数据质量**：Tushare Pro付费版本数据更全
3. **实时性**：WebSocket推送已优化，生产环境需进一步调优
4. **数据源稳定性**：AKShare依赖第三方网站，可能有不稳定性

## License

MIT
