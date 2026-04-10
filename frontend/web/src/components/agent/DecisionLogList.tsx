import React from 'react';
import type { Decision } from './types';
import './DecisionLogList.css';

interface DecisionLogListProps {
  decisions: Decision[];
  loading: boolean;
  error: string | null;
  onSelectDecision: (decision: Decision) => void;
  selectedDecisionId?: string;
  filters: Record<string, string>;
  onFilterChange: (filters: Record<string, string>) => void;
  onLoadMore: () => void;
  hasMore: boolean;
}

export const DecisionLogList: React.FC<DecisionLogListProps> = ({
  decisions,
  loading,
  error,
  onSelectDecision,
  selectedDecisionId,
  filters,
  onFilterChange,
  onLoadMore,
  hasMore
}) => {
  const getActionColor = (action: string) => {
    switch (action) {
      case 'buy': return 'var(--color-up, #ff4d4f)';
      case 'sell': return 'var(--color-down, #52c41a)';
      case 'hold': return '#8c8c8c';
      default: return '#666';
    }
  };

  const getRegimeBadge = (regime: string | null) => {
    if (!regime) return null;
    const colors: Record<string, string> = {
      trending_up: '#52c41a',
      trending_down: '#ff4d4f',
      ranging: '#faad14',
      high_volatility: '#ff7a45',
      low_volatility: '#69c060',
      transitioning: '#8c8c8c'
    };
    const labels: Record<string, string> = {
      trending_up: '上涨',
      trending_down: '下跌',
      ranging: '震荡',
      high_volatility: '高波',
      low_volatility: '低波',
      transitioning: '转换'
    };
    return (
      <span
        className="regime-badge"
        style={{ backgroundColor: colors[regime] || '#8c8c8c' }}
      >
        {labels[regime] || regime}
      </span>
    );
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return '#52c41a';
      case 'pending': return '#faad14';
      case 'executing': return '#1890ff';
      case 'failed': return '#ff4d4f';
      case 'rejected': return '#8c8c8c';
      default: return '#666';
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString('zh-CN', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  };

  return (
    <div className="decision-log-list">
      <div className="decision-log-header">
        <h2>决策日志</h2>
        <div className="decision-filters">
          <select
            value={filters.action || ''}
            onChange={(e) => onFilterChange({ ...filters, action: e.target.value })}
          >
            <option value="">全部动作</option>
            <option value="buy">买入</option>
            <option value="sell">卖出</option>
            <option value="hold">观望</option>
          </select>

          <select
            value={filters.market_regime || ''}
            onChange={(e) => onFilterChange({ ...filters, market_regime: e.target.value })}
          >
            <option value="">全部市场状态</option>
            <option value="trending_up">上涨趋势</option>
            <option value="trending_down">下跌趋势</option>
            <option value="ranging">震荡</option>
            <option value="high_volatility">高波动</option>
            <option value="low_volatility">低波动</option>
            <option value="transitioning">转换期</option>
          </select>

          <input
            type="text"
            placeholder="标的代码"
            value={filters.symbol || ''}
            onChange={(e) => onFilterChange({ ...filters, symbol: e.target.value })}
          />

          <input
            type="number"
            placeholder="最小置信度"
            min="0"
            max="1"
            step="0.1"
            value={filters.min_confidence || ''}
            onChange={(e) => onFilterChange({ ...filters, min_confidence: e.target.value })}
          />
        </div>
      </div>

      {loading && decisions.length === 0 && (
        <div className="loading-state">加载中...</div>
      )}

      {error && (
        <div className="error-state">错误: {error}</div>
      )}

      <div className="decision-cards">
        {decisions.map((decision) => (
          <div
            key={decision.id}
            className={`decision-card ${decision.id === selectedDecisionId ? 'selected' : ''}`}
            onClick={() => onSelectDecision(decision)}
          >
            <div className="decision-card-header">
              <span
                className="decision-action"
                style={{ color: getActionColor(decision.action) }}
              >
                {decision.action === 'buy' ? '买入' : decision.action === 'sell' ? '卖出' : '观望'}
              </span>
              <span className="decision-symbol">{decision.symbol}</span>
              <span className="decision-time">{formatDate(decision.timestamp)}</span>
            </div>

            <div className="decision-card-body">
              <div className="decision-metrics">
                <span className="metric">
                  置信度: <strong>{(decision.confidence * 100).toFixed(0)}%</strong>
                </span>
                {decision.quantity && (
                  <span className="metric">
                    数量: <strong>{decision.quantity}</strong>
                  </span>
                )}
                {decision.price_limit && (
                  <span className="metric">
                    限价: <strong>{decision.price_limit}</strong>
                  </span>
                )}
              </div>

              <div className="decision-card-footer">
                {getRegimeBadge(decision.market_regime)}
                <span
                  className="execution-status"
                  style={{ color: getStatusColor(decision.execution_status) }}
                >
                  {decision.execution_status === 'pending' && '待执行'}
                  {decision.execution_status === 'executing' && '执行中'}
                  {decision.execution_status === 'completed' && '已完成'}
                  {decision.execution_status === 'failed' && '失败'}
                  {decision.execution_status === 'rejected' && '已拒绝'}
                </span>
              </div>
            </div>
          </div>
        ))}
      </div>

      {hasMore && !loading && (
        <button className="load-more-btn" onClick={onLoadMore}>
          加载更多
        </button>
      )}
    </div>
  );
};
