/**
 * 节点详情面板
 */
import React, { useState, useEffect } from 'react';
import {
  Drawer,
  Box,
  Typography,
  IconButton,
  Divider,
  Chip,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  CircularProgress,
  Alert,
  Avatar
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  Close as CloseIcon
} from '@mui/icons-material';

import type { GraphNode } from './types';
import { NODE_TYPE_CONFIG, NODE_TYPE_LABELS } from './types';
import { graphApi } from './api';

const StyledDrawer = styled(Drawer)(({ theme }) => ({
  '& .MuiDrawer-paper': {
    width: 360,
    maxWidth: '90vw',
    boxShadow: theme.shadows[5]
  }
}));

interface NodeDetailPanelProps {
  node: GraphNode;
  onClose: () => void;
}

const NodeDetailPanel: React.FC<NodeDetailPanelProps> = ({ node, onClose }) => {
  const [relatedNodes, setRelatedNodes] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // 加载关联节点
    const loadRelated = async () => {
      setLoading(true);
      try {
        const result = await graphApi.getNeighbors({
          label: node.label,
          id_value: node.id,
          hops: 1,
          rel_types: ['BELONGS_TO', 'RELATED_TO']
        });
        setRelatedNodes(result.nodes || []);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    loadRelated();
  }, [node]);

  const nodeConfig = NODE_TYPE_CONFIG[node.label] || { color: '#999' };
  const typeLabel = NODE_TYPE_LABELS[node.label] || node.label;

  return (
    <StyledDrawer anchor="right" open={true} onClose={onClose}>
      <Box sx={{ p: 2, height: '100%', display: 'flex', flexDirection: 'column' }}>
        {/* 头部 */}
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
          <Avatar
            sx={{
              bgcolor: nodeConfig.color,
              width: 48,
              height: 48,
              mr: 1.5
            }}
          >
            {node.name.substring(0, 2)}
          </Avatar>
          <Box sx={{ flex: 1 }}>
            <Typography variant="h6">{node.name}</Typography>
            <Chip
              label={typeLabel}
              size="small"
              sx={{
                bgcolor: nodeConfig.color + '20',
                color: nodeConfig.color,
                mt: 0.5
              }}
            />
          </Box>
          <IconButton onClick={onClose} size="small">
            <CloseIcon />
          </IconButton>
        </Box>

        <Divider sx={{ mb: 2 }} />

        {/* 基本信息 */}
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 'bold', mb: 1 }}>
            基本信息
          </Typography>
          <List dense>
            {node.properties.symbol && (
              <ListItem>
                <ListItemText primary="股票代码" secondary={node.properties.symbol} />
              </ListItem>
            )}
            {node.properties.exchange && (
              <ListItem>
                <ListItemText primary="交易所" secondary={node.properties.exchange} />
              </ListItem>
            )}
            {node.properties.market_cap && (
              <ListItem>
                <ListItemText
                  primary="市值"
                  secondary={`${(node.properties.market_cap / 1e8).toFixed(2)} 亿`}
                />
              </ListItem>
            )}
            {node.properties.pe_ratio && (
              <ListItem>
                <ListItemText primary="市盈率" secondary={node.properties.pe_ratio.toFixed(2)} />
              </ListItem>
            )}
            {node.properties.industry && (
              <ListItem>
                <ListItemText primary="行业" secondary={node.properties.industry} />
              </ListItem>
            )}
            {node.properties.status && (
              <ListItem>
                <ListItemText
                  primary="状态"
                  secondary={
                    <Chip
                      label={node.properties.status === 'active' ? '正常上市' : '已退市'}
                      size="small"
                      color={node.properties.status === 'active' ? 'success' : 'default'}
                    />
                  }
                />
              </ListItem>
            )}
          </List>
        </Box>

        {/* 关联关系 */}
        <Box sx={{ mb: 2, flex: 1, overflow: 'auto' }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 'bold', mb: 1 }}>
            关联关系
          </Typography>

          {loading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', py: 3 }}>
              <CircularProgress size={24} />
            </Box>
          ) : error ? (
            <Alert severity="error">{error}</Alert>
          ) : relatedNodes.length === 0 ? (
            <Typography variant="body2" color="text.secondary">
              暂无关联数据
            </Typography>
          ) : (
            <List dense>
              {relatedNodes.slice(0, 8).map((relNode: any) => (
                <ListItem
                  key={relNode.symbol || relNode.code || relNode.id}
                  sx={{
                    cursor: 'pointer',
                    '&:hover': { bgcolor: 'action.hover' }
                  }}
                >
                  <ListItemIcon>
                    <Box
                      sx={{
                        width: 12,
                        height: 12,
                        borderRadius: '50%',
                        bgcolor: NODE_TYPE_CONFIG[Array.isArray(relNode.labels) ? relNode.labels[0] : 'STOCK']?.color || '#999'
                      }}
                    />
                  </ListItemIcon>
                  <ListItemText
                    primary={relNode.name || relNode.symbol || relNode.code}
                    secondary={Array.isArray(relNode.labels) ? relNode.labels[0] : relNode.label}
                  />
                </ListItem>
              ))}
            </List>
          )}
        </Box>
      </Box>
    </StyledDrawer>
  );
};

export default NodeDetailPanel;
