/**
 * GNN 信号指示器
 *
 * 展示 PyTorch Geometric GAT 模型生成的股票信号
 */
import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Chip,
  LinearProgress,
  CircularProgress,
  Alert,
  Tooltip,
  IconButton,
} from '@mui/material';
import {
  PsychologyOutlined,
  RefreshOutlined,
  TrendingUp,
  TrendingDown,
  RemoveOutlined,
} from '@mui/icons-material';
import { graphApi } from './api';
import type { GNNSignal } from './types';

interface GNNSignalIndicatorProps {
  symbol: string;
  compact?: boolean;
  onSignalChange?: (signal: GNNSignal) => void;
}

interface SignalConfig {
  color: 'success' | 'error' | 'warning' | 'default';
  icon: React.ReactNode;
  label: string;
}

const SIGNAL_CONFIG: Record<string, SignalConfig> = {
  BUY: {
    color: 'success',
    icon: <TrendingUp fontSize="small" />,
    label: '买入',
  },
  SELL: {
    color: 'error',
    icon: <TrendingDown fontSize="small" />,
    label: '卖出',
  },
  HOLD: {
    color: 'warning',
    icon: <RemoveOutlined fontSize="small" />,
    label: '持有',
  },
};

export const GNNSignalIndicator: React.FC<GNNSignalIndicatorProps> = ({
  symbol,
  compact = false,
  onSignalChange,
}) => {
  const [loading, setLoading] = useState(false);
  const [signal, setSignal] = useState<GNNSignal | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchSignal = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await graphApi.getGNNSignals(symbol);
      const sig = Array.isArray(result) ? result.find(s => s.symbol === symbol) : result;
      if (sig) {
        setSignal(sig);
        onSignalChange?.(sig);
      } else {
        setError('未找到该股票的 GNN 信号');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '获取 GNN 信号失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (symbol) {
      fetchSignal();
    }
  }, [symbol]);

  if (compact) {
    return (
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
        {loading ? (
          <CircularProgress size={16} />
        ) : signal ? (
          <>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
              {SIGNAL_CONFIG[signal.signal]?.icon}
              <Chip
                size="small"
                label={SIGNAL_CONFIG[signal.signal]?.label || signal.signal}
                color={SIGNAL_CONFIG[signal.signal]?.color}
                variant="filled"
                sx={{ fontSize: '11px', height: 22 }}
              />
            </Box>
            <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
              {signal.score >= 0.7 ? '强' : signal.score >= 0.5 ? '中' : '弱'}
              {signal.score >= 0 ? '信号' : ''}
            </Typography>
          </>
        ) : (
          <Typography variant="caption" color="text.secondary">
            --
          </Typography>
        )}
      </Box>
    );
  }

  return (
    <Card sx={{ height: '100%' }}>
      <CardContent>
        {/* Header */}
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <PsychologyOutlined fontSize="small" color="primary" />
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              GNN 模型信号
            </Typography>
          </Box>
          <IconButton size="small" onClick={fetchSignal} disabled={loading}>
            <RefreshOutlined fontSize="small" />
          </IconButton>
        </Box>

        {loading && !signal && (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
            <CircularProgress size={32} />
          </Box>
        )}

        {error && (
          <Alert severity="warning" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {signal && (
          <>
            {/* 主信号 */}
            <Box sx={{ textAlign: 'center', mb: 3 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 1 }}>
                {SIGNAL_CONFIG[signal.signal]?.icon}
                <Chip
                  label={SIGNAL_CONFIG[signal.signal]?.label || signal.signal}
                  color={SIGNAL_CONFIG[signal.signal]?.color}
                  size="medium"
                  sx={{
                    fontSize: '18px',
                    fontWeight: '700',
                    px: 3,
                    py: 1.5,
                  }}
                />
              </Box>
              <Box sx={{ mt: 1 }}>
                <Typography variant="caption" color="text.secondary">
                  置信度: {(signal.score * 100).toFixed(1)}%
                </Typography>
              </Box>
            </Box>

            {/* 概率分布 */}
            <Box sx={{ mb: 2 }}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }} gutterBottom>
                概率分布
              </Typography>

              <Box sx={{ mb: 1.5 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                  <Typography variant="caption">买入概率</Typography>
                  <Typography variant="caption" sx={{ fontWeight: 600 }} color="success.main">
                    {(signal.probabilities.BUY * 100).toFixed(1)}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={signal.probabilities.BUY * 100}
                  color="success"
                />
              </Box>

              <Box sx={{ mb: 1.5 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                  <Typography variant="caption">持有可能性</Typography>
                  <Typography variant="caption" sx={{ fontWeight: 600 }} color="warning.main">
                    {(signal.probabilities.HOLD * 100).toFixed(1)}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={signal.probabilities.HOLD * 100}
                  color="warning"
                />
              </Box>

              <Box sx={{ mb: 1.5 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                  <Typography variant="caption">卖出概率</Typography>
                  <Typography variant="caption" sx={{ fontWeight: 600 }} color="error.main">
                    {(signal.probabilities.SELL * 100).toFixed(1)}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={signal.probabilities.SELL * 100}
                  color="error"
                />
              </Box>
            </Box>

            {/* 模型信息 */}
            <Alert severity="info" icon={false} sx={{ mt: 2 }}>
              <Typography variant="caption" color="text.secondary">
                模型来源: {signal.model_source || 'GNN-GAT'} | 股票代码: {symbol}
              </Typography>
            </Alert>
          </>
        )}
      </CardContent>
    </Card>
  );
};

/**
 * GNN 信号迷你指示器（用于列表项中）
 */
export const GNNSignalBadge: React.FC<{ signal: 'BUY' | 'HOLD' | 'SELL'; score?: number }> = ({
  signal,
  score,
}) => {
  const config = SIGNAL_CONFIG[signal];
  if (!config) return null;

  return (
    <Tooltip title={score ? `置信度: ${(score * 100).toFixed(1)}%` : config.label}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.3 }}>
        {config.icon}
        <Chip
          size="small"
          label={config.label}
          color={config.color}
          variant="filled"
          sx={{ fontSize: '10px', height: 20, minWidth: 40 }}
        />
      </Box>
    </Tooltip>
  );
};
