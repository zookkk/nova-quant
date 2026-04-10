import { useState, useMemo } from 'react'
import { useStockList } from '../../hooks/useMarketData'
import './StockSearch.css'

interface StockSearchProps {
  onSymbolSelect: (symbol: string, exchange: string, name: string) => void
}

export function StockSearch({ onSymbolSelect }: StockSearchProps) {
  const { stocks, loading } = useStockList()
  const [query, setQuery] = useState('')
  const [isOpen, setIsOpen] = useState(false)

  const filtered = useMemo(() => {
    if (!query.trim()) return []
    const q = query.toLowerCase()
    return stocks
      .filter(s =>
        s.symbol.toLowerCase().includes(q) ||
        s.name?.toLowerCase().includes(q) ||
        `${s.symbol}.${s.exchange}`.toLowerCase().includes(q)
      )
      .slice(0, 20)
  }, [query, stocks])

  const handleSelect = (symbol: string, exchange: string, name: string) => {
    onSymbolSelect(symbol, exchange, name)
    setQuery('')
    setIsOpen(false)
  }

  return (
    <div className="stock-search">
      <div className="search-input-wrapper">
        <input
          type="text"
          value={query}
          onChange={(e) => { setQuery(e.target.value); setIsOpen(true) }}
          onFocus={() => setIsOpen(true)}
          placeholder="搜索股票代码或名称..."
          className="search-input"
        />
        {query && (
          <button className="clear-btn" onClick={() => { setQuery(''); setIsOpen(false) }}>
            ×
          </button>
        )}
      </div>

      {isOpen && query && (
        <div className="search-results">
          {loading ? (
            <div className="search-loading">加载中...</div>
          ) : filtered.length === 0 ? (
            <div className="search-empty">未找到匹配的股票</div>
          ) : (
            filtered.map(s => (
              <div
                key={`${s.symbol}.${s.exchange}`}
                className="search-result-item"
                onClick={() => handleSelect(s.symbol, s.exchange, s.name)}
              >
                <span className="result-symbol">{s.symbol}</span>
                <span className="result-exchange">{s.exchange}</span>
                <span className="result-name">{s.name}</span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  )
}
