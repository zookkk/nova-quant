/**
 * 自选栏组件
 * 显示用户自选股票列表，支持分组管理
 */
import React, { useState, useEffect } from 'react';
import {
  Box,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Typography,
  Collapse,
  IconButton,
  Tooltip,
  Chip,
  Divider,
  Skeleton
} from '@mui/material';
import {
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
  Star as StarIcon,
  TrendingUp as TrendingUpIcon,
  TrendingDown as TrendingDownIcon,
  Business as BusinessIcon,
  ShowChart as ShowChartIcon,
  Add as AddIcon
} from '@mui/icons-material';

import type { WatchlistGroup, WatchlistStock, GNNSignal } from './types';
import { graphApi } from './api';

interface WatchlistPanelProps {
  onStockSelect: (symbol: string, exchange: string, name: string) => void;
  selectedSymbol?: string;
}

const WatchlistPanel: React.FC<WatchlistPanelProps> = ({
  onStockSelect,
  selectedSymbol
}) => {
  const [groups, setGroups] = useState<WatchlistGroup[]>([]);
  const [loading, setLoading] = useState(true);
  const [signals, setSignals] = useState<Record<string, GNNSignal | null>>({});

  useEffect(() => {
    loadWatchlist();
    loadSignals();
  }, []);

  const loadWatchlist = async () => {
    setLoading(true);
    try {
      // 从后端获取热门股票作为默认自选
      const [stocks, industries] = await Promise.all([
        graphApi.getPopularStocks(20),
        graphApi.getPopularIndustries(5)
      ]);

      // 模拟分组数据
      const mockGroups: WatchlistGroup[] = [
        {
          id: 'tech',
          name: '科技',
          icon: 'tech',
          expanded: true,
          stocks: stocks.filter(s => s.type === 'stock').slice(0, 8).map(s => ({
            symbol: s.symbol || '',
            exchange: s.exchange || 'SZ',
            name: s.name,
            changePercent: Math.random() * 10 - 5,
            price: Math.random() * 100 + 10,
          }))
        },
        {
          id: 'finance',
          name: '金融',
          icon: 'finance',
          expanded: false,
          stocks: stocks.filter(s => s.type === 'stock').slice(8, 14).map(s => ({
            symbol: s.symbol || '',
            exchange: s.exchange || 'SH',
            name: s.name,
            changePercent: Math.random() * 6 - 3,
            price: Math.random() * 50 + 20,
          }))
        },
        {
          id: 'healthcare',
          name: '医药',
          icon: 'healthcare',
          expanded: false,
          stocks: stocks.filter(s => s.type === 'stock').slice(14, 20).map(s => ({
            symbol: s.symbol || '',
            exchange: s.exchange || 'SZ',
            name: s.name,
            changePercent: Math.random() * 8 - 4,
            price: Math.random() * 80 + 15,
          }))
        },
        {
          id: 'industries',
          name: '行业',
          icon: 'industry',
          expanded: false,
          stocks: industries.map(s => ({
            symbol: s.id || '',
            exchange: 'IND',
            name: s.name,
            type: 'industry' as const,
          }))
        }
      ];

      setGroups(mockGroups);
    } catch (error) {
      console.error('Failed to load watchlist:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadSignals = async () => {
    try {
      const signalsData = await graphApi.getGNNSignals();
      if (Array.isArray(signalsData)) {
        const signalMap: Record<string, GNNSignal | null> = {};
        signalsData.forEach(s => {
          signalMap[s.symbol] = s;
        });
        setSignals(signalMap);
      }
    } catch (error) {
      console.error('Failed to load signals:', error);
    }
  };

  const toggleGroup = (groupId: string) => {
    setGroups(groups.map(g =>
      g.id === groupId ? { ...g, expanded: !g.expanded } : g
    ));
  };

  const getSignalColor = (signal?: string) => {
    switch (signal) {
      case 'BUY': return 'success';
      case 'SELL': return 'error';
      case 'HOLD': return 'warning';
      default: return 'default';
    }
  };

  const getSignalLabel = (signal?: string) => {
    switch (signal) {
      case 'BUY': return '买入';
      case 'SELL': return '卖出';
      case 'HOLD': return '持有';
      default: return '-';
    }
  };

  const renderStockItem = (stock: WatchlistStock) => {
    const gnnsSignal = signals[stock.symbol];
    const isSelected = selectedSymbol === stock.symbol;
    const isUp = (stock.changePercent || 0) > 0;
    const isDown = (stock.changePercent || 0) < 0;
    const isIndustry = stock.exchange === 'IND';

    return (
      <ListItemButton
        key={stock.symbol}
        selected={isSelected}
        onClick={() => onStockSelect(stock.symbol, stock.exchange, stock.name)}
        sx={{
          py: 1,
          px: 2,
          '&.Mui-selected': {
            bgcolor: 'action.selected',
            borderLeft: 3,
            borderLeftColor: 'primary.main',
          },
        }}
      >
        <ListItemIcon sx={{ minWidth: 36 }}>
          {isIndustry ? (
            <BusinessIcon fontSize="small" color="action" />
          ) : isUp ? (
            <TrendingUpIcon fontSize="small" color="error" />
          ) : isDown ? (
            <TrendingDownIcon fontSize="small" color="success" />
          ) : (
            <ShowChartIcon fontSize="small" color="action" />
          )}
        </ListItemIcon>
        <ListItemText
          primary={
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
              <Typography variant="body2" sx={{ fontWeight: isSelected ? 600 : 400 }}>
                {stock.name}
              </Typography>
              {gnnsSignal && (
                <Chip
                  label={getSignalLabel(gnnsSignal.signal)}
                  color={getSignalColor(gnnsSignal.signal) as any}
                  size="small"
                  sx={{ height: 18, fontSize: 10, minWidth: 36 }}
                />
              )}
            </Box>
          }
          secondary={
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Typography variant="caption" color="text.secondary">
                {stock.symbol}
              </Typography>
              {stock.changePercent !== undefined && (
                <Typography
                  variant="caption"
                  color={isUp ? 'error' : isDown ? 'success' : 'text.secondary'}
                >
                  {isUp ? '+' : ''}{stock.changePercent.toFixed(2)}%
                </Typography>
              )}
            </Box>
          }
        />
      </ListItemButton>
    );
  };

  if (loading) {
    return (
      <Box sx={{ p: 2 }}>
        <Skeleton variant="text" />
        <Skeleton variant="text" />
        <Skeleton variant="text" />
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* 标题栏 */}
      <Box
        sx={{
          px: 2,
          py: 1.5,
          borderBottom: 1,
          borderColor: 'divider',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <StarIcon fontSize="small" color="primary" />
          <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
            自选股
          </Typography>
        </Box>
        <Tooltip title="添加股票">
          <IconButton size="small">
            <AddIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      </Box>

      {/* 股票列表 */}
      <Box sx={{ flex: 1, overflow: 'auto' }}>
        <List disablePadding>
          {groups.map((group) => (
            <Box key={group.id}>
              <ListItem
                disablePadding
                secondaryAction={
                  <IconButton
                    size="small"
                    onClick={() => toggleGroup(group.id)}
                  >
                    {group.expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
                  </IconButton>
                }
                sx={{ px: 2, py: 0.5 }}
              >
                <ListItemText
                  primary={
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {group.name}
                      </Typography>
                      <Chip
                        label={group.stocks.length}
                        size="small"
                        sx={{ height: 18, fontSize: 10, minWidth: 24 }}
                      />
                    </Box>
                  }
                />
              </ListItem>
              <Collapse in={group.expanded} timeout="auto" unmountOnExit>
                <List component="div" disablePadding>
                  {group.stocks.map(renderStockItem)}
                </List>
              </Collapse>
              <Divider />
            </Box>
          ))}
        </List>
      </Box>
    </Box>
  );
};

export default WatchlistPanel;
