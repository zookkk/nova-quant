/**
 * 股票对比视图
 *
 * 支持多只股票的图谱信号、GNN信号、因果验证结果对比
 */
import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  Grid,
  Card,
  CardContent,
  Chip,
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Alert,
  CircularProgress,
} from '@mui/material';
import {
  Close,
  CompareArrows,
} from '@mui/icons-material';
import { graphApi } from './api';
import type { GraphSignal, GNNSignal, StockContext } from './types';
import { GNNSignalBadge } from './GNNSignalIndicator';

interface ComparisonItem {
  symbol: string;
  name: string;
  exchange: string;
  graphSignal: GraphSignal | null;
  gnnSignal: GNNSignal | null;
  context: StockContext | null;
  loading: boolean;
  error: string | null;
}

interface StockComparisonViewProps {
  initialSymbols?: Array<{ symbol: string; name: string; exchange: string }>;
  onStockSelect?: (symbol: string) => void;
  maxComparisons?: number;
}

export const StockComparisonView: React.FC<StockComparisonViewProps> = ({
  initialSymbols = [],
  maxComparisons = 4,
}) => {
  const [items, setItems] = useState<ComparisonItem[]>([]);
  const [loading, setLoading] = useState(false);

  const loadStockData = async (symbol: string, name: string, exchange: string): Promise<ComparisonItem> => {
    try {
      const [graphSignal, gnnSignal, context] = await Promise.all([
        graphApi.getGraphSignals(symbol).catch(() => null),
        graphApi.getGNNSignals(symbol).catch(() => null),
        graphApi.getStockContext(symbol, 1, 7).catch(() => null),
      ]);

      return {
        symbol,
        name,
        exchange,
        graphSignal: graphSignal as GraphSignal,
        gnnSignal: Array.isArray(gnnSignal) ? gnnSignal[0] : gnnSignal,
        context,
        loading: false,
        error: null,
      };
    } catch (err) {
      return {
        symbol,
        name,
        exchange,
        graphSignal: null,
        gnnSignal: null,
        context: null,
        loading: false,
        error: err instanceof Error ? err.message : '加载失败',
      };
    }
  };

  const removeSymbol = (symbol: string) => {
    setItems(prev => prev.filter(i => i.symbol !== symbol));
  };

  useEffect(() => {
    const loadInitial = async () => {
      if (initialSymbols.length > 0 && items.length === 0) {
        setLoading(true);
        const loaded = await Promise.all(
          initialSymbols.slice(0, maxComparisons).map(s =>
            loadStockData(s.symbol, s.name, s.exchange)
          )
        );
        setItems(loaded);
        setLoading(false);
      }
    };
    loadInitial();
  }, [initialSymbols]);

  const getSignalColor = (signal: string) => {
    switch (signal) {
      case 'BUY': return 'success';
      case 'SELL': return 'error';
      default: return 'warning';
    }
  };

  const getSignalLabel = (signal: string) => {
    switch (signal) {
      case 'BUY': return '买入';
      case 'SELL': return '卖出';
      default: return '持有';
    }
  };

  return (
    <Box sx={{ p: 2, height: '100%', overflow: 'auto' }}>
      {/* Header */}
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <CompareArrows color="primary" />
          <Typography variant="h6" sx={{ fontWeight: 600 }}>
            股票对比
          </Typography>
          <Chip
            label={`${items.length}/${maxComparisons}`}
            size="small"
            color={items.length >= maxComparisons ? 'error' : 'primary'}
          />
        </Box>
        <Typography variant="caption" color="text.secondary">
          最多支持 {maxComparisons} 只股票同时对比
        </Typography>
      </Box>

      {loading && items.length === 0 && (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
          <CircularProgress />
        </Box>
      )}

      {items.length === 0 && !loading && (
        <Alert severity="info">
          请添加股票进行对比分析
        </Alert>
      )}

      {items.length > 0 && (
        <>
          {/* 综合信号对比表 */}
          <TableContainer component={Paper} sx={{ mb: 2 }}>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell sx={{ fontWeight: 600 }}>指标</TableCell>
                  {items.map(item => (
                    <TableCell key={item.symbol} sx={{ fontWeight: 600 }}>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        <Typography variant="body2" sx={{ fontWeight: 600 }}>
                          {item.name}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {item.exchange}.{item.symbol}
                        </Typography>
                        <IconButton size="small" onClick={() => removeSymbol(item.symbol)}>
                          <Close fontSize="small" />
                        </IconButton>
                      </Box>
                    </TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {/* 综合信号 */}
                <TableRow>
                  <TableCell>综合信号</TableCell>
                  {items.map(item => (
                    <TableCell key={item.symbol}>
                      {item.graphSignal?.composite_signal ? (
                        <Chip
                          label={`${getSignalLabel(item.graphSignal.composite_signal.signal)} (${(item.graphSignal.composite_signal.score * 100).toFixed(0)}%)`}
                          size="small"
                          color={getSignalColor(item.graphSignal.composite_signal.signal) as any}
                        />
                      ) : (
                        <Typography variant="caption" color="text.secondary">--</Typography>
                      )}
                    </TableCell>
                  ))}
                </TableRow>

                {/* GNN 信号 */}
                <TableRow>
                  <TableCell>GNN 信号</TableCell>
                  {items.map(item => (
                    <TableCell key={item.symbol}>
                      {item.gnnSignal ? (
                        <GNNSignalBadge signal={item.gnnSignal.signal} score={item.gnnSignal.score} />
                      ) : (
                        <Typography variant="caption" color="text.secondary">--</Typography>
                      )}
                    </TableCell>
                  ))}
                </TableRow>

                {/* 事件情感 */}
                <TableRow>
                  <TableCell>事件情感</TableCell>
                  {items.map(item => (
                    <TableCell key={item.symbol}>
                      {item.graphSignal?.event_sentiment_signal ? (
                        <Chip
                          label={item.graphSignal.event_sentiment_signal.signal}
                          size="small"
                          color={item.graphSignal.event_sentiment_signal.signal === 'POSITIVE' ? 'success' : 'error'}
                        />
                      ) : (
                        <Typography variant="caption" color="text.secondary">--</Typography>
                      )}
                    </TableCell>
                  ))}
                </TableRow>

                {/* 行业信号 */}
                <TableRow>
                  <TableCell>行业信号</TableCell>
                  {items.map(item => (
                    <TableCell key={item.symbol}>
                      {item.graphSignal?.industry_signal ? (
                        <Chip
                          label={item.graphSignal.industry_signal.signal}
                          size="small"
                          color={item.graphSignal.industry_signal.signal === 'POSITIVE' ? 'success' : 'error'}
                        />
                      ) : (
                        <Typography variant="caption" color="text.secondary">--</Typography>
                      )}
                    </TableCell>
                  ))}
                </TableRow>

                {/* 宏观敏感度 */}
                <TableRow>
                  <TableCell>宏观敏感度</TableCell>
                  {items.map(item => (
                    <TableCell key={item.symbol}>
                      {item.graphSignal?.macro_sensitivity_signal ? (
                        <Chip
                          label={item.graphSignal.macro_sensitivity_signal.sensitivity}
                          size="small"
                          color="info"
                          variant="outlined"
                        />
                      ) : (
                        <Typography variant="caption" color="text.secondary">--</Typography>
                      )}
                    </TableCell>
                  ))}
                </TableRow>

                {/* 产业链传导 */}
                <TableRow>
                  <TableCell>产业链传导</TableCell>
                  {items.map(item => (
                    <TableCell key={item.symbol}>
                      {item.graphSignal?.chain_reaction_signal ? (
                        <Typography variant="caption">
                          {item.graphSignal.chain_reaction_signal.score >= 0.5 ? '强' : '弱'}
                          ({item.graphSignal.chain_reaction_signal.related_industries}行业)
                        </Typography>
                      ) : (
                        <Typography variant="caption" color="text.secondary">--</Typography>
                      )}
                    </TableCell>
                  ))}
                </TableRow>

                {/* 相关事件数 */}
                <TableRow>
                  <TableCell>相关事件</TableCell>
                  {items.map(item => (
                    <TableCell key={item.symbol}>
                      <Typography variant="caption">
                        {item.context?.events.length || 0} 个
                      </Typography>
                    </TableCell>
                  ))}
                </TableRow>

                {/* 所属概念数 */}
                <TableRow>
                  <TableCell>所属概念</TableCell>
                  {items.map(item => (
                    <TableCell key={item.symbol}>
                      <Typography variant="caption">
                        {item.context?.concepts.length || 0} 个
                      </Typography>
                    </TableCell>
                  ))}
                </TableRow>
              </TableBody>
            </Table>
          </TableContainer>

          {/* 详细信号卡片 */}
          <Grid container spacing={2}>
            {items.map(item => (
              <Grid size={{ xs: 12, md: 6 }} key={item.symbol}>
                <Card variant="outlined">
                  <CardContent>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
                      {item.name} - 信号详情
                    </Typography>

                    {item.graphSignal && (
                      <Box sx={{ mb: 1.5 }}>
                        <Typography variant="caption" color="text.secondary">证据:</Typography>
                        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mt: 0.5 }}>
                          {item.graphSignal.evidence.slice(0, 3).map((e, i) => (
                            <Chip
                              key={i}
                              label={`${e.type}: ${e.score.toFixed(2)}`}
                              size="small"
                              variant="outlined"
                            />
                          ))}
                        </Box>
                      </Box>
                    )}

                    {item.gnnSignal && (
                      <Box sx={{ mb: 1 }}>
                        <Typography variant="caption" color="text.secondary">概率分布:</Typography>
                        <Box sx={{ display: 'flex', gap: 1, mt: 0.5 }}>
                          <Chip
                            label={`BUY ${(item.gnnSignal.probabilities.BUY * 100).toFixed(0)}%`}
                            size="small"
                            color="success"
                            variant="outlined"
                          />
                          <Chip
                            label={`HOLD ${(item.gnnSignal.probabilities.HOLD * 100).toFixed(0)}%`}
                            size="small"
                            color="warning"
                            variant="outlined"
                          />
                          <Chip
                            label={`SELL ${(item.gnnSignal.probabilities.SELL * 100).toFixed(0)}%`}
                            size="small"
                            color="error"
                            variant="outlined"
                          />
                        </Box>
                      </Box>
                    )}

                    {item.context && item.context.industries.length > 0 && (
                      <Box>
                        <Typography variant="caption" color="text.secondary">所属行业:</Typography>
                        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mt: 0.5 }}>
                          {item.context.industries.slice(0, 3).map((ind, i) => (
                            <Chip
                              key={i}
                              label={ind.name}
                              size="small"
                              variant="outlined"
                            />
                          ))}
                        </Box>
                      </Box>
                    )}
                  </CardContent>
                </Card>
              </Grid>
            ))}
          </Grid>
        </>
      )}
    </Box>
  );
};
