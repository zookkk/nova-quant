/**
 * 决策证据展示组件
 *
 * 整合 Graph RAG、因果推断、GNN 信号等多种证据，
 * 为 Agent 决策提供可解释性支持
 */
import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Chip,
  Grid,
  LinearProgress,
  Alert,
  AlertTitle,
  Button,
  CircularProgress,
  Paper,
} from '@mui/material';
import {
  GavelOutlined,
  PsychologyOutlined,
  ScienceOutlined,
  Assessment,
  CheckCircle,
  ErrorOutlined,
} from '@mui/icons-material';
import { graphApi } from './api';
import type { GraphSignal, GNNSignal, CausalVerification } from './types';

interface KGDecisionEvidenceProps {
  symbol: string;
  onDecision?: (decision: DecisionSummary) => void;
}

export interface DecisionSummary {
  symbol: string;
  compositeSignal: 'BUY' | 'HOLD' | 'SELL';
  confidence: number;
  evidenceCount: number;
  evidence: EvidenceItem[];
}

interface EvidenceItem {
  type: string;
  description: string;
  score: number;
  weight: number;
}

export const KGDecisionEvidence: React.FC<KGDecisionEvidenceProps> = ({
  symbol,
  onDecision,
}) => {
  const [loading, setLoading] = useState(false);
  const [graphSignal, setGraphSignal] = useState<GraphSignal | null>(null);
  const [gnnSignal, setGnnSignal] = useState<GNNSignal | null>(null);
  const [causalVerification, setCausalVerification] = useState<CausalVerification | null>(null);
  const [compositeResult, setCompositeResult] = useState<DecisionSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  const computeCompositeDecision = () => {
    if (!graphSignal && !gnnSignal && !causalVerification) return null;

    const evidence: EvidenceItem[] = [];
    let totalScore = 0;
    let totalWeight = 0;

    if (graphSignal) {
      const signalScore = graphSignal.composite_signal.signal === 'BUY' ? 1 :
                         graphSignal.composite_signal.signal === 'SELL' ? -1 : 0;
      evidence.push({
        type: 'graph_signal',
        description: `图谱综合信号: ${graphSignal.composite_signal.signal}`,
        score: signalScore,
        weight: 0.4,
      });
      totalScore += signalScore * 0.4;
      totalWeight += 0.4;
    }

    if (gnnSignal) {
      const signalScore = gnnSignal.signal === 'BUY' ? 1 :
                         gnnSignal.signal === 'SELL' ? -1 : 0;
      evidence.push({
        type: 'gnn_signal',
        description: `GNN 信号: ${gnnSignal.signal} (置信度: ${(gnnSignal.score * 100).toFixed(0)}%)`,
        score: signalScore,
        weight: 0.35,
      });
      totalScore += signalScore * 0.35;
      totalWeight += 0.35;
    }

    if (causalVerification) {
      const signalScore = causalVerification.causal_effect > 0.1 ? 1 :
                         causalVerification.causal_effect < -0.1 ? -1 : 0;
      const weight = causalVerification.is_significant ? 0.25 : 0.1;
      evidence.push({
        type: 'causal_verification',
        description: `因果效应: ${(causalVerification.causal_effect * 100).toFixed(1)}% (${causalVerification.is_significant ? '显著' : '不显著'})`,
        score: signalScore,
        weight,
      });
      totalScore += signalScore * weight;
      totalWeight += weight;
    }

    const normalizedScore = totalWeight > 0 ? totalScore / totalWeight : 0;
    const compositeSignal: 'BUY' | 'HOLD' | 'SELL' =
      normalizedScore > 0.3 ? 'BUY' :
      normalizedScore < -0.3 ? 'SELL' : 'HOLD';

    const result: DecisionSummary = {
      symbol,
      compositeSignal,
      confidence: Math.abs(normalizedScore),
      evidenceCount: evidence.length,
      evidence,
    };

    setCompositeResult(result);
    onDecision?.(result);
    return result;
  };

  useEffect(() => {
    if (symbol) {
      fetchAllEvidence();
    }
  }, [symbol]);

  useEffect(() => {
    if (graphSignal || gnnSignal || causalVerification) {
      computeCompositeDecision();
    }
  }, [graphSignal, gnnSignal, causalVerification]);

  const fetchAllEvidence = async () => {
    setLoading(true);
    setError(null);

    const promises = [
      graphApi.getGraphSignals(symbol).then(setGraphSignal).catch(() => null),
      graphApi.getGNNSignals(symbol).then((result) => {
        const sig = Array.isArray(result) ? result.find(s => s.symbol === symbol) : result;
        if (sig && 'signal' in sig) setGnnSignal(sig);
      }).catch(() => null),
      graphApi.getCausalVerificationBySymbol(symbol).then((results) => {
        if (Array.isArray(results) && results.length > 0) {
          setCausalVerification(results[0]);
        }
      }).catch(() => null),
    ];

    await Promise.all(promises);
    setLoading(false);
  };

  const getSignalColor = (signal: string) => {
    switch (signal) {
      case 'BUY': return 'success';
      case 'SELL': return 'error';
      default: return 'warning';
    }
  };

  if (loading && !compositeResult) {
    return (
      <Card>
        <CardContent sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
          <CircularProgress />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card sx={{ height: '100%' }}>
      <CardContent>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
          <GavelOutlined fontSize="small" color="primary" />
          <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
            决策证据链
          </Typography>
        </Box>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {/* Evidence Step 1: Graph Signal */}
        <Box sx={{ mb: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
            <Box
              sx={{
                width: 24,
                height: 24,
                borderRadius: '50%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                bgcolor: graphSignal ? 'success.main' : 'text.secondary',
              }}
            >
              <PsychologyOutlined fontSize="small" sx={{ color: 'white' }} />
            </Box>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>图谱信号</Typography>
          </Box>
          <Box sx={{ pl: 4.5 }}>
            {graphSignal ? (
              <Paper variant="outlined" sx={{ p: 2 }}>
                <Grid container spacing={2}>
                  <Grid size={6}>
                    <Chip
                      label={graphSignal.composite_signal.signal}
                      color={getSignalColor(graphSignal.composite_signal.signal)}
                      size="small"
                    />
                  </Grid>
                  <Grid size={6}>
                    <Typography variant="caption" color="text.secondary">
                      置信度: {(graphSignal.confidence * 100).toFixed(0)}%
                    </Typography>
                  </Grid>
                </Grid>
                <Box sx={{ mt: 1 }}>
                  {graphSignal.evidence.slice(0, 2).map((e, i) => (
                    <Typography key={i} variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                      • {e.description}
                    </Typography>
                  ))}
                </Box>
              </Paper>
            ) : (
              <Typography variant="caption" color="text.secondary">
                暂无图谱信号数据
              </Typography>
            )}
          </Box>
        </Box>

        {/* Evidence Step 2: GNN */}
        <Box sx={{ mb: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
            <Box
              sx={{
                width: 24,
                height: 24,
                borderRadius: '50%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                bgcolor: gnnSignal ? 'success.main' : 'text.secondary',
              }}
            >
              <Assessment fontSize="small" sx={{ color: 'white' }} />
            </Box>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>GNN 预测</Typography>
          </Box>
          <Box sx={{ pl: 4.5 }}>
            {gnnSignal ? (
              <Paper variant="outlined" sx={{ p: 2 }}>
                <Chip
                  label={`${gnnSignal.signal} (${(gnnSignal.score * 100).toFixed(0)}%)`}
                  color={getSignalColor(gnnSignal.signal)}
                  size="small"
                />
                <Box sx={{ mt: 1 }}>
                  <LinearProgress
                    variant="determinate"
                    value={gnnSignal.probabilities.BUY * 100}
                    color="success"
                    sx={{ mb: 0.5 }}
                  />
                  <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                    <Typography variant="caption">BUY: {(gnnSignal.probabilities.BUY * 100).toFixed(0)}%</Typography>
                    <Typography variant="caption">SELL: {(gnnSignal.probabilities.SELL * 100).toFixed(0)}%</Typography>
                  </Box>
                </Box>
              </Paper>
            ) : (
              <Typography variant="caption" color="text.secondary">
                暂无 GNN 预测数据
              </Typography>
            )}
          </Box>
        </Box>

        {/* Evidence Step 3: Causal */}
        <Box sx={{ mb: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
            <Box
              sx={{
                width: 24,
                height: 24,
                borderRadius: '50%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                bgcolor: causalVerification ? 'success.main' : 'text.secondary',
              }}
            >
              <ScienceOutlined fontSize="small" sx={{ color: 'white' }} />
            </Box>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>因果验证</Typography>
          </Box>
          <Box sx={{ pl: 4.5 }}>
            {causalVerification ? (
              <Paper variant="outlined" sx={{ p: 2 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                  <Chip
                    label={`效应: ${(causalVerification.causal_effect * 100).toFixed(1)}%`}
                    size="small"
                  />
                  {causalVerification.is_significant ? (
                    <Chip
                      icon={<CheckCircle fontSize="small" />}
                      label="显著"
                      color="success"
                      size="small"
                    />
                  ) : (
                    <Chip
                      icon={<ErrorOutlined fontSize="small" />}
                      label="不显著"
                      color="default"
                      size="small"
                    />
                  )}
                </Box>
                <Typography variant="caption" color="text.secondary">
                  置信度: {(causalVerification.confidence * 100).toFixed(0)}% |
                  {causalVerification.refutation_passed ? ' 证伪通过' : ' 证伪未通过'}
                </Typography>
              </Paper>
            ) : (
              <Typography variant="caption" color="text.secondary">
                暂无因果验证数据
              </Typography>
            )}
          </Box>
        </Box>

        {/* Evidence Step 4: Composite */}
        <Box sx={{ mb: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
            <Box
              sx={{
                width: 24,
                height: 24,
                borderRadius: '50%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                bgcolor: compositeResult ? 'primary.main' : 'text.secondary',
              }}
            >
              <GavelOutlined fontSize="small" sx={{ color: 'white' }} />
            </Box>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>综合决策</Typography>
          </Box>
          <Box sx={{ pl: 4.5 }}>
            {compositeResult ? (
              <Alert
                severity={compositeResult.compositeSignal === 'BUY' ? 'success' :
                          compositeResult.compositeSignal === 'SELL' ? 'error' : 'info'}
              >
                <AlertTitle>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Chip
                      label={compositeResult.compositeSignal}
                      color={getSignalColor(compositeResult.compositeSignal)}
                      size="small"
                    />
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>
                      综合置信度: {(compositeResult.confidence * 100).toFixed(0)}%
                    </Typography>
                  </Box>
                </AlertTitle>
                基于 {compositeResult.evidenceCount} 个证据源的综合分析
              </Alert>
            ) : (
              <Typography variant="caption" color="text.secondary">
                等待证据收集完成...
              </Typography>
            )}
          </Box>
        </Box>

        <Box sx={{ display: 'flex', gap: 1, mt: 2 }}>
          <Button
            size="small"
            variant="outlined"
            onClick={fetchAllEvidence}
            startIcon={<CircularProgress size={16} />}
            disabled={loading}
          >
            刷新证据
          </Button>
        </Box>
      </CardContent>
    </Card>
  );
};
