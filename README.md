# Quant Platform

A-share quantitative trading platform for professional quantitative researchers.

## Tech Stack

- **Frontend**: React + TypeScript + ECharts
- **Backend**: FastAPI + Python
- **Database**: PostgreSQL + TimescaleDB
- **Cache**: Redis
- **Backtest Engine**: Vn.py
- **Deployment**: Docker Compose

## Project Structure

```
quant-platform/
├── apps/
│   ├── web/           # React frontend
│   ├── api/           # FastAPI backend
│   └── worker/        # Celery workers
├── packages/
│   ├── shared/        # Shared types and utilities
│   └── strategy-sdk/  # Strategy development SDK
├── services/
│   ├── market-data/    # Market data service
│   ├── backtest/       # Backtest engine
│   ├── order-execution/# Order execution
│   └── risk-management/# Risk management
└── infrastructure/
    └── docker/        # Docker Compose configuration
```

## Quick Start

```bash
# Install dependencies
pnpm install

# Start development servers
pnpm run dev

# Run linting
pnpm run lint

# Type check
pnpm run typecheck
```

## Docker

```bash
# Start infrastructure services
docker compose -f infrastructure/docker/docker-compose.yml up -d
```

## License

MIT
