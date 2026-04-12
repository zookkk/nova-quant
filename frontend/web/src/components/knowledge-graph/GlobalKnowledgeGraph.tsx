/**
 * 全局图谱视图
 * 展示全市场知识图谱，支持PageRank、社区检测等图分析功能
 */
import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box,
  Typography,
  Alert,
  IconButton,
  Tooltip,
  ButtonGroup,
  ToggleButton,
  ToggleButtonGroup,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Avatar,
  LinearProgress,
  Tab,
  Tabs,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import ForceGraph2D from 'react-force-graph-2d';
import {
  ZoomIn as ZoomInIcon,
  ZoomOut as ZoomOutIcon,
  FitScreen as FitScreenIcon,
  Refresh as RefreshIcon,
  ShowChart as ShowChartIcon,
  AccountTree as AccountTreeIcon,
  NetworkCheck as NetworkCheckIcon,
  TrendingUp as TrendingUpIcon,
  FilterList as FilterListIcon,
  Search as SearchIcon,
} from '@mui/icons-material';

import { graphApi } from './api';
import type { GraphData, GraphNode, GraphLink, PageRankResult, CommunityResult, GraphFilter } from './types';
import { NODE_TYPE_CONFIG } from './types';
import { FilterPanel } from './FilterPanel';
import { GraphRAGSearch } from './GraphRAGSearch';
import { StreamingUpdates } from './StreamingUpdates';
import { ResizableDivider } from './ResizableDivider';

const GraphContainer = styled(Box)(({ theme }) => ({
  flex: 1,
  position: 'relative',
  overflow: 'hidden',
  background: theme.palette.background.default,
}));

type ViewMode = 'force' | 'pagerank' | 'community';
type TabValue = 'graph' | 'pagerank' | 'communities' | 'streaming';

interface GlobalKnowledgeGraphProps {
  onStockSelect?: (symbol: string) => void;
}

const GlobalKnowledgeGraph: React.FC<GlobalKnowledgeGraphProps> = ({
  onStockSelect
}) => {
  const [graphData, setGraphData] = useState<GraphData>({ nodes: [], links: [] });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<ViewMode>('force');
  const [tabValue, setTabValue] = useState<TabValue>('graph');
  const [pageRank, setPageRank] = useState<PageRankResult | null>(null);
  const [communities, setCommunities] = useState<CommunityResult | null>(null);
  const [communityColorMap, setCommunityColorMap] = useState<Record<string, string>>({});
  const [filter, setFilter] = useState<GraphFilter>({ nodeTypes: [], relationshipTypes: [] });
  const [showFilters, setShowFilters] = useState(false);
  const [showRAGSearch, setShowRAGSearch] = useState(false);
  const [rightPanelWidth, setRightPanelWidth] = useState(320);
  const fgRef = useRef<any>(null);

  const communityColors = [
    '#EF4444', '#3B82F6', '#10B981', '#F59E0B', '#8B5CF6',
    '#EC4899', '#06B6D4', '#84CC16', '#F97316', '#6366F1'
  ];

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      // 加载图谱数据（从热门股票和行业构建）
      const [stocksRes, industriesRes] = await Promise.all([
        graphApi.getPopularStocks(50),
        graphApi.getPopularIndustries(10)
      ]);

      const nodes: GraphNode[] = [];
      const links: GraphLink[] = [];

      // 行业节点
      industriesRes.forEach((ind: any) => {
        nodes.push({
          id: ind.id,
          label: 'INDUSTRY',
          name: ind.name,
          properties: { code: ind.id }
        });
      });

      // 股票节点
      stocksRes.forEach((stock: any) => {
        nodes.push({
          id: stock.symbol,
          label: 'STOCK',
          name: stock.name,
          properties: { symbol: stock.symbol, exchange: stock.exchange }
        });

        // 关联到行业（模拟）
        if (industriesRes.length > 0) {
          const industryIdx = Math.floor(Math.random() * industriesRes.length);
          links.push({
            source: stock.symbol,
            target: industriesRes[industryIdx].id,
            type: 'BELONGS_TO'
          });
        }

        // 随机关联其他股票
        const numRelations = Math.floor(Math.random() * 3);
        for (let i = 0; i < numRelations; i++) {
          const targetIdx = Math.floor(Math.random() * stocksRes.length);
          const targetSymbol = stocksRes[targetIdx]?.symbol || stocksRes[targetIdx]?.id;
          if (targetSymbol && targetSymbol !== stock.symbol) {
            links.push({
              source: stock.symbol,
              target: targetSymbol,
              type: 'RELATED_TO'
            });
          }
        }
      });

      setGraphData({ nodes, links });

      // 加载PageRank
      try {
        const prData = await graphApi.getPageRank();
        setPageRank(prData);
      } catch (e) {
        console.warn('PageRank 加载失败');
      }

      // 加载社区检测
      try {
        const commData = await graphApi.getCommunityDetection();
        setCommunities(commData);

        // 构建社区颜色映射
        const colorMap: Record<string, string> = {};
        commData.communities.forEach((comm, i) => {
          colorMap[comm.community] = communityColors[i % communityColors.length];
        });
        setCommunityColorMap(colorMap);
      } catch (e) {
        console.warn('社区检测 加载失败');
      }

    } catch (err: any) {
      setError(err.message || '加载失败');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleNodeClick = (node: GraphNode) => {
    if (node.label === 'STOCK' && node.properties?.symbol) {
      onStockSelect?.(node.properties.symbol);
    }
  };

  const getNodeColor = useCallback((node: any) => {
    if (viewMode === 'pagerank' && pageRank) {
      const nodePR = pageRank.top_nodes.find(n => n.symbol === node.id);
      if (nodePR) {
        const normalized = Math.min(nodePR.pagerank * 10, 1);
        const r = Math.floor(239 * normalized);
        const g = Math.floor(68 * (1 - normalized));
        const b = Math.floor(68 * (1 - normalized));
        return `rgb(${r},${g},${b})`;
      }
    }

    if (viewMode === 'community' && node.properties?.community) {
      return communityColorMap[node.properties.community] || NODE_TYPE_CONFIG[node.label]?.color;
    }

    return NODE_TYPE_CONFIG[node.label]?.color || '#999';
  }, [viewMode, pageRank, communityColorMap]);

  const getNodeSize = useCallback((node: any) => {
    const baseSize = NODE_TYPE_CONFIG[node.label]?.size || 3;
    if (viewMode === 'pagerank' && pageRank) {
      const nodePR = pageRank.top_nodes.find(n => n.symbol === node.id);
      if (nodePR) {
        return baseSize * (1 + nodePR.pagerank * 5);
      }
    }
    return baseSize;
  }, [viewMode, pageRank]);

  const handleTabChange = (_event: React.SyntheticEvent, newValue: TabValue) => {
    setTabValue(newValue);
    if (newValue === 'pagerank') setViewMode('pagerank');
    else if (newValue === 'communities') setViewMode('community');
    else setViewMode('force');
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* 顶部栏 */}
      <Box
        sx={{
          px: 2,
          py: 1,
          borderBottom: 1,
          borderColor: 'divider',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'background.paper',
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <NetworkCheckIcon color="primary" />
          <Typography variant="h6" sx={{ fontWeight: 600 }}>
            全局知识图谱
          </Typography>
        </Box>

        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <Tooltip title="筛选">
            <IconButton size="small" onClick={() => setShowFilters(!showFilters)} color={showFilters ? 'primary' : 'default'}>
              <FilterListIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="语义搜索">
            <IconButton size="small" onClick={() => setShowRAGSearch(!showRAGSearch)} color={showRAGSearch ? 'primary' : 'default'}>
              <SearchIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="刷新">
            <IconButton size="small" onClick={loadData}>
              <RefreshIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Box>
      </Box>

      {/* Tab 切换 */}
      <Tabs
        value={tabValue}
        onChange={handleTabChange}
        sx={{ borderBottom: 1, borderColor: 'divider', bgcolor: 'background.paper' }}
      >
        <Tab label="图谱视图" value="graph" icon={<ShowChartIcon />} iconPosition="start" />
        <Tab label="PageRank" value="pagerank" icon={<TrendingUpIcon />} iconPosition="start" />
        <Tab label={`社区 (${communities?.communities.length || 0})`} value="communities" icon={<AccountTreeIcon />} iconPosition="start" />
      </Tabs>

      {loading && <LinearProgress />}

      {/* 筛选面板 */}
      {showFilters && (
        <Box sx={{ px: 2, py: 1, borderBottom: 1, borderColor: 'divider', bgcolor: 'background.paper' }}>
          <FilterPanel
            value={filter}
            onChange={setFilter}
            availableNodeTypes={['STOCK', 'INDUSTRY', 'CONCEPT', 'INDEX']}
            availableRelTypes={['BELONGS_TO', 'RELATED_TO']}
          />
        </Box>
      )}

      {/* 语义搜索面板 */}
      {showRAGSearch && (
        <Box sx={{ px: 2, py: 1, borderBottom: 1, borderColor: 'divider', bgcolor: 'background.paper' }}>
          <GraphRAGSearch />
        </Box>
      )}

      {/* 主体 */}
      <Box sx={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* 图谱区域 */}
        <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
          <GraphContainer>
            {error && (
              <Box sx={{ p: 2 }}>
                <Alert severity="error">{error}</Alert>
              </Box>
            )}

            {!loading && !error && graphData.nodes.length === 0 && (
              <Box sx={{ p: 4, textAlign: 'center' }}>
                <Typography color="text.secondary">暂无数据</Typography>
              </Box>
            )}

            {!loading && !error && graphData.nodes.length > 0 && (
              <ForceGraph2D
                ref={fgRef}
                graphData={graphData}
                nodeLabel="name"
                nodeColor={getNodeColor}
                nodeRelSize={3}
                nodeCanvasObject={(node: any, ctx: any) => {
                  const size = getNodeSize(node);
                  const color = getNodeColor(node);
                  const dim = size * 8;
                  const canvas = document.createElement('canvas');
                  canvas.width = dim;
                  canvas.height = dim;
                  const c = canvas.getContext('2d');
                  if (c) {
                    c.beginPath();
                    c.arc(dim / 2, dim / 2, size * 3, 0, 2 * Math.PI);
                    c.fillStyle = color;
                    c.fill();
                    c.fillStyle = '#fff';
                    c.font = `bold ${size * 2}px Arial`;
                    c.textAlign = 'center';
                    c.textBaseline = 'middle';
                    c.fillText(node.name.substring(0, 2), dim / 2, dim / 2);
                  }
                  ctx.drawImage(canvas, node.x - dim / 2, node.y - dim / 2, dim, dim);
                }}
                nodeCanvasObjectMode={() => 'after'}
                linkColor="#ccc"
                linkWidth={1}
                linkDirectionalArrowLength={3}
                onNodeClick={handleNodeClick}
                cooldownTicks={100}
                d3AlphaDecay={0.02}
                warmupTicks={50}
              />
            )}

            {/* 视图模式切换 */}
            <Box sx={{ position: 'absolute', top: 16, left: 16 }}>
              <ToggleButtonGroup
                value={viewMode}
                exclusive
                onChange={(_e, v) => v && setViewMode(v)}
                size="small"
                color="primary"
              >
                <ToggleButton value="force" size="small">力导向</ToggleButton>
                <ToggleButton value="pagerank" size="small">PageRank</ToggleButton>
                <ToggleButton value="community" size="small">社区</ToggleButton>
              </ToggleButtonGroup>
            </Box>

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

            {/* 统计信息 */}
            <Box sx={{ position: 'absolute', bottom: 16, left: 16, px: 1, py: 0.5, bgcolor: 'rgba(0,0,0,0.6)', borderRadius: 1 }}>
              <Typography variant="caption" sx={{ color: 'white' }}>
                节点: {graphData.nodes.length} | 边: {graphData.links.length}
              </Typography>
            </Box>
          </GraphContainer>
        </Box>

        {/* 右侧面板 */}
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
            value={tabValue}
            onChange={(_, v) => setTabValue(v)}
            variant="scrollable"
            scrollButtons="auto"
            sx={{ borderBottom: 1, borderColor: 'divider' }}
          >
            <Tab label="图统计" value="graph" sx={{ minHeight: 32, fontSize: '12px' }} />
            <Tab label="PageRank" value="pagerank" sx={{ minHeight: 32, fontSize: '12px' }} />
            <Tab label="社区" value="communities" sx={{ minHeight: 32, fontSize: '12px' }} />
            <Tab label="流式" value="streaming" sx={{ minHeight: 32, fontSize: '12px' }} />
          </Tabs>

          {/* 可拖拽分隔栏 */}
          <ResizableDivider
            initialWidth={rightPanelWidth}
            onWidthChange={setRightPanelWidth}
            minWidth={280}
            maxWidth={560}
            totalWidth={800}
          />

          {/* PageRank 列表 */}
          {tabValue === 'pagerank' && pageRank && (
              <Box sx={{ flex: 1, overflow: 'auto' }}>
                <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
                  <Typography variant="subtitle2" sx={{ display: 'flex', alignItems: 'center', gap: 0.5, fontWeight: 600 }}>
                    <TrendingUpIcon fontSize="small" /> PageRank 中心性
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    共 {pageRank.num_nodes} 个节点
                  </Typography>
                </Box>
                <List disablePadding>
                  {pageRank.top_nodes.slice(0, 20).map((node, i) => (
                    <ListItem key={node.symbol} sx={{ py: 0.5, px: 2 }}>
                      <ListItemIcon sx={{ minWidth: 32 }}>
                        <Typography variant="body2" sx={{ fontWeight: 600 }} color="text.secondary">
                          {i + 1}
                        </Typography>
                      </ListItemIcon>
                      <ListItemText
                        primary={
                          <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                            <Typography variant="body2" sx={{ fontWeight: 500 }}>
                              {node.name}
                            </Typography>
                            <Typography variant="caption" color="text.secondary" sx={{ fontFamily: 'monospace' }}>
                              {node.pagerank.toFixed(4)}
                            </Typography>
                          </Box>
                        }
                        secondary={
                          <Typography variant="caption" color="text.secondary">
                            {node.symbol}
                          </Typography>
                        }
                      />
                    </ListItem>
                  ))}
                </List>
              </Box>
            )}

            {/* 社区检测列表 */}
            {tabValue === 'communities' && communities && (
              <Box sx={{ flex: 1, overflow: 'auto' }}>
                <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
                  <Typography variant="subtitle2" sx={{ display: 'flex', alignItems: 'center', gap: 0.5, fontWeight: 600 }}>
                    <AccountTreeIcon fontSize="small" /> 社区检测
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    共 {communities.num_communities} 个社区
                  </Typography>
                </Box>
                <List disablePadding>
                  {communities.communities.slice(0, 15).map((comm, i) => (
                    <ListItem key={comm.community} sx={{ py: 0.5, px: 2 }}>
                      <ListItemIcon sx={{ minWidth: 32 }}>
                        <Avatar
                          sx={{
                            width: 16,
                            height: 16,
                            bgcolor: communityColorMap[comm.community] || 'grey.500',
                          }}
                        />
                      </ListItemIcon>
                      <ListItemText
                        primary={
                          <Typography variant="body2" sx={{ fontWeight: 500 }}>
                            社区 {i + 1}
                          </Typography>
                        }
                        secondary={
                          <Typography variant="caption" color="text.secondary">
                            {comm.size} 个成员
                          </Typography>
                        }
                      />
                    </ListItem>
                  ))}
                </List>
              </Box>
            )}

            {/* 图统计 */}
            {tabValue === 'graph' && (
              <Box sx={{ flex: 1, overflow: 'auto' }}>
                <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
                  <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                    图谱信息
                  </Typography>
                </Box>
                <List disablePadding>
                  <ListItem sx={{ py: 1, px: 2 }}>
                    <ListItemText
                      primary="节点数量"
                      secondary={graphData.nodes.length.toString()}
                    />
                  </ListItem>
                  <ListItem sx={{ py: 1, px: 2 }}>
                    <ListItemText
                      primary="边数量"
                      secondary={graphData.links.length.toString()}
                    />
                  </ListItem>
                  <ListItem sx={{ py: 1, px: 2 }}>
                    <ListItemText
                      primary="股票节点"
                      secondary={graphData.nodes.filter(n => n.label === 'STOCK').length.toString()}
                    />
                  </ListItem>
                  <ListItem sx={{ py: 1, px: 2 }}>
                    <ListItemText
                      primary="行业节点"
                      secondary={graphData.nodes.filter(n => n.label === 'INDUSTRY').length.toString()}
                    />
                  </ListItem>
                </List>
              </Box>
            )}

            {/* 流式更新 */}
            {tabValue === 'streaming' && (
              <Box sx={{ flex: 1, overflow: 'auto' }}>
                <StreamingUpdates />
              </Box>
            )}
          </Box>
        </Box>
      </Box>
  );
};

export default GlobalKnowledgeGraph;
