import { useState } from 'react'
import './PositionList.css'

interface Position {
  symbol: string
  exchange: string
  name: string
  quantity: number
  available: number
  averageCost: number
  currentPrice: number
  marketValue: number
  pnl: number
  pnlPercent: number
  frozen?: number
}

interface PositionListProps {
  positions?: Position[]
  onSellClick?: (symbol: string, exchange: string) => void
}

export function PositionList({ positions = [], onSellClick }: PositionListProps) {
  const [sortBy, setSortBy] = useState<'symbol' | 'marketValue' | 'pnl' | 'pnlPercent'>('marketValue')
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc')

  // Calculate totals
  const totalMarketValue = positions.reduce((sum, p) => sum + p.marketValue, 0)
  const totalPnl = positions.reduce((sum, p) => sum + p.pnl, 0)
  const totalPnlPercent = totalMarketValue > 0 ? (totalPnl / (totalMarketValue - totalPnl) * 100) : 0

  const sortedPositions = [...positions].sort((a, b) => {
    let comparison = 0
    switch (sortBy) {
      case 'symbol':
        comparison = a.symbol.localeCompare(b.symbol)
        break
      case 'marketValue':
        comparison = a.marketValue - b.marketValue
        break
      case 'pnl':
        comparison = a.pnl - b.pnl
        break
      case 'pnlPercent':
        comparison = a.pnlPercent - b.pnlPercent
        break
    }
    return sortOrder === 'desc' ? -comparison : comparison
  })

  const handleSort = (key: typeof sortBy) => {
    if (sortBy === key) {
      setSortOrder(sortOrder === 'desc' ? 'asc' : 'desc')
    } else {
      setSortBy(key)
      setSortOrder('desc')
    }
  }

  if (positions.length === 0) {
    return (
      <div className="position-list">
        <div className="panel-header">
          <h3>持仓明细</h3>
        </div>
        <div className="empty-message">暂无持仓</div>
      </div>
    )
  }

  return (
    <div className="position-list">
      <div className="panel-header">
        <h3>持仓明细</h3>
        <div className="position-summary">
          <span className="summary-item">
            <span className="summary-label">总市值</span>
            <span className="summary-value">{totalMarketValue.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</span>
          </span>
          <span className={`summary-item ${totalPnl >= 0 ? 'up' : 'down'}`}>
            <span className="summary-label">总盈亏</span>
            <span className="summary-value">{totalPnl >= 0 ? '+' : ''}{totalPnl.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</span>
          </span>
          <span className={`summary-item ${totalPnlPercent >= 0 ? 'up' : 'down'}`}>
            <span className="summary-label">总盈亏率</span>
            <span className="summary-value">{totalPnlPercent >= 0 ? '+' : ''}{totalPnlPercent.toFixed(2)}%</span>
          </span>
        </div>
      </div>

      <div className="table-wrapper">
        <table className="position-table">
          <thead>
            <tr>
              <th onClick={() => handleSort('symbol')}>
                代码
                <span className={`sort-arrow ${sortBy === 'symbol' ? 'active' : ''}`}>{sortOrder === 'desc' ? '↓' : '↑'}</span>
              </th>
              <th>名称</th>
              <th>持仓</th>
              <th>可用</th>
              <th>成本价</th>
              <th>现价</th>
              <th onClick={() => handleSort('marketValue')}>
                市值
                <span className={`sort-arrow ${sortBy === 'marketValue' ? 'active' : ''}`}>{sortOrder === 'desc' ? '↓' : '↑'}</span>
              </th>
              <th onClick={() => handleSort('pnl')}>
                盈亏
                <span className={`sort-arrow ${sortBy === 'pnl' ? 'active' : ''}`}>{sortOrder === 'desc' ? '↓' : '↑'}</span>
              </th>
              <th onClick={() => handleSort('pnlPercent')}>
                盈亏率
                <span className={`sort-arrow ${sortBy === 'pnlPercent' ? 'active' : ''}`}>{sortOrder === 'desc' ? '↓' : '↑'}</span>
              </th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {sortedPositions.map(p => (
              <tr key={`${p.symbol}.${p.exchange}`}>
                <td>
                  <span className="symbol-code">{p.symbol}</span>
                  <span className="symbol-exchange">{p.exchange}</span>
                </td>
                <td>
                  <span className="symbol-name">{p.name}</span>
                  {p.frozen && p.frozen > 0 && (
                    <span className="frozen-tag" title="冻结数量">冻 {p.frozen}</span>
                  )}
                </td>
                <td className="num">{p.quantity.toLocaleString()}</td>
                <td className="num">{p.available.toLocaleString()}</td>
                <td className="num">{p.averageCost.toFixed(2)}</td>
                <td className="num">
                  <span className={p.currentPrice >= p.averageCost ? 'up' : 'down'}>
                    {p.currentPrice.toFixed(2)}
                  </span>
                </td>
                <td className="num">{p.marketValue.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</td>
                <td className={`num ${p.pnl >= 0 ? 'up' : 'down'}`}>
                  {p.pnl >= 0 ? '+' : ''}{p.pnl.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                </td>
                <td className={`num ${p.pnlPercent >= 0 ? 'up' : 'down'}`}>
                  {p.pnlPercent >= 0 ? '+' : ''}{p.pnlPercent.toFixed(2)}%
                </td>
                <td>
                  <button
                    className="sell-btn"
                    onClick={() => onSellClick?.(p.symbol, p.exchange)}
                    title="卖出"
                  >
                    卖出
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
