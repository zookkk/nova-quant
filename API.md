# Quant Platform - API Documentation

## Base URL

```
http://localhost:8000
```

## Authentication

Currently, the API does not require authentication. In production, API key authentication should be enabled.

## Endpoints

### Health

#### Health Check
```
GET /api/health
```

Response:
```json
{
  "status": "healthy",
  "service": "quant-platform-api"
}
```

#### Database Health
```
GET /api/health/db
```

Response:
```json
{
  "status": "healthy",
  "database": "connected"
}
```

---

### Market Data

#### List Stocks
```
GET /api/market/stocks?exchange=SH&industry=bank&limit=100
```

Query Parameters:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| exchange | string | No | Exchange: SH or SZ |
| industry | string | No | Industry filter |
| limit | int | No | Max results (default: 100) |

#### Get Stock Info
```
GET /api/market/stocks/000001?exchange=SZ
```

#### Get OHLCV Data
```
GET /api/market/ohlcv?symbol=000001&exchange=SZ&start_date=2024-01-01T00:00:00&end_date=2024-12-31T00:00:00&limit=1000
```

Query Parameters:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| symbol | string | Yes | Stock symbol |
| exchange | string | Yes | SH or SZ |
| start_date | datetime | Yes | Start date (ISO format) |
| end_date | datetime | Yes | End date (ISO format) |
| limit | int | No | Max results |

#### Get Latest OHLCV
```
GET /api/market/ohlcv/latest?symbol=000001&exchange=SZ&limit=10
```

#### Get Trading Calendar
```
GET /api/market/calendar?exchange=SSE&start_date=2024-01-01&end_date=2024-12-31
```

---

### Backtest

#### Run Backtest
```
POST /api/backtest/run
Content-Type: application/json

{
  "strategy_name": "DualMaCrossover",
  "strategy_code": "from strategy_sdk import BaseStrategy...\nclass DualMaCrossover(BaseStrategy):...",
  "symbol": "000001",
  "exchange": "SZ",
  "start_date": "2024-01-01T00:00:00",
  "end_date": "2024-12-31T00:00:00",
  "initial_capital": 100000,
  "params": {"short_period": 5, "long_period": 20}
}
```

Response:
```json
{
  "task_id": "abc-123-def",
  "status": "queued"
}
```

#### Parameter Optimization
```
POST /api/backtest/optimize
Content-Type: application/json

{
  "strategy_name": "DualMaCrossover",
  "symbol": "000001",
  "exchange": "SZ",
  "start_date": "2024-01-01T00:00:00",
  "end_date": "2024-12-31T00:00:00",
  "initial_capital": 100000,
  "param_grid": {
    "short_period": [5, 10, 20],
    "long_period": [20, 30, 60]
  }
}
```

#### Get Backtest Result
```
GET /api/backtest/result/abc-123-def
```

Response:
```json
{
  "task_id": "abc-123-def",
  "status": "completed",
  "result": {
    "initial_capital": 100000,
    "final_equity": 115000,
    "total_return": 0.15,
    "max_drawdown": 0.08,
    "sharpe_ratio": 1.5,
    "total_trades": 42
  }
}
```

---

### Trading

#### Submit Order
```
POST /api/trading/order/submit
Content-Type: application/json

{
  "strategy_id": "strat-123",
  "symbol": "000001",
  "exchange": "SZ",
  "side": "buy",
  "quantity": 1000,
  "price": 10.50,
  "order_type": "limit"
}
```

#### Cancel Order
```
POST /api/trading/order/cancel/order-123
```

#### Query Orders
```
GET /api/trading/orders?strategy_id=strat-123&symbol=000001&status=filled&limit=50
```

#### Get Positions
```
GET /api/trading/positions?strategy_id=strat-123
```

#### Get Account
```
GET /api/trading/account?strategy_id=strat-123
```

---

### Risk Management

#### Create Risk Rule
```
POST /api/risk/rules
Content-Type: application/json

{
  "strategy_id": "strat-123",
  "rule_type": "position_limit",
  "enabled": true,
  "max_position_pct": 0.20,
  "max_total_position_pct": 0.95
}
```

#### List Risk Rules
```
GET /api/risk/rules?strategy_id=strat-123
```

#### Delete Risk Rule
```
DELETE /api/risk/rules/rule-123
```

#### List Risk Events
```
GET /api/risk/events?strategy_id=strat-123&limit=100
```

#### Check Order Against Risk Rules
```
POST /api/risk/check/order?strategy_id=strat-123&symbol=000001&side=buy&quantity=1000&price=10.50
```

---

### WebSocket

#### Real-time Market Data
```
WS /api/ws/market/realtime?symbols=000001.SZ,600000.SH
```

Client Messages:
```json
{"action": "subscribe", "symbol": "000001.SZ"}
{"action": "unsubscribe", "symbol": "000001.SZ"}
```

Server Messages:
```json
{"type": "heartbeat", "time": "2024-01-01T10:00:00"}
{"type": "market_data", "symbol": "000001.SZ", "price": 10.50, "volume": 1000000}
```

---

## Error Responses

All endpoints may return error responses in the following format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

Common HTTP status codes:
- `200` - Success
- `400` - Bad Request (invalid parameters)
- `404` - Not Found
- `500` - Internal Server Error
- `503` - Service Unavailable

## Rate Limiting

Currently, no rate limiting is enforced. In production, rate limiting should be configured per endpoint.
