import { useState, useEffect, useCallback } from 'react'
import './OrderPanel.css'

interface OrderPanelProps {
  symbol?: string
  exchange?: string
  currentPrice?: number
  onSubmitOrder?: (order: OrderRequest) => void
}

export interface OrderRequest {
  symbol: string
  exchange: string
  side: 'buy' | 'sell'
  quantity: number
  price?: number
  orderType: 'limit' | 'market'
}

interface QuickQuantity {
  label: string
  multiplier: number
}

const QUICK_QUANTITIES: QuickQuantity[] = [
  { label: '1/4', multiplier: 0.25 },
  { label: '1/2', multiplier: 0.5 },
  { label: '全', multiplier: 1 },
]

export function OrderPanel({ symbol, exchange, currentPrice, onSubmitOrder }: OrderPanelProps) {
  const [side, setSide] = useState<'buy' | 'sell'>('buy')
  const [orderType, setOrderType] = useState<'limit' | 'market'>('limit')
  const [price, setPrice] = useState(currentPrice?.toString() || '')
  const [quantity, setQuantity] = useState('')
  const [availableCash] = useState(50000) // Mock available cash
  const [availableShares] = useState(2000) // Mock available shares for selected stock

  useEffect(() => {
    if (currentPrice) {
      setPrice(currentPrice.toString())
    }
  }, [currentPrice])

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!symbol || !exchange || !quantity) return

    const order: OrderRequest = {
      symbol,
      exchange,
      side,
      quantity: parseFloat(quantity),
      price: orderType === 'limit' ? parseFloat(price) : undefined,
      orderType,
    }

    onSubmitOrder?.(order)
    setQuantity('')
    setPrice(currentPrice?.toString() || '')
  }

  const handleQuickQuantity = useCallback((multiplier: number) => {
    if (side === 'buy') {
      // Calculate max buyable shares based on available cash
      const maxShares = availableCash / (currentPrice || 1)
      const targetShares = Math.floor(maxShares * multiplier / 100) * 100
      setQuantity(targetShares.toString())
    } else {
      // Calculate based on available shares
      const targetShares = Math.floor(availableShares * multiplier / 100) * 100
      setQuantity(targetShares.toString())
    }
  }, [side, availableCash, availableShares, currentPrice])

  const total = quantity && price ? parseFloat(quantity) * parseFloat(price) : 0
  const isValidQuantity = quantity && parseInt(quantity) % 100 === 0

  return (
    <div className="order-panel">
      <div className="panel-header">
        <h3>交易面板</h3>
        <div className="account-info">
          <span className="info-label">可用资金</span>
          <span className="info-value">{availableCash.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</span>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="order-form">
        {/* Side Selector */}
        <div className="form-group">
          <label>方向</label>
          <div className="side-selector">
            <button
              type="button"
              className={`side-btn buy ${side === 'buy' ? 'active' : ''}`}
              onClick={() => setSide('buy')}
            >
              买入
            </button>
            <button
              type="button"
              className={`side-btn sell ${side === 'sell' ? 'active' : ''}`}
              onClick={() => setSide('sell')}
            >
              卖出
            </button>
          </div>
        </div>

        {/* Order Type */}
        <div className="form-group">
          <label>类型</label>
          <div className="type-selector">
            <button
              type="button"
              className={orderType === 'limit' ? 'active' : ''}
              onClick={() => setOrderType('limit')}
            >
              限价
            </button>
            <button
              type="button"
              className={orderType === 'market' ? 'active' : ''}
              onClick={() => setOrderType('market')}
            >
              市价
            </button>
          </div>
        </div>

        {/* Price Input */}
        {orderType === 'limit' && (
          <div className="form-group">
            <label>
              价格
              {currentPrice && (
                <span className="price-hint">
                  当前: <span className={side === 'buy' ? 'up' : 'down'}>{currentPrice.toFixed(2)}</span>
                </span>
              )}
            </label>
            <input
              type="number"
              step="0.01"
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              placeholder="输入价格"
            />
          </div>
        )}

        {/* Quantity Input */}
        <div className="form-group">
          <label>
            数量
            {side === 'sell' && (
              <span className="price-hint">
                可卖: <span className="down">{availableShares}</span>
              </span>
            )}
          </label>
          <div className="quantity-input-group">
            <input
              type="number"
              step="100"
              min="100"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              placeholder="输入数量（100的整数倍）"
              className={!isValidQuantity && quantity ? 'invalid' : ''}
            />
            <div className="quick-quantities">
              {QUICK_QUANTITIES.map(q => (
                <button
                  key={q.label}
                  type="button"
                  className="quick-btn"
                  onClick={() => handleQuickQuantity(q.multiplier)}
                >
                  {q.label}
                </button>
              ))}
            </div>
          </div>
          {!isValidQuantity && quantity && (
            <span className="validation-error">数量必须是100的整数倍</span>
          )}
        </div>

        {/* Order Summary */}
        <div className="order-summary">
          <div className="summary-row">
            <span>单价</span>
            <span className="value">{price ? parseFloat(price).toFixed(2) : '--'}</span>
          </div>
          <div className="summary-row">
            <span>数量</span>
            <span className="value">{quantity || '--'}</span>
          </div>
          <div className="summary-row total">
            <span>合计</span>
            <span className="value">{total > 0 ? total.toFixed(2) : '--'} 元</span>
          </div>
        </div>

        {/* Submit Button */}
        <button
          type="submit"
          className={`submit-btn ${side}`}
          disabled={!symbol || !quantity || !isValidQuantity}
        >
          {side === 'buy' ? '买入' : '卖出'}
        </button>
      </form>
    </div>
  )
}
