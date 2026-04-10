import React, { useState, useRef, useEffect } from 'react'
import './MarketRegimeBadge.css'

export interface MarketRegime {
  regime: string
  confidence: number
  timestamp: string
}

export interface MarketRegimeBadgeProps {
  regime?: MarketRegime | null
  onClick?: () => void
}

export const MarketRegimeBadge: React.FC<MarketRegimeBadgeProps> = ({
  regime,
  onClick
}) => {
  const [isOpen, setIsOpen] = useState(false)
  const popoverRef = useRef<HTMLDivElement>(null)

  const getRegimeInfo = (regimeType: string) => {
    const info: Record<string, { label: string; color: string; description: string }> = {
      trending_up: {
        label: '上涨趋势',
        color: 'var(--color-success)',
        description: '均线多头排列，RSI在50-70区间'
      },
      trending_down: {
        label: '下跌趋势',
        color: 'var(--color-up)',
        description: '均线空头排列，RSI在30-50区间'
      },
      ranging: {
        label: '震荡',
        color: 'var(--color-warning)',
        description: '价格在均线附近震荡，无明显趋势'
      },
      high_volatility: {
        label: '高波动',
        color: '#f97316',
        description: 'ATR显著高于均值，日内振幅较大'
      },
      low_volatility: {
        label: '低波动',
        color: 'var(--color-info)',
        description: 'ATR低于均值，市场交投清淡'
      },
      transitioning: {
        label: '状态转换',
        color: 'var(--color-text-muted)',
        description: '技术指标矛盾，方向不明确'
      }
    }
    return info[regimeType] || { label: regimeType, color: 'var(--color-text-muted)', description: '' }
  }

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(event.target as Node)) {
        setIsOpen(false)
      }
    }

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside)
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
    }
  }, [isOpen])

  const handleClick = () => {
    if (onClick) {
      onClick()
    } else {
      setIsOpen(!isOpen)
    }
  }

  if (!regime) {
    return (
      <div className="market-regime-badge market-regime-badge-waiting">
        <span className="regime-dot regime-dot-waiting" />
        <span className="regime-label">等待中</span>
      </div>
    )
  }

  const info = getRegimeInfo(regime.regime)

  return (
    <div className="market-regime-badge-wrapper" ref={popoverRef}>
      <button
        className="market-regime-badge"
        style={{ borderColor: info.color }}
        onClick={handleClick}
        aria-label={`市场状态: ${info.label}`}
        aria-expanded={isOpen}
      >
        <span
          className="regime-dot"
          style={{ backgroundColor: info.color }}
        />
        <span className="regime-label">{info.label}</span>
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="6 9 12 15 18 9" />
        </svg>
      </button>

      {isOpen && (
        <div className="market-regime-popover">
          <div className="popover-header">
            <span
              className="popover-regime-dot"
              style={{ backgroundColor: info.color }}
            />
            <span className="popover-regime-label">{info.label}</span>
          </div>
          <div className="popover-confidence">
            置信度: <strong>{(regime.confidence * 100).toFixed(0)}%</strong>
          </div>
          <p className="popover-description">{info.description}</p>
          <div className="popover-time">
            更新时间: {new Date(regime.timestamp).toLocaleString('zh-CN')}
          </div>
        </div>
      )}
    </div>
  )
}
