/**
 * 力导向图可视化组件
 *
 * 封装 react-force-graph-2d，提供统一的图谱可视化能力
 */
import { useRef, useCallback, forwardRef, useImperativeHandle } from 'react';
import {
  Box,
  Typography,
  CircularProgress,
  IconButton,
  Tooltip,
  ButtonGroup,
} from '@mui/material';
import {
  ZoomIn as ZoomInIcon,
  ZoomOut as ZoomOutIcon,
  FitScreen as FitScreenIcon,
} from '@mui/icons-material';
import ForceGraph2D from 'react-force-graph-2d';
import type { GraphData, GraphNode, GraphLink } from './types';
import { NODE_TYPE_CONFIG } from './types';

export interface ForceGraphHandle {
  zoom: (scale: number) => void;
  centerAt: (node?: GraphNode) => void;
  refresh: () => void;
}

interface ForceGraphProps {
  data: GraphData;
  loading?: boolean;
  error?: string | null;
  nodeLabel?: string;
  onNodeClick?: (node: GraphNode) => void;
  onNodeHover?: (node: GraphNode | null) => void;
  onLinkClick?: (link: GraphLink) => void;
  linkColor?: (link: GraphLink) => string;
  nodeColor?: (node: GraphNode) => string;
  nodeRelSize?: number;
  cooldownTicks?: number;
  warmupTicks?: number;
  d3AlphaDecay?: number;
  showControls?: boolean;
  showStats?: boolean;
  height?: number | string;
  className?: string;
}

export const ForceGraph = forwardRef<ForceGraphHandle, ForceGraphProps>(({
  data,
  loading = false,
  error = null,
  nodeLabel = 'name',
  onNodeClick,
  onNodeHover,
  onLinkClick,
  linkColor,
  nodeColor,
  nodeRelSize = 3,
  cooldownTicks = 100,
  warmupTicks = 50,
  d3AlphaDecay = 0.02,
  showControls = true,
  showStats = true,
  height = '100%',
  className,
}, ref) => {
  const fgRef = useRef<any>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  useImperativeHandle(ref, () => ({
    zoom: (scale: number) => {
      const currentZoom = fgRef.current?.zoom();
      if (currentZoom) {
        fgRef.current.zoom(currentZoom * scale);
      }
    },
    centerAt: (node?: GraphNode) => {
      if (node) {
        fgRef.current?.centerAt(node.x, node.y, 1000);
      } else {
        fgRef.current?.centerAt(null);
      }
    },
    refresh: () => {
      fgRef.current?.refresh();
    },
  }));

  const handleZoomIn = useCallback(() => {
    const z = fgRef.current?.zoom();
    if (z) fgRef.current?.zoom(z * 1.2);
  }, []);

  const handleZoomOut = useCallback(() => {
    const z = fgRef.current?.zoom();
    if (z) fgRef.current?.zoom(z * 0.8);
  }, []);

  const handleFitScreen = useCallback(() => {
    fgRef.current?.centerAt(null);
  }, []);

  const defaultNodeColor = useCallback((node: any) => {
    return NODE_TYPE_CONFIG[node.label]?.color || '#999';
  }, []);

  const defaultLinkColor = useCallback((link: any) => {
    switch (link.type) {
      case 'BELONGS_TO': return '#3B82F6';
      case 'RELATED_TO': return '#10B981';
      case 'HAS_EVENT': return '#F97316';
      case 'AFFECTED_BY': return '#EF4444';
      default: return '#ccc';
    }
  }, []);

  const nodeCanvasObject = useCallback((node: any, ctx: any) => {
    const config = NODE_TYPE_CONFIG[node.label] || { color: '#999', size: 3 };
    const size = config.size;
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
      c.fillStyle = '#fff';
      c.font = `bold ${size * 2}px Arial`;
      c.textAlign = 'center';
      c.textBaseline = 'middle';
      c.fillText(node.name?.substring(0, 2) || '', dim / 2, dim / 2);
    }
    ctx.drawImage(canvas, node.x - dim / 2, node.y - dim / 2, dim, dim);
  }, []);

  if (loading) {
    return (
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          height,
          width: '100%',
        }}
      >
        <CircularProgress size={40} />
      </Box>
    );
  }

  if (error) {
    return (
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          height,
          width: '100%',
        }}
      >
        <Typography color="error">{error}</Typography>
      </Box>
    );
  }

  if (!data.nodes.length) {
    return (
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          height,
          width: '100%',
        }}
      >
        <Typography color="text.secondary">暂无图谱数据</Typography>
      </Box>
    );
  }

  return (
    <Box
      ref={containerRef}
      className={className}
      sx={{
        position: 'relative',
        height,
        width: '100%',
        overflow: 'hidden',
        bgcolor: 'background.default',
      }}
    >
      <ForceGraph2D
        ref={fgRef}
        graphData={data}
        nodeLabel={nodeLabel}
        nodeColor={nodeColor || defaultNodeColor}
        nodeRelSize={nodeRelSize}
        nodeCanvasObject={nodeCanvasObject}
        nodeCanvasObjectMode={() => 'after'}
        linkColor={linkColor || defaultLinkColor}
        linkWidth={1.5}
        linkDirectionalArrowLength={3}
        onNodeClick={onNodeClick}
        onNodeHover={onNodeHover}
        onLinkClick={onLinkClick}
        cooldownTicks={cooldownTicks}
        d3AlphaDecay={d3AlphaDecay}
        warmupTicks={warmupTicks}
      />

      {showControls && (
        <Box
          sx={{
            position: 'absolute',
            bottom: 16,
            right: 16,
            display: 'flex',
            flexDirection: 'column',
            gap: 0.5,
          }}
        >
          <ButtonGroup orientation="vertical" size="small">
            <Tooltip title="放大">
              <IconButton size="small" onClick={handleZoomIn}>
                <ZoomInIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <Tooltip title="缩小">
              <IconButton size="small" onClick={handleZoomOut}>
                <ZoomOutIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <Tooltip title="适应屏幕">
              <IconButton size="small" onClick={handleFitScreen}>
                <FitScreenIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </ButtonGroup>
        </Box>
      )}

      {showStats && (
        <Box
          sx={{
            position: 'absolute',
            bottom: 16,
            left: 16,
            px: 1,
            py: 0.5,
            bgcolor: 'rgba(0,0,0,0.6)',
            borderRadius: 1,
          }}
        >
          <Typography variant="caption" sx={{ color: 'white' }}>
            节点: {data.nodes.length} | 边: {data.links.length}
          </Typography>
        </Box>
      )}
    </Box>
  );
});

ForceGraph.displayName = 'ForceGraph';
