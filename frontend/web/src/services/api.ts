import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'

const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
})

export const marketApi = {
  // Get stock list
  listStocks: (params?: { exchange?: string; industry?: string; limit?: number }) =>
    api.get('/api/market/stocks', { params }),

  // Get stock info
  getStockInfo: (symbol: string, exchange: string) =>
    api.get(`/api/market/stocks/${symbol}`, { params: { exchange } }),

  // Get OHLCV data
  getOhlcv: (params: {
    symbol: string
    exchange: string
    start_date: string
    end_date: string
    limit?: number
  }) => api.get('/api/market/ohlcv', { params }),

  // Get latest OHLCV
  getLatestOhlcv: (params: { symbol: string; exchange: string; limit?: number }) =>
    api.get('/api/market/ohlcv/latest', { params }),

  // Get trading calendar
  getTradingCalendar: (params: { exchange: string; start_date: string; end_date: string }) =>
    api.get('/api/market/calendar', { params }),

  // Backtest
  runBacktest: (data: object) => api.post('/api/backtest/run', data),
  optimizeParams: (data: object) => api.post('/api/backtest/optimize', data),
  getBacktestResult: (task_id: string) => api.get(`/api/backtest/result/${task_id}`),
}
