import React, { useState } from 'react';
import type { MarketRegime } from './types';
import './MarketRegimeDashboard.css';

interface MarketRegimeDashboardProps {
  symbol?: string;
  initialRegime?: MarketRegime | null;
  initialRegimeHistory?: MarketRegime[];
}

export const MarketRegimeDashboard: React.FC<MarketRegimeDashboardProps> = ({
  symbol,
  initialRegime = null,
  initialRegimeHistory = []
}) => {
  const [currentRegime] = useState<MarketRegime | null>(initialRegime);
  const [regimeHistory] = useState<MarketRegime[]>(initialRegimeHistory);

  const getRegimeInfo = (regime: string) => {
    const info: Record<string, { label: string; color: string; description: string }> = {
      trending_up: {
        label: '上涨趋势',
        color: '#52c41a',
        description: '均线多头排列，RSI在50-70区间'
      },
      trending_down: {
        label: '下跌趋势',
        color: '#ff4d4f',
        description: '均线空头排列，RSI在30-50区间'
      },
      ranging: {
        label: '震荡',
        color: '#faad14',
        description: '价格在均线附近震荡，无明显趋势'
      },
      high_volatility: {
        label: '高波动',
        color: '#ff7a45',
        description: 'ATR显著高于均值，日内振幅较大'
      },
      low_volatility: {
        label: '低波动',
        color: '#69c060',
        description: 'ATR低于均值，市场交投清淡'
      },
      transitioning: {
        label: '状态转换',
        color: '#8c8c8c',
        description: '技术指标矛盾，方向不明确'
      }
    };
    return info[regime] || { label: regime, color: '#8c8c8c', description: '' };
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString('zh-CN', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="market-regime-dashboard">
      <div className="regime-header">
        <h3>市场状态</h3>
        {symbol && <span className="symbol-badge">{symbol}</span>}
      </div>

      {currentRegime ? (
        <>
          <div
            className="current-regime"
            style={{ borderColor: getRegimeInfo(currentRegime.regime).color }}
          >
            <div className="regime-indicator">
              <div
                className="regime-dot"
                style={{ backgroundColor: getRegimeInfo(currentRegime.regime).color }}
              />
              <span className="regime-label">
                {getRegimeInfo(currentRegime.regime).label}
              </span>
            </div>
            <div className="regime-confidence">
              置信度: {(currentRegime.confidence * 100).toFixed(0)}%
            </div>
            <p className="regime-description">
              {getRegimeInfo(currentRegime.regime).description}
            </p>
          </div>

          <div className="regime-history">
            <h4>状态变化</h4>
            <div className="regime-timeline">
              {regimeHistory.slice(0, 10).map((r: MarketRegime) => (
                <div key={r.id} className="timeline-item">
                  <div
                    className="timeline-dot"
                    style={{ backgroundColor: getRegimeInfo(r.regime).color }}
                  />
                  <div className="timeline-content">
                    <span className="timeline-regime">
                      {getRegimeInfo(r.regime).label}
                    </span>
                    <span className="timeline-time">{formatDate(r.timestamp)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="regime-stats">
            <h4>状态统计 (24小时)</h4>
            <div className="stats-grid">
              {Object.entries(
                regimeHistory.reduce((acc: Record<string, number>, r: MarketRegime) => {
                  acc[r.regime] = (acc[r.regime] || 0) + 1;
                  return acc;
                }, {})
              ).map(([regime, count]) => (
                <div key={regime} className="stat-item">
                  <span
                    className="stat-dot"
                    style={{ backgroundColor: getRegimeInfo(regime).color }}
                  />
                  <span className="stat-label">{getRegimeInfo(regime).label}</span>
                  <span className="stat-value">{count}次</span>
                </div>
              ))}
            </div>
          </div>
        </>
      ) : (
        <div className="no-regime">
          <p>等待市场状态检测...</p>
        </div>
      )}
    </div>
  );
};
