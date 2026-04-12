/**
 * 知识图谱卡片组件
 * 在 Bento Grid 中展示知识图谱可视化
 */
import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  Box,
  IconButton,
  InputBase,
  Chip,
  MenuItem,
  ListItemText,
  Typography,
  CircularProgress,
  Alert,
  FormControl,
  Select,
  OutlinedInput,
  Checkbox,
  Tooltip,
  ButtonGroup
} from '@mui/material';
import { styled } from '@mui/material/styles';
import ForceGraph2D from 'react-force-graph-2d';
import {
  Fullscreen as FullscreenIcon,
  FullscreenExit as FullscreenExitIcon,
  Search as SearchIcon,
  Refresh as RefreshIcon,
  ZoomIn as ZoomInIcon,
  ZoomOut as ZoomOutIcon,
  FitScreen as FitScreenIcon
} from '@mui/icons-material';

import { graphApi, transformGraphData } from './api';
import type { GraphData, GraphNode, GraphLink, WatchlistItem } from './types';
import { NODE_TYPE_CONFIG, NODE_TYPE_LABELS } from './types';
import GraphLegend from './GraphLegend';
import NodeDetailPanel from './NodeDetailPanel';
import EmptyState from './EmptyState';

const SearchInput = styled(InputBase)(({ theme }) => ({
  flex: 1,
  marginLeft: theme.spacing(1),
  '& input': {
    fontSize: '0.875rem',
    padding: theme.spacing(0.5, 1),
    borderRadius: theme.spacing(1),
    border: '1px solid',
    borderColor: theme.palette.divider,
    '&:focus': {
      borderColor: theme.palette.primary.main,
      outline: 'none'
    }
  }
}));

interface KnowledgeGraphCardProps {
  title?: string;
  initialSymbol?: string;
  onNodeClick?: (node: GraphNode) => void;
  watchlist?: WatchlistItem[];
}

const KnowledgeGraphCard: React.FC<KnowledgeGraphCardProps> = ({
  title = 'Knowledge Graph',
  initialSymbol,
  onNodeClick,
  watchlist = []
}) => {
  const [graphData, setGraphData] = useState<GraphData>({ nodes: [], links: [] });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fullscreen, setFullscreen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [filterNodeTypes, setFilterNodeTypes] = useState<string[]>([]);
  const fgRef = useRef<any>(null);

  const filterTypes = Object.keys(NODE_TYPE_CONFIG);

  // 加载初始数据
  const loadData = useCallback(async (symbol?: string) => {
    setLoading(true);
    setError(null);

    try {
      if (symbol) {
        // 查询特定股票的邻居
        const result = await graphApi.getNeighbors({
          label: 'STOCK',
          id_value: symbol,
          hops: 2,
          node_types: filterNodeTypes.length > 0 ? filterNodeTypes : undefined
        });
        setGraphData(transformGraphData(result));
      } else {
        // 加载默认数据（前50个节点）
        const [stocksRes, industriesRes] = await Promise.all([
          graphApi.listNodes('STOCK', 0, 30),
          graphApi.listNodes('INDUSTRY', 0, 20)
        ]);

        const nodes: any[] = [...(stocksRes.data || []), ...(industriesRes.data || [])];
        const links: any[] = [];

        // 简单的关联
        nodes.forEach((node: any) => {
          if (node.industry) {
            links.push({
              source: node.symbol || node.id,
              target: node.industry,
              type: 'BELONGS_TO'
            });
          }
        });

        setGraphData({ nodes, links });
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || '加载失败');
    } finally {
      setLoading(false);
    }
  }, [filterNodeTypes]);

  useEffect(() => {
    if (initialSymbol) {
      loadData(initialSymbol);
    }
  }, [initialSymbol, loadData]);

  // 节点点击
  const handleNodeClick = (node: GraphNode) => {
    setSelectedNode(node);
    onNodeClick?.(node);
  };

  // 节点高亮
  const highlightNodes = new Set(selectedNode ? [selectedNode.id] : []);
  const highlightLinks = new Set<string>();

  graphData.links.forEach((link: GraphLink) => {
    if (
      highlightNodes.has(link.source as string) ||
      highlightNodes.has(link.target as string)
    ) {
      highlightLinks.add(`${link.source}-${link.target}`);
    }
  });

  // 过滤数据
  const filteredData: GraphData = {
    nodes: filterNodeTypes.length > 0
      ? graphData.nodes.filter(n => filterNodeTypes.includes(n.label))
      : graphData.nodes,
    links: graphData.links
  };


  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* 顶部标题栏 - 横跨整个组件 */}
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          px: 2,
          py: 1.5,
          borderBottom: '1px solid',
          borderColor: 'divider',
          background: 'rgba(255, 255, 255, 0.8)',
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 600 }}>
          {title}
        </Typography>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <Tooltip title="搜索">
            <IconButton size="small" onClick={() => document.getElementById('graph-search')?.focus()}>
              <SearchIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title={fullscreen ? '退出全屏' : '全屏'}>
            <IconButton size="small" onClick={() => setFullscreen(!fullscreen)}>
              {fullscreen ? <FullscreenExitIcon fontSize="small" /> : <FullscreenIcon fontSize="small" />}
            </IconButton>
          </Tooltip>
        </Box>
      </Box>

      {/* 主体内容：左右分栏 */}
      <Box sx={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* 左侧股票选择面板 */}
        <Box
          sx={{
            width: 280,
            flexShrink: 0,
            borderRight: '1px solid',
            borderColor: 'divider',
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden',
            background: 'rgba(255, 255, 255, 0.5)',
          }}
        >
          {/* 左侧搜索栏 */}
          <Box sx={{ p: 2, borderBottom: '1px solid', borderColor: 'divider' }}>
            <SearchInput
              id="graph-search"
              placeholder="搜索股票、行业、概念..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </Box>

          <Box sx={{ flex: 1, overflow: 'auto' }}>
            <EmptyState
              watchlist={watchlist}
              searchQuery={searchQuery}
              onSymbolSelect={(symbol, exchange, name) => {
                loadData(symbol);
                if (onNodeClick) {
                  onNodeClick({
                    id: symbol,
                    label: 'STOCK',
                    name,
                    properties: { symbol, exchange }
                  });
                }
              }}
            />
          </Box>
        </Box>

        {/* 右侧图谱可视化区域 */}
        <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          {/* 工具栏 */}
          <Box sx={{ px: 2, py: 1, display: 'flex', alignItems: 'center', gap: 1, borderBottom: '1px solid', borderColor: 'divider', background: 'rgba(255, 255, 255, 0.6)' }}>
            <FormControl size="small" sx={{ minWidth: 120 }}>
              <Select
                multiple
                value={filterNodeTypes}
                onChange={(e) => setFilterNodeTypes(e.target.value as string[])}
                input={<OutlinedInput size="small" />}
                renderValue={(selected) => (
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                    {selected.map(value => (
                      <Chip key={value} label={NODE_TYPE_LABELS[value]} size="small" />
                    ))}
                  </Box>
                )}
              >
                {filterTypes.map(type => (
                  <MenuItem key={type} value={type}>
                    <Checkbox checked={filterNodeTypes.length === 0 || filterNodeTypes.includes(type)} />
                    <ListItemText primary={NODE_TYPE_LABELS[type]} />
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <Tooltip title="刷新">
              <IconButton size="small" onClick={() => loadData(initialSymbol)}>
                <RefreshIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>

          {/* 图谱内容区域 */}
          <Box sx={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
            {loading && (
              <Box sx={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)' }}>
                <CircularProgress />
              </Box>
            )}

            {error && (
              <Box sx={{ p: 2 }}>
                <Alert severity="error">{error}</Alert>
              </Box>
            )}

            {!loading && !error && filteredData.nodes.length === 0 && initialSymbol && (
              <Box sx={{ p: 4, textAlign: 'center' }}>
                <Typography color="text.secondary">
                  暂无数据，该股票暂无关联知识
                </Typography>
              </Box>
            )}

            {!loading && !error && filteredData.nodes.length > 0 && (
              <ForceGraph2D
                ref={fgRef}
                graphData={filteredData}
                nodeLabel="name"
                nodeColor={(node: any) => NODE_TYPE_CONFIG[node.label]?.color || '#999'}
                nodeRelSize={3}
                nodeCanvasObject={(node: any, ctx: any) => {
                  const config = NODE_TYPE_CONFIG[node.label] || { color: '#999', size: 3 };
                  const canvas = document.createElement('canvas');
                  const dim = config.size * 8;
                  canvas.width = dim;
                  canvas.height = dim;
                  const c = canvas.getContext('2d');
                  if (c) {
                    c.beginPath();
                    c.arc(dim / 2, dim / 2, config.size * 3, 0, 2 * Math.PI);
                    c.fillStyle = config.color;
                    c.fill();
                    c.fillStyle = '#fff';
                    c.font = `bold ${config.size * 2}px Arial`;
                    c.textAlign = 'center';
                    c.textBaseline = 'middle';
                    c.fillText(node.name.substring(0, 2), dim / 2, dim / 2);
                  }
                  ctx.drawImage(canvas, node.x - dim / 2, node.y - dim / 2, dim, dim);
                }}
                nodeCanvasObjectMode={() => 'after'}
                linkColor={() => '#ccc'}
                linkWidth={1}
                linkDirectionalArrowLength={3}
                onNodeClick={handleNodeClick}
                onNodeDrag={() => {}}
                cooldownTicks={100}
                d3AlphaDecay={0.02}
                warmupTicks={50}
              />
            )}

            {/* 图例 */}
            <GraphLegend />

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

            {/* 节点数量指示 */}
            <Box sx={{ position: 'absolute', bottom: 16, left: 16, px: 1, py: 0.5, bgcolor: 'rgba(0,0,0,0.6)', borderRadius: 1 }}>
              <Typography variant="caption" sx={{ color: 'white' }}>
                节点: {filteredData.nodes.length} | 边: {filteredData.links.length}
              </Typography>
            </Box>
          </Box>
        </Box>
      </Box>

      {/* 节点详情面板 */}
      {selectedNode && (
        <NodeDetailPanel
          node={selectedNode}
          onClose={() => setSelectedNode(null)}
        />
      )}
    </Box>
  );
};

export default KnowledgeGraphCard;
