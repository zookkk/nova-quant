import { useState } from 'react'
import './MarketBoard.css'

export interface StockQuote {
  symbol: string
  exchange: string
  name: string
  price: number
  change: number
  changePercent: number
  volume: number
  amount: number
  high: number
  low: number
  open: number
  prevClose: number
}

interface MarketBoardProps {
  quotes?: StockQuote[]
  onSymbolSelect?: (symbol: string, exchange: string) => void
}

// Mock data for demonstration
const MOCK_QUOTES: StockQuote[] = [
  { symbol: '000001', exchange: 'SZ', name: '平安银行', price: 11.20, change: 0.35, changePercent: 3.23, volume: 1250000, amount: 13860000, high: 11.35, low: 10.95, open: 11.00, prevClose: 10.85 },
  { symbol: '600036', exchange: 'SH', name: '招商银行', price: 34.50, change: 1.20, changePercent: 3.60, volume: 890000, amount: 30555000, high: 34.80, low: 33.80, open: 34.00, prevClose: 33.30 },
  { symbol: '000002', exchange: 'SZ', name: '万科A', price: 8.45, change: -0.15, changePercent: -1.74, volume: 2100000, amount: 17745000, high: 8.65, low: 8.40, open: 8.60, prevClose: 8.60 },
  { symbol: '600519', exchange: 'SH', name: '贵州茅台', price: 1680.00, change: 25.00, changePercent: 1.51, volume: 45000, amount: 75600000, high: 1695.00, low: 1660.00, open: 1665.00, prevClose: 1655.00 },
  { symbol: '000858', exchange: 'SZ', name: '五粮液', price: 142.50, change: -2.30, changePercent: -1.59, volume: 320000, amount: 45680000, high: 145.00, low: 141.80, open: 144.50, prevClose: 144.80 },
  { symbol: '601318', exchange: 'SH', name: '中国平安', price: 45.80, change: 1.10, changePercent: 2.46, volume: 780000, amount: 35424000, high: 46.20, low: 44.90, open: 45.00, prevClose: 44.70 },
]

function formatVolume(value: number): string {
  if (value >= 1e8) return `${(value / 1e8).toFixed(2)}亿`
  if (value >= 1e4) return `${(value / 1e4).toFixed(2)}万`
  return value.toString()
}

export function MarketBoard({ quotes = MOCK_QUOTES, onSymbolSelect }: MarketBoardProps) {
  const [activeView, setActiveView] = useState<'watchlist' | 'gainers' | 'losers' | 'active'>('watchlist')

  const sortedQuotes = [...quotes].sort((a, b) => {
    if (activeView === 'gainers') return b.changePercent - a.changePercent
    if (activeView === 'losers') return a.changePercent - b.changePercent
    if (activeView === 'active') return b.volume - a.volume
    return b.changePercent - a.changePercent
  })

  const gainers = [...quotes].filter(q => q.changePercent > 0).sort((a, b) => b.changePercent - a.changePercent)
  const losers = [...quotes].filter(q => q.changePercent < 0).sort((a, b) => a.changePercent - b.changePercent)

  const views = [
    { key: 'watchlist', label: '自选' },
    { key: 'gainers', label: '涨榜' },
    { key: 'losers', label: '跌榜' },
    { key: 'active', label: '活跃' },
  ]

  return (
    <div className="market-board">
      <div className="market-board-header">
        <h3>行情看板</h3>
      </div>

      <div className="view-tabs">
        {views.map(view => (
          <button
            key={view.key}
            className={`view-tab ${activeView === view.key ? 'active' : ''}`}
            onClick={() => setActiveView(view.key as typeof activeView)}
          >
            {view.label}
          </button>
        ))}
      </div>

      <div className="market-board-content">
        {activeView === 'watchlist' ? (
          <div className="quote-list">
            <div className="quote-header">
              <span className="col-symbol">代码</span>
              <span className="col-name">名称</span>
              <span className="col-price">最新价</span>
              <span className="col-change">涨跌幅</span>
            </div>
            {quotes.map(quote => (
              <div
                key={`${quote.symbol}.${quote.exchange}`}
                className="quote-row"
                onClick={() => onSymbolSelect?.(quote.symbol, quote.exchange)}
              >
                <span className="col-symbol">
                  {quote.symbol}
                  <span className="exchange-tag">{quote.exchange}</span>
                </span>
                <span className="col-name">{quote.name}</span>
                <span className={`col-price ${quote.change >= 0 ? 'up' : 'down'}`}>
                  {quote.price.toFixed(2)}
                </span>
                <span className={`col-change ${quote.change >= 0 ? 'up' : 'down'}`}>
                  {quote.change >= 0 ? '+' : ''}{quote.changePercent.toFixed(2)}%
                </span>
              </div>
            ))}
          </div>
        ) : (
          <div className="quote-detail-list">
            <div className="quote-header">
              <span className="col-symbol">代码</span>
              <span className="col-name">名称</span>
              <span className="col-price">最新价</span>
              <span className="col-change">涨跌</span>
              <span className="col-vol">成交量</span>
            </div>
            {sortedQuotes.map(quote => (
              <div
                key={`${quote.symbol}.${quote.exchange}`}
                className="quote-row"
                onClick={() => onSymbolSelect?.(quote.symbol, quote.exchange)}
              >
                <span className="col-symbol">
                  {quote.symbol}
                  <span className="exchange-tag">{quote.exchange}</span>
                </span>
                <span className="col-name">{quote.name}</span>
                <span className={`col-price ${quote.change >= 0 ? 'up' : 'down'}`}>
                  {quote.price.toFixed(2)}
                </span>
                <span className={`col-change ${quote.change >= 0 ? 'up' : 'down'}`}>
                  {quote.change >= 0 ? '+' : ''}{quote.change.toFixed(2)}
                </span>
                <span className="col-vol">{formatVolume(quote.volume)}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Market Overview */}
      <div className="market-overview">
        <div className="overview-item">
          <span className="overview-label">上涨</span>
          <span className="overview-value up">{gainers.length}</span>
        </div>
        <div className="overview-item">
          <span className="overview-label">下跌</span>
          <span className="overview-value down">{losers.length}</span>
        </div>
        <div className="overview-item">
          <span className="overview-label">平盘</span>
          <span className="overview-value">{quotes.length - gainers.length - losers.length}</span>
        </div>
      </div>
    </div>
  )
}
