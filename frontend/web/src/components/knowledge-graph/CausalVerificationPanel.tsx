/**
 * 因果推断验证面板
 *
 * 展示 DoWhy 因果验证结果，包括因果效应、置信度、混淆因素等
 */
import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  LinearProgress,
  Chip,
  Grid,
  Alert,
  AlertTitle,
  CircularProgress,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Tooltip,
} from '@mui/material';
import {
  ScienceOutlined,
  CheckCircleOutlined,
  WarningAmber,
  RefreshOutlined,
} from '@mui/icons-material';
import { graphApi } from './api';
import type { CausalVerification } from './types';

interface CausalVerificationPanelProps {
  symbol: string;
  treatment?: string;
  outcome?: string;
  onVerificationComplete?: (result: CausalVerification) => void;
}

interface ConfounderFactor {
  name: string;
  description: string;
  impact: 'high' | 'medium' | 'low';
  controlled: boolean;
}

export const CausalVerificationPanel: React.FC<CausalVerificationPanelProps> = ({
  symbol,
  treatment: initialTreatment,
  outcome: initialOutcome,
  onVerificationComplete,
}) => {
  const [loading, setLoading] = useState(false);
  const [verification, setVerification] = useState<CausalVerification | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [treatment, setTreatment] = useState(initialTreatment || 'event_sentiment');
  const [outcome, setOutcome] = useState(initialOutcome || 'stock_return_5d');

  const TREATMENT_OPTIONS = [
    { value: 'event_sentiment', label: '事件情感' },
    { value: 'announcement', label: '公告发布' },
    { value: 'earnings_surprise', label: '财报超预期' },
    { value: 'industry_news', label: '行业新闻' },
  ];

  const OUTCOME_OPTIONS = [
    { value: 'stock_return_5d', label: '5日收益' },
    { value: 'stock_return_10d', label: '10日收益' },
    { value: 'stock_return_20d', label: '20日收益' },
    { value: 'abnormal_return', label: '超额收益' },
  ];

  const confounderFactors: ConfounderFactor[] = [
    { name: '大盘走势', description: '市场整体波动对个股的影响', impact: 'high', controlled: true },
    { name: '行业轮动', description: '所属行业板块的整体表现', impact: 'high', controlled: true },
    { name: '宏观政策', description: '货币政策、财政政策等', impact: 'medium', controlled: true },
    { name: '季节性因素', description: '财报季、分红季等周期性影响', impact: 'low', controlled: false },
  ];

  const runVerification = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await graphApi.getCausalVerification(symbol, treatment, outcome);
      setVerification(result);
      onVerificationComplete?.(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : '因果验证失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (symbol) {
      runVerification();
    }
  }, [symbol]);

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'success';
    if (confidence >= 0.6) return 'warning';
    return 'error';
  };

  const getEffectStrength = (effect: number) => {
    const abs = Math.abs(effect);
    if (abs >= 0.5) return { label: '强效应', color: 'success' };
    if (abs >= 0.3) return { label: '中等效应', color: 'warning' };
    return { label: '弱效应', color: 'default' };
  };

  return (
    <Card
      sx={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      <CardContent sx={{ flex: 1 }}>
        {/* Header */}
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <ScienceOutlined fontSize="small" color="primary" />
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              因果推断验证
            </Typography>
          </Box>
          <Button
            size="small"
            startIcon={<RefreshOutlined />}
            onClick={runVerification}
            disabled={loading}
          >
            刷新
          </Button>
        </Box>

        {loading && !verification && (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
            <CircularProgress size={32} />
          </Box>
        )}

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {!verification && !loading && !error && (
          <Alert severity="info" sx={{ mb: 2 }}>
            <AlertTitle>暂无数据</AlertTitle>
            点击"刷新"按钮运行因果推断分析
          </Alert>
        )}

        {verification && (
          <>
            {/* 配置选择 */}
            <Grid container spacing={2} sx={{ mb: 2 }}>
              <Grid size={6}>
                <FormControl fullWidth size="small">
                  <InputLabel>处理变量</InputLabel>
                  <Select
                    value={treatment}
                    label="处理变量"
                    onChange={(e) => setTreatment(e.target.value)}
                  >
                    {TREATMENT_OPTIONS.map(opt => (
                      <MenuItem key={opt.value} value={opt.value}>{opt.label}</MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Grid>
              <Grid size={6}>
                <FormControl fullWidth size="small">
                  <InputLabel>结果变量</InputLabel>
                  <Select
                    value={outcome}
                    label="结果变量"
                    onChange={(e) => setOutcome(e.target.value)}
                  >
                    {OUTCOME_OPTIONS.map(opt => (
                      <MenuItem key={opt.value} value={opt.value}>{opt.label}</MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Grid>
            </Grid>

            {/* 主要结果 */}
            <Box sx={{ mb: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  因果效应:
                </Typography>
                <Typography variant="h6" sx={{ fontWeight: 700 }} color="primary">
                  {(verification.causal_effect * 100).toFixed(1)}%
                </Typography>
                <Chip
                  size="small"
                  label={getEffectStrength(verification.causal_effect).label}
                  color={getEffectStrength(verification.causal_effect).color as any}
                />
              </Box>

              <Box sx={{ mb: 2 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                  <Typography variant="caption" color="text.secondary">
                    置信度
                  </Typography>
                  <Typography variant="caption" sx={{ fontWeight: 600 }}>
                    {(verification.confidence * 100).toFixed(0)}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={verification.confidence * 100}
                  color={getConfidenceColor(verification.confidence) as any}
                />
              </Box>

              {/* 显著性和验证结果 */}
              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                <Chip
                  icon={verification.is_significant ? <CheckCircleOutlined /> : <WarningAmber />}
                  label={verification.is_significant ? '统计显著' : '不显著'}
                  color={verification.is_significant ? 'success' : 'default'}
                  size="small"
                />
                <Chip
                  icon={verification.refutation_passed ? <CheckCircleOutlined /> : <WarningAmber />}
                  label={verification.refutation_passed ? '证伪通过' : '证伪未通过'}
                  color={verification.refutation_passed ? 'success' : 'warning'}
                  size="small"
                />
              </Box>
            </Box>

            {/* 混淆因素 */}
            <Box sx={{ mt: 2 }}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }} gutterBottom>
                混淆因素控制
              </Typography>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
                {confounderFactors.map(factor => (
                  <Box
                    key={factor.name}
                    sx={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 1,
                      py: 0.5,
                    }}
                  >
                    {factor.controlled ? (
                      <CheckCircleOutlined fontSize="small" color="success" />
                    ) : (
                      <WarningAmber fontSize="small" color="warning" />
                    )}
                    <Tooltip title={factor.description}>
                      <Typography variant="caption" sx={{ flex: 1 }}>
                        {factor.name}
                      </Typography>
                    </Tooltip>
                    <Chip
                      size="small"
                      label={factor.impact === 'high' ? '高影响' : factor.impact === 'medium' ? '中影响' : '低影响'}
                      color={factor.impact === 'high' ? 'error' : factor.impact === 'medium' ? 'warning' : 'default'}
                      variant="outlined"
                    />
                  </Box>
                ))}
              </Box>
            </Box>

            {/* 结论 */}
            <Alert
              severity={verification.is_significant && verification.refutation_passed ? 'success' : 'warning'}
              sx={{ mt: 2 }}
            >
              <AlertTitle>结论</AlertTitle>
              {verification.is_significant && verification.refutation_passed
                ? `${treatment === 'event_sentiment' ? '事件情感' : treatment} 对 ${outcome === 'stock_return_5d' ? '短期股价' : outcome} 存在显著因果影响，效应强度 ${(Math.abs(verification.causal_effect) * 100).toFixed(1)}%`
                : '当前数据不足以支持显著的因果关系结论，建议增加样本量或调整模型参数'}
            </Alert>
          </>
        )}
      </CardContent>
    </Card>
  );
};
