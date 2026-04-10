export interface OHLCV {
  timestamp: number
  open: number
  high: number
  low: number
  close: number
  volume: number
  amount?: number
}

export interface Stock {
  symbol: string
  name: string
  exchange: 'SH' | 'SZ'
  listDate?: string
  industry?: string
}

export interface MarketDataQuery {
  symbol: string
  exchange: 'SH' | 'SZ'
  startDate: string
  endDate: string
  frequency: '1m' | '5m' | '15m' | '30m' | '60m' | '1d' | '1w' | '1M'
  adjustType?: 'qfq' | 'hfq' | 'none'
}

export type Frequency = '1m' | '5m' | '15m' | '30m' | '60m' | '1d' | '1w' | '1M'
