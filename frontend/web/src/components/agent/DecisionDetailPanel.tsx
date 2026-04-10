import React from 'react';
import type { Decision } from './types';
import './DecisionDetailPanel.css';

interface DecisionDetailPanelProps {
  decision: Decision | null;
  onClose: () => void;
}

export const DecisionDetailPanel: React.FC<DecisionDetailPanelProps> = ({
  decision,
  onClose
}) => {
  if (!decision) {
    return (
      <div className="decision-detail-panel empty">
        <div className="empty-state">
          <p>选择一个决策查看详情</p>
        </div>
      </div>
    );
  }

  return (
    <div className="decision-detail-panel">
      <div className="panel-header">
        <h3>决策详情</h3>
        <button className="close-btn" onClick={onClose}>×</button>
      </div>

      <div className="panel-content">
        {/* Basic Info */}
        <section className="detail-section">
          <h4>基本信息</h4>
          <div className="detail-grid">
            <div className="detail-item">
              <span className="label">决策ID</span>
              <span className="value mono">{decision.id.slice(0, 8)}...</span>
            </div>
            <div className="detail-item">
              <span className="label">策略</span>
              <span className="value">{decision.strategy_name}</span>
            </div>
            <div className="detail-item">
              <span className="label">标的</span>
              <span className="value mono">{decision.symbol}</span>
            </div>
            <div className="detail-item">
              <span className="label">时间</span>
              <span className="value mono">
                {new Date(decision.timestamp).toLocaleString('zh-CN')}
              </span>
            </div>
            <div className="detail-item">
              <span className="label">动作</span>
              <span className={`value action-${decision.action}`}>
                {decision.action === 'buy' ? '买入' : decision.action === 'sell' ? '卖出' : '观望'}
              </span>
            </div>
            <div className="detail-item">
              <span className="label">置信度</span>
              <span className="value">
                <div className="confidence-bar">
                  <div
                    className="confidence-fill"
                    style={{ width: `${decision.confidence * 100}%` }}
                  />
                  <span>{(decision.confidence * 100).toFixed(0)}%</span>
                </div>
              </span>
            </div>
            {decision.quantity && (
              <div className="detail-item">
                <span className="label">数量</span>
                <span className="value mono">{decision.quantity}</span>
              </div>
            )}
            {decision.price_limit && (
              <div className="detail-item">
                <span className="label">限价</span>
                <span className="value mono">{decision.price_limit}</span>
              </div>
            )}
            <div className="detail-item">
              <span className="label">状态</span>
              <span className={`value status-${decision.execution_status}`}>
                {decision.execution_status}
              </span>
            </div>
          </div>
        </section>

        {/* Reasoning */}
        <section className="detail-section">
          <h4>决策理由</h4>
          <div className="reasoning-content">
            {decision.reasoning.split('\n').map((line, i) => (
              <p key={i}>{line}</p>
            ))}
          </div>
        </section>

        {/* Market Regime */}
        {decision.market_regime && (
          <section className="detail-section">
            <h4>市场状态</h4>
            <div className="detail-grid">
              <div className="detail-item">
                <span className="label">状态</span>
                <span className="value">{decision.market_regime}</span>
              </div>
              {decision.regime_confidence !== null && (
                <div className="detail-item">
                  <span className="label">置信度</span>
                  <span className="value">{(decision.regime_confidence * 100).toFixed(0)}%</span>
                </div>
              )}
            </div>
          </section>
        )}

        {/* Adjustments */}
        {decision.adjustments && typeof decision.adjustments === 'object' && (
          <section className="detail-section">
            <h4>置信度调整</h4>
            <div className="adjustments-list">
              {Object.entries(decision.adjustments as Record<string, number>).map(([key, value]) => (
                <div key={key} className="adjustment-item">
                  <span className="adjustment-label">{key}</span>
                  <span className="adjustment-value">
                    {value >= 1 ? '+' : ''}{((value - 1) * 100).toFixed(0)}%
                  </span>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Metadata */}
        <section className="detail-section meta">
          <h4>元数据</h4>
          <div className="meta-info">
            <span>创建时间: {new Date(decision.created_at).toLocaleString('zh-CN')}</span>
          </div>
        </section>
      </div>
    </div>
  );
};
