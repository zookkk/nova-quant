# Quant Platform - Deployment Guide

## Prerequisites

- Docker and Docker Compose
- Node.js 18+ and npm/pnpm
- Python 3.10+
- Tushare Pro token (optional, for real data)

## Quick Start

### 1. Start Infrastructure Services

```bash
# Start PostgreSQL, Redis, and pgAdmin
docker compose -f infrastructure/docker/docker-compose.yml up -d

# Verify services
docker ps
```

### 2. Install Dependencies

```bash
# Backend (Python)
cd apps/api && pip install -r requirements.txt
cd ../worker && pip install -r requirements.txt

# Frontend (Node.js)
cd apps/web && npm install

# Services
cd services/market-data && pip install -r requirements.txt
cd services/backtest && pip install -r requirements.txt
cd services/order-execution && pip install -r requirements.txt
cd services/risk-management && pip install -r requirements.txt
```

### 3. Configure Environment

```bash
# Copy environment files
cp apps/api/.env.example apps/api/.env
cp apps/worker/.env.example apps/worker/.env
cp services/market-data/.env.example services/market-data/.env

# Edit with your settings
# - Set TUSHARE_TOKEN for real data
# - Adjust database connection if needed
```

### 4. Start Development Servers

```bash
# Terminal 1: Backend API
cd apps/api
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2: Frontend
cd apps/web
npm run dev

# Terminal 3: Celery Worker
cd apps/worker
celery -A src worker --loglevel=info

# Terminal 4: Celery Beat (scheduled tasks)
cd apps/worker
celery -A src beat --loglevel=info
```

### 5. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Swagger Docs**: http://localhost:8000/docs
- **pgAdmin**: http://localhost:5050 (admin/admin)

## Production Deployment

### Full Stack with Docker

```bash
# Build and start all services
docker compose -f infrastructure/docker/docker-compose.full.yml up -d
```

### Database Migration

```bash
# Run database initialization
docker exec quant-postgres psql -U quant -d quant_platform -f /docker-entrypoint-initdb.d/init.sql
docker exec quant-postgres psql -U quant -d quant_platform -f /docker-entrypoint-initdb.d/02-market-data-extensions.sql
```

## API Endpoints

### Market Data
- `GET /api/market/stocks` - List stocks
- `GET /api/market/ohlcv` - Get K-line data
- `GET /api/market/calendar` - Trading calendar

### Backtest
- `POST /api/backtest/run` - Run backtest
- `POST /api/backtest/optimize` - Parameter optimization
- `GET /api/backtest/result/{task_id}` - Get result

### Trading
- `POST /api/trading/order/submit` - Submit order
- `POST /api/trading/order/cancel/{order_id}` - Cancel order
- `GET /api/trading/orders` - Query orders
- `GET /api/trading/positions` - Get positions
- `GET /api/trading/account` - Get account info

### Risk Management
- `POST /api/risk/rules` - Create risk rule
- `GET /api/risk/rules` - List risk rules
- `GET /api/risk/events` - Risk events
- `POST /api/risk/check/order` - Check order against risk rules

### WebSocket
- `WS /api/ws/market/realtime?symbols=000001.SZ,600000.SH` - Real-time market data

## Configuration

### Key Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `POSTGRES_HOST` | Database host | localhost |
| `POSTGRES_PORT` | Database port | 5432 |
| `REDIS_HOST` | Redis host | localhost |
| `TUSHARE_TOKEN` | Tushare API token | (empty) |
| `BROKER_SIMULATE` | Paper trading mode | true |
| `COMMISSION_RATE` | Commission rate | 0.0003 |
| `STAMP_DUTY_RATE` | Stamp duty rate | 0.001 |

## Troubleshooting

### Database Connection Issues
```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# View logs
docker logs quant-postgres
```

### Frontend Build Issues
```bash
# Clear cache and rebuild
cd apps/web
rm -rf node_modules package-lock.json
npm install
npm run build
```

### Celery Worker Issues
```bash
# Check worker status
celery -A src inspect ping

# View worker logs
celery -A src worker --loglevel=debug
```

## Data Sources

### Tushare Pro (Recommended)
1. Register at https://tushare.pro/
2. Get your API token
3. Set `TUSHARE_TOKEN` in environment

### AKShare (Free)
No configuration needed. Data is fetched from public sources.

## Monitoring

### Health Checks
- API: `GET /api/health`
- Database: `GET /api/health/db`

### Logs
```bash
# All container logs
docker compose logs -f

# Specific service
docker logs -f quant-postgres
```

## License

MIT
