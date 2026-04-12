import React from 'react';
import type { Decision } from './types';
import './DecisionDetailPanel.css';

interface DecisionDetailPanelProps {
  decision: Decision | null;
  onClose: () => void;
}

const getSignalColor = (signal?: string): string => {
  if (!signal) return '#6b7280';
  const s = signal.toUpperCase();
  if (s === 'BUY') return '#22c55e';
  if (s === 'SELL') return '#ef4444';
  if (s === 'HOLD') return '#f59e0b';
  return '#6b7280';
};

const getSignalLabel = (signal?: string): string => {
  if (!signal) return '-';
  const s = signal.toUpperCase();
  if (s === 'BUY') return '买入';
  if (s === 'SELL') return '卖出';
  if (s === 'HOLD') return '持有';
  return signal;
};

const KGSIgnalBadge: React.FC<{ signal?: string; score?: number; label: string }> = ({ signal, score, label }) => (
  <div className="kg-signal-item">
    <span className="kg-signal-label">{label}</span>
    <span
      className="kg-signal-value"
      style={{ color: getSignalColor(signal) }}
    >
      {getSignalLabel(signal)}
    </span>
    {score !== undefined && (
      <span className="kg-signal-score">{(score * 100).toFixed(0)}%</span>
    )}
  </div>
);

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

        {/* KG Bridge Signals (NEW) */}
        {decision.kg_signals && (
          <section className="detail-section">
            <h4>知识图谱信号</h4>
            <div className="kg-signals-grid">
              <KGSIgnalBadge
                label="综合信号"
                signal={decision.kg_signals.composite_signal?.signal}
                score={decision.kg_signals.composite_signal?.score}
              />
              <KGSIgnalBadge
                label="事件情感"
                signal={decision.kg_signals.event_sentiment_signal?.signal}
                score={decision.kg_signals.event_sentiment_signal?.score}
              />
              <KGSIgnalBadge
                label="行业信号"
                signal={decision.kg_signals.industry_signal?.signal}
                score={decision.kg_signals.industry_signal?.score}
              />
              <KGSIgnalBadge
                label="产业链传导"
                signal={decision.kg_signals.chain_reaction_signal?.signal}
                score={decision.kg_signals.chain_reaction_signal?.score}
              />
              {decision.kg_signals.macro_sensitivity_signal && (
                <div className="kg-signal-item">
                  <span className="kg-signal-label">宏观敏感度</span>
                  <span className="kg-signal-value">{decision.kg_signals.macro_sensitivity_signal.sensitivity}</span>
                </div>
              )}
              {decision.kg_signals.gnn_signal && (
                <>
                  <KGSIgnalBadge
                    label="GNN信号"
                    signal={decision.kg_signals.gnn_signal.signal}
                    score={decision.kg_signals.gnn_signal.score}
                  />
                  {decision.kg_signals.gnn_signal.probabilities && (
                    <div className="kg-signal-item kg-probabilities">
                      <span className="kg-signal-label">概率分布</span>
                      <span className="kg-prob-values">
                        BUY: {(decision.kg_signals.gnn_signal.probabilities.BUY * 100).toFixed(0)}%
                        HOLD: {(decision.kg_signals.gnn_signal.probabilities.HOLD * 100).toFixed(0)}%
                        SELL: {(decision.kg_signals.gnn_signal.probabilities.SELL * 100).toFixed(0)}%
                      </span>
                    </div>
                  )}
                </>
              )}
            </div>
            {decision.kg_agreement_score !== undefined && (
              <div className="kg-agreement">
                <span className="label">KG一致度</span>
                <span className="value">{(decision.kg_agreement_score * 100).toFixed(0)}%</span>
              </div>
            )}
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
