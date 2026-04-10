import { useState, useEffect, useCallback } from 'react'
import { marketApi } from '../services/api'

interface OHLCV {
  time: string
  symbol: string
  exchange: string
  open: number
  high: number
  low: number
  close: number
  volume: number
  amount?: number
  name?: string
}

export interface StockInfo {
  symbol: string
  exchange: string
  name: string
}

interface UseMarketDataResult {
  data: OHLCV[]
  loading: boolean
  error: string | null
  refresh: () => void
}

export function useMarketData(
  symbol: string,
  exchange: string,
  startDate: string,
  endDate: string
): UseMarketDataResult {
  const [data, setData] = useState<OHLCV[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await marketApi.getOhlcv({
        symbol,
        exchange,
        start_date: startDate,
        end_date: endDate,
        limit: 10000,
      })
      setData(response.data || [])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch data')
    } finally {
      setLoading(false)
    }
  }, [symbol, exchange, startDate, endDate])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  return { data, loading, error, refresh: fetchData }
}

export function useStockList(exchange?: string, limit: number = 1000) {
  const [stocks, setStocks] = useState<StockInfo[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchStocks = async () => {
      setLoading(true)
      try {
        const response = await marketApi.listStocks({ exchange, limit })
        setStocks(response.data || [])
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch stocks')
      } finally {
        setLoading(false)
      }
    }
    fetchStocks()
  }, [exchange, limit])

  return { stocks, loading, error }
}
