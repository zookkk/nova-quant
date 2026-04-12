/**
 * 实时流式更新组件
 *
 * 通过 WebSocket 接收图谱实时更新并展示
 */
import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box,
  Paper,
  Typography,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Chip,
  IconButton,
  Tooltip,
  Badge,
} from '@mui/material';
import {
  WifiOutlined,
  WifiOffOutlined,
  RefreshOutlined,
  AutoAwesome,
  TrendingUp,
  Update,
} from '@mui/icons-material';
import { graphApi } from './api';
import type { StreamingUpdate } from './types';

interface StreamingUpdatesProps {
  symbols?: string[];
  maxItems?: number;
  onUpdate?: (update: StreamingUpdate) => void;
}

const UPDATE_TYPE_CONFIG: Record<string, { icon: React.ReactNode; color: 'success' | 'error' | 'info' | 'warning' }> = {
  graph_update: { icon: <AutoAwesome fontSize="small" />, color: 'info' },
  signal_update: { icon: <TrendingUp fontSize="small" />, color: 'success' },
  pagerank_update: { icon: <Update fontSize="small" />, color: 'warning' },
};

export const StreamingUpdates: React.FC<StreamingUpdatesProps> = ({
  symbols = [],
  maxItems = 20,
  onUpdate,
}) => {
  const [connected, setConnected] = useState(false);
  const [updates, setUpdates] = useState<StreamingUpdate[]>([]);
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<ReturnType<typeof graphApi.connectStreaming> | null>(null);

  const addUpdate = useCallback((update: StreamingUpdate) => {
    setUpdates(prev => {
      const updated = [update, ...prev].slice(0, maxItems);
      return updated;
    });
    onUpdate?.(update);
  }, [maxItems, onUpdate]);

  const connect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
    }

    wsRef.current = graphApi.connectStreaming(
      (data) => {
        if (data.type === 'subscribed') {
          setConnected(true);
          setError(null);
        } else if (data.type === 'graph_update' || data.type === 'signal_update' || data.type === 'pagerank_update') {
          addUpdate(data as StreamingUpdate);
        }
      },
      () => {
        setConnected(true);
      },
      () => {
        setConnected(false);
      }
    );

    if (symbols.length > 0) {
      wsRef.current.subscribe(symbols);
    }
  }, [symbols, addUpdate]);

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setConnected(false);
  }, []);

  useEffect(() => {
    if (symbols.length > 0) {
      connect();
    }
    return () => disconnect();
  }, [symbols, connect, disconnect]);

  // 重新订阅
  useEffect(() => {
    if (connected && wsRef.current && symbols.length > 0) {
      wsRef.current.subscribe(symbols);
    }
  }, [symbols, connected]);

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  };

  return (
    <Paper
      elevation={0}
      variant="outlined"
      sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}
    >
      {/* Header */}
      <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <Badge color={connected ? 'success' : 'error'} variant="dot">
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              实时更新
            </Typography>
          </Badge>
          {connected ? (
            <WifiOutlined fontSize="small" color="success" />
          ) : (
            <WifiOffOutlined fontSize="small" color="error" />
          )}
        </Box>
        <Box sx={{ display: 'flex', gap: 0.5 }}>
          {connected ? (
            <Tooltip title="断开连接">
              <IconButton size="small" onClick={disconnect}>
                <WifiOffOutlined fontSize="small" />
              </IconButton>
            </Tooltip>
          ) : (
            <Tooltip title="重新连接">
              <IconButton size="small" onClick={connect}>
                <RefreshOutlined fontSize="small" />
              </IconButton>
            </Tooltip>
          )}
        </Box>
      </Box>

      {/* Error */}
      {error && (
        <Box sx={{ px: 2, py: 1 }}>
          <Typography variant="caption" color="error">
            {error}
          </Typography>
        </Box>
      )}

      {/* Updates List */}
      <List sx={{ flex: 1, overflow: 'auto', p: 0 }}>
        {updates.length === 0 ? (
          <ListItem>
            <ListItemText
              primary="暂无更新"
              secondary={connected ? '等待数据更新...' : '未连接，点击刷新按钮重连'}
            />
          </ListItem>
        ) : (
          updates.map((update, index) => {
            const config = UPDATE_TYPE_CONFIG[update.type] || UPDATE_TYPE_CONFIG.graph_update;
            return (
              <ListItem
                key={`${update.timestamp}-${index}`}
                sx={{
                  py: 1,
                  borderBottom: index < updates.length - 1 ? 1 : 0,
                  borderColor: 'divider',
                  bgcolor: index === 0 ? 'action.hover' : 'transparent',
                }}
              >
                <ListItemIcon sx={{ minWidth: 32, color: config.color }}>
                  {config.icon}
                </ListItemIcon>
                <ListItemText
                  primary={
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {update.symbol}
                      </Typography>
                      {update.change_type && (
                        <Chip
                          size="small"
                          label={update.change_type}
                          color={config.color}
                          sx={{ height: 18, fontSize: '10px' }}
                        />
                      )}
                    </Box>
                  }
                  secondary={
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 0.5 }}>
                      <Typography variant="caption" color="text.secondary">
                        {update.type === 'signal_update' ? '信号更新' :
                         update.type === 'pagerank_update' ? '中心性更新' : '图谱更新'}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {formatTime(update.timestamp)}
                      </Typography>
                    </Box>
                  }
                />
              </ListItem>
            );
          })
        )}
      </List>
    </Paper>
  );
};
