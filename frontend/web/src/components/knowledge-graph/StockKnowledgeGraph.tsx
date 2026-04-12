/**
 * 个股图谱视图
 * 展示单只股票的完整知识图谱，包括行业、概念、事件、宏观因子等
 */
import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box,
  Typography,
  Alert,
  Chip,
  IconButton,
  Tooltip,
  ButtonGroup,
  Avatar,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  LinearProgress,
  Tabs,
  Tab,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import ForceGraph2D from 'react-force-graph-2d';
import {
  ZoomIn as ZoomInIcon,
  ZoomOut as ZoomOutIcon,
  FitScreen as FitScreenIcon,
  Refresh as RefreshIcon,
  ShowChart as ShowChartIcon,
  Event as EventIcon,
  Business as BusinessIcon,
  Assessment,
  FilterList as FilterListIcon,
} from '@mui/icons-material';

import { graphApi } from './api';
import type { GraphData, GraphNode, GraphLink, StockContext, GraphSignal, EventInfo, GraphFilter } from './types';
import { NODE_TYPE_CONFIG } from './types';
import { CausalVerificationPanel } from './CausalVerificationPanel';
import { GNNSignalIndicator } from './GNNSignalIndicator';
import { KGDecisionEvidence } from './KGDecisionEvidence';
import { FilterPanel } from './FilterPanel';
import { ResizableDivider } from './ResizableDivider';

const GraphContainer = styled(Box)(({ theme }) => ({
  flex: 1,
  position: 'relative',
  overflow: 'hidden',
  background: theme.palette.background.default,
}));

type DetailTab = 'signals' | 'events' | 'gnn' | 'causal' | 'evidence';

interface StockKnowledgeGraphProps {
  symbol: string;
  exchange: string;
  name: string;
  onNodeSelect?: (symbol: string) => void;
}

const StockKnowledgeGraph: React.FC<StockKnowledgeGraphProps> = ({
  symbol,
  exchange,
  name,
  onNodeSelect
}) => {
  const [graphData, setGraphData] = useState<GraphData>({ nodes: [], links: [] });
  const [context, setContext] = useState<StockContext | null>(null);
  const [signals, setSignals] = useState<GraphSignal | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [detailTab, setDetailTab] = useState<DetailTab>('signals');
  const [rightPanelWidth, setRightPanelWidth] = useState(320);
  const [filter, setFilter] = useState<GraphFilter>({ nodeTypes: [], relationshipTypes: [] });
  const [showFilters, setShowFilters] = useState(false);
  const fgRef = useRef<any>(null);

  const loadData = useCallback(async () => {
    if (!symbol) return;

    setLoading(true);
    setError(null);

    try {
      // 并行加载图谱上下文和信号
      const [contextData, signalsData] = await Promise.all([
        graphApi.getStockContext(symbol, 2, 30).catch(() => null),
        graphApi.getGraphSignals(symbol).catch(() => null)
      ]);

      setContext(contextData);
      setSignals(signalsData);

      // 从上下文构建图谱数据
      if (contextData) {
        const nodes: GraphNode[] = [];
        const links: GraphLink[] = [];

        // 中心股票节点
        nodes.push({
          id: symbol,
          label: 'STOCK',
          name: name,
          properties: { symbol, exchange, ...contextData.basic_info }
        });

        // 行业节点
        contextData.industries.forEach((ind) => {
          const indId = `industry_${ind.code}`;
          nodes.push({
            id: indId,
            label: 'INDUSTRY',
            name: ind.name,
            properties: { code: ind.code, level: ind.level }
          });
          links.push({
            source: symbol,
            target: indId,
            type: 'BELONGS_TO',
            properties: { level: ind.level }
          });
        });

        // 概念节点
        contextData.concepts.forEach((concept) => {
          const conceptId = `concept_${concept.code}`;
          nodes.push({
            id: conceptId,
            label: 'CONCEPT',
            name: concept.name,
            properties: { code: concept.code, source: concept.source }
          });
          links.push({
            source: symbol,
            target: conceptId,
            type: 'BELONGS_TO',
            properties: { source: concept.source }
          });
        });

        // 相关股票节点
        contextData.related_stocks.slice(0, 10).forEach((related) => {
          const relatedId = `stock_${related.symbol}`;
          nodes.push({
            id: relatedId,
            label: 'STOCK',
            name: related.name,
            properties: { symbol: related.symbol, shared_count: related.shared_count }
          });
          links.push({
            source: symbol,
            target: relatedId,
            type: 'RELATED_TO',
            properties: { shared_count: related.shared_count }
          });
        });

        // 事件节点
        contextData.events.slice(0, 8).forEach((event) => {
          const eventId = `event_${event.id}`;
          nodes.push({
            id: eventId,
            label: 'EVENT',
            name: event.title,
            properties: { type: event.type, publish_time: event.publish_time, sentiment_score: event.sentiment_score }
          });
          links.push({
            source: symbol,
            target: eventId,
            type: 'HAS_EVENT',
            properties: { sentiment: event.sentiment_score }
          });
        });

        // 宏观因子节点
        contextData.macro_factors.slice(0, 4).forEach((macro) => {
          const macroId = `macro_${macro.category}`;
          nodes.push({
            id: macroId,
            label: 'MACRO',
            name: `${macro.category}: ${macro.value}${macro.unit}`,
            properties: { category: macro.category, value: macro.value, unit: macro.unit }
          });
          links.push({
            source: symbol,
            target: macroId,
            type: 'AFFECTED_BY',
            properties: { value: macro.value }
          });
        });

        setGraphData({ nodes, links });
      }
    } catch (err: any) {
      setError(err.message || '加载失败');
    } finally {
      setLoading(false);
    }
  }, [symbol, name]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleNodeClick = (node: GraphNode) => {
    // 如果点击的是股票节点，触发选择
    if (node.label === 'STOCK' && node.properties?.symbol && node.properties.symbol !== symbol) {
      onNodeSelect?.(node.properties.symbol);
    }
  };

  const getSignalBadge = () => {
    if (!signals) return null;

    const composite = signals.composite_signal;
    const color = composite.signal === 'BUY' ? 'success' :
                  composite.signal === 'SELL' ? 'error' : 'warning';
    const label = composite.signal === 'BUY' ? '买入' :
                  composite.signal === 'SELL' ? '卖出' : '持有';

    return (
      <Chip
        label={`${label} (${(composite.score * 100).toFixed(0)}%)`}
        color={color as any}
        size="small"
        sx={{ fontWeight: 600 }}
      />
    );
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* 顶部信息栏 */}
      <Box
        sx={{
          px: 2,
          py: 1.5,
          borderBottom: 1,
          borderColor: 'divider',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'background.paper',
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <Avatar sx={{ width: 32, height: 32, bgcolor: 'primary.main' }}>
              <ShowChartIcon fontSize="small" />
            </Avatar>
            <Box>
              <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                {name}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {exchange}.{symbol}
              </Typography>
            </Box>
          </Box>
          {getSignalBadge()}
        </Box>

        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Tooltip title="筛选">
            <IconButton size="small" onClick={() => setShowFilters(!showFilters)} color={showFilters ? 'primary' : 'default'}>
              <FilterListIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="刷新">
            <IconButton size="small" onClick={loadData}>
              <RefreshIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Box>
      </Box>

      {loading && <LinearProgress />}

      {/* 筛选面板 */}
      {showFilters && (
        <Box sx={{ px: 2, py: 1, borderBottom: 1, borderColor: 'divider', bgcolor: 'background.paper' }}>
          <FilterPanel
            value={filter}
            onChange={setFilter}
            availableNodeTypes={['STOCK', 'INDUSTRY', 'CONCEPT', 'EVENT', 'MACRO']}
            availableRelTypes={['BELONGS_TO', 'RELATED_TO', 'HAS_EVENT', 'AFFECTED_BY']}
          />
        </Box>
      )}

      {/* 主体：左右分栏 */}
      <Box sx={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* 左侧：图谱可视化 */}
        <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
          <GraphContainer>
            {error && (
              <Box sx={{ p: 2 }}>
                <Alert severity="error">{error}</Alert>
              </Box>
            )}

            {!loading && !error && graphData.nodes.length === 0 && (
              <Box sx={{ p: 4, textAlign: 'center' }}>
                <Typography color="text.secondary">
                  暂无图谱数据
                </Typography>
              </Box>
            )}

            {!loading && !error && graphData.nodes.length > 0 && (
              <ForceGraph2D
                ref={fgRef}
                graphData={graphData}
                nodeLabel="name"
                nodeColor={(node: any) => NODE_TYPE_CONFIG[node.label]?.color || '#999'}
                nodeRelSize={3}
                nodeCanvasObject={(node: any, ctx: any) => {
                  const config = NODE_TYPE_CONFIG[node.label] || { color: '#999', size: 3 };
                  const isCenter = node.id === symbol;
                  const size = isCenter ? config.size * 1.5 : config.size;
                  const dim = size * 8;
                  const canvas = document.createElement('canvas');
                  canvas.width = dim;
                  canvas.height = dim;
                  const c = canvas.getContext('2d');
                  if (c) {
                    c.beginPath();
                    c.arc(dim / 2, dim / 2, size * 3, 0, 2 * Math.PI);
                    c.fillStyle = config.color;
                    c.fill();
                    if (isCenter) {
                      c.strokeStyle = '#fff';
                      c.lineWidth = 2;
                      c.stroke();
                    }
                    c.fillStyle = '#fff';
                    c.font = `bold ${size * 2}px Arial`;
                    c.textAlign = 'center';
                    c.textBaseline = 'middle';
                    c.fillText(node.name.substring(0, 2), dim / 2, dim / 2);
                  }
                  ctx.drawImage(canvas, node.x - dim / 2, node.y - dim / 2, dim, dim);
                }}
                nodeCanvasObjectMode={() => 'after'}
                linkColor={(link: any) => {
                  switch (link.type) {
                    case 'BELONGS_TO': return '#3B82F6';
                    case 'RELATED_TO': return '#10B981';
                    case 'HAS_EVENT': return '#F97316';
                    case 'AFFECTED_BY': return '#EF4444';
                    default: return '#ccc';
                  }
                }}
                linkWidth={1.5}
                linkDirectionalArrowLength={3}
                onNodeClick={handleNodeClick}
                cooldownTicks={100}
                d3AlphaDecay={0.02}
                warmupTicks={50}
              />
            )}

            {/* 缩放控制 */}
            <Box sx={{ position: 'absolute', bottom: 16, right: 16, display: 'flex', flexDirection: 'column', gap: 0.5 }}>
              <ButtonGroup orientation="vertical" size="small">
                <IconButton size="small" onClick={() => { const z = fgRef.current?.zoom(); if (z) fgRef.current?.zoom(z * 1.2); }}>
                  <ZoomInIcon fontSize="small" />
                </IconButton>
                <IconButton size="small" onClick={() => { const z = fgRef.current?.zoom(); if (z) fgRef.current?.zoom(z * 0.8); }}>
                  <ZoomOutIcon fontSize="small" />
                </IconButton>
                <IconButton size="small" onClick={() => fgRef.current?.centerAt(null)}>
                  <FitScreenIcon fontSize="small" />
                </IconButton>
              </ButtonGroup>
            </Box>

            {/* 节点统计 */}
            <Box sx={{ position: 'absolute', bottom: 16, left: 16, px: 1, py: 0.5, bgcolor: 'rgba(0,0,0,0.6)', borderRadius: 1 }}>
              <Typography variant="caption" sx={{ color: 'white' }}>
                节点: {graphData.nodes.length} | 边: {graphData.links.length}
              </Typography>
            </Box>
          </GraphContainer>
        </Box>

        {/* 右侧：详情面板 */}
        <Box
          sx={{
            width: rightPanelWidth,
            flexShrink: 0,
            borderLeft: 1,
            borderColor: 'divider',
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden',
            background: 'background.paper',
          }}
        >
          {/* Tab 切换 */}
          <Tabs
            value={detailTab}
            onChange={(_, v) => setDetailTab(v)}
            variant="scrollable"
            scrollButtons="auto"
            sx={{ borderBottom: 1, borderColor: 'divider' }}
          >
            <Tab label="信号" value="signals" sx={{ minHeight: 32, fontSize: '12px' }} />
            <Tab label="GNN" value="gnn" sx={{ minHeight: 32, fontSize: '12px' }} />
            <Tab label="因果" value="causal" sx={{ minHeight: 32, fontSize: '12px' }} />
            <Tab label="证据" value="evidence" sx={{ minHeight: 32, fontSize: '12px' }} />
            <Tab label="事件" value="events" sx={{ minHeight: 32, fontSize: '12px' }} />
          </Tabs>

          {/* 可拖拽分隔栏 */}
          <ResizableDivider
            initialWidth={rightPanelWidth}
            onWidthChange={setRightPanelWidth}
            minWidth={280}
            maxWidth={560}
            totalWidth={800}
          />

          {/* 信号面板 */}
          {detailTab === 'signals' && (
              <Box sx={{ flex: 1, overflow: 'auto' }}>
                {signals && (
                  <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
                    <Typography variant="subtitle2" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                      <ShowChartIcon fontSize="small" /> 图谱信号
                    </Typography>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Typography variant="caption" color="text.secondary">综合信号</Typography>
                        {getSignalBadge()}
                      </Box>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Typography variant="caption" color="text.secondary">事件情绪</Typography>
                        <Chip
                          label={signals.event_sentiment_signal.signal}
                          color={signals.event_sentiment_signal.signal === 'POSITIVE' ? 'success' : 'error'}
                          size="small"
                          sx={{ height: 20, fontSize: 10 }}
                        />
                      </Box>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Typography variant="caption" color="text.secondary">行业信号</Typography>
                        <Chip
                          label={signals.industry_signal.signal}
                          color={signals.industry_signal.signal === 'POSITIVE' ? 'success' : 'error'}
                          size="small"
                          sx={{ height: 20, fontSize: 10 }}
                        />
                      </Box>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <Typography variant="caption" color="text.secondary">宏观敏感度</Typography>
                        <Chip
                          label={signals.macro_sensitivity_signal.sensitivity}
                          color="info"
                          size="small"
                          sx={{ height: 20, fontSize: 10 }}
                        />
                      </Box>
                    </Box>
                  </Box>
                )}

                {/* 所属概念 */}
                {context && context.concepts.length > 0 && (
                  <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
                    <Typography variant="subtitle2" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                      <BusinessIcon fontSize="small" /> 所属概念
                    </Typography>
                    <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                      {context.concepts.slice(0, 8).map((c, i) => (
                        <Chip key={i} label={c.name} size="small" variant="outlined" />
                      ))}
                    </Box>
                  </Box>
                )}

                {/* 宏观因子 */}
                {context && context.macro_factors.length > 0 && (
                  <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
                    <Typography variant="subtitle2" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                      <Assessment fontSize="small" /> 宏观因子
                    </Typography>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
                      {context.macro_factors.slice(0, 4).map((m, i) => (
                        <Box key={i} sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <Typography variant="caption" color="text.secondary">{m.category}</Typography>
                          <Typography variant="caption" sx={{ fontWeight: 600 }}>{m.value}{m.unit}</Typography>
                        </Box>
                      ))}
                    </Box>
                  </Box>
                )}

                {/* 相关事件 */}
                {context && context.events.length > 0 && (
                  <Box>
                    <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
                      <Typography variant="subtitle2" sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        <EventIcon fontSize="small" /> 相关事件
                      </Typography>
                    </Box>
                    <List disablePadding>
                      {context.events.slice(0, 6).map((event: EventInfo, i) => (
                        <ListItem key={i} alignItems="flex-start" sx={{ py: 1, px: 2 }}>
                          <ListItemAvatar sx={{ minWidth: 36 }}>
                            <Avatar sx={{ width: 28, height: 28, bgcolor: event.sentiment_score && event.sentiment_score > 0 ? 'success.main' : 'error.main' }}>
                              <EventIcon fontSize="small" />
                            </Avatar>
                          </ListItemAvatar>
                          <ListItemText
                            primary={
                              <Typography variant="body2" noWrap>
                                {event.title}
                              </Typography>
                            }
                            secondary={
                              <Typography variant="caption" color="text.secondary">
                                {event.publish_time?.slice(0, 10)}
                                {event.sentiment_score !== undefined && (
                                  <Box component="span" sx={{ ml: 1 }}>
                                    情绪: {(event.sentiment_score * 100).toFixed(0)}%
                                  </Box>
                                )}
                              </Typography>
                            }
                          />
                        </ListItem>
                      ))}
                    </List>
                  </Box>
                )}
              </Box>
            )}

            {/* GNN 信号面板 */}
            {detailTab === 'gnn' && (
              <Box sx={{ flex: 1, overflow: 'auto' }}>
                <GNNSignalIndicator symbol={symbol} />
              </Box>
            )}

            {/* 因果验证面板 */}
            {detailTab === 'causal' && (
              <Box sx={{ flex: 1, overflow: 'auto' }}>
                <CausalVerificationPanel symbol={symbol} />
              </Box>
            )}

            {/* 决策证据面板 */}
            {detailTab === 'evidence' && (
              <Box sx={{ flex: 1, overflow: 'auto' }}>
                <KGDecisionEvidence
                  symbol={symbol}
                />
              </Box>
            )}

            {/* 事件面板 */}
            {detailTab === 'events' && context && context.events.length > 0 && (
              <Box sx={{ flex: 1, overflow: 'auto' }}>
                <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
                  <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                    全部事件 ({context.events.length})
                  </Typography>
                </Box>
                <List disablePadding>
                  {context.events.map((event: EventInfo, i) => (
                    <ListItem key={i} alignItems="flex-start" sx={{ py: 1, px: 2, borderBottom: i < context.events.length - 1 ? 1 : 0, borderColor: 'divider' }}>
                      <ListItemAvatar sx={{ minWidth: 36 }}>
                        <Avatar sx={{ width: 28, height: 28, bgcolor: event.sentiment_score && event.sentiment_score > 0 ? 'success.main' : 'error.main' }}>
                          <EventIcon fontSize="small" />
                        </Avatar>
                      </ListItemAvatar>
                      <ListItemText
                        primary={event.title}
                        secondary={
                          <>
                            <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                              {event.publish_time}
                            </Typography>
                            {event.sentiment_score !== undefined && (
                              <Chip
                                label={`情绪: ${(event.sentiment_score * 100).toFixed(0)}%`}
                                size="small"
                                color={event.sentiment_score > 0 ? 'success' : 'error'}
                                sx={{ mt: 0.5, height: 18, fontSize: 10 }}
                              />
                            )}
                          </>
                        }
                      />
                    </ListItem>
                  ))}
                </List>
              </Box>
            )}
          </Box>
        </Box>
      </Box>
  );
};

export default StockKnowledgeGraph;
