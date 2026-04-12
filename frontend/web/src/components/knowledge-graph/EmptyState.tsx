/**
 * 知识图谱空状态组件
 * 在未选择股票时展示，引导用户选择股票查看知识图谱
 */
import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Chip,
  CircularProgress,
  Divider,
  Collapse
} from '@mui/material';
import {
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
  Star as StarIcon,
  Business as IndustryIcon,
  TrendingUp as TrendingUpIcon
} from '@mui/icons-material';
import type { PopularItem, WatchlistItem } from './types';
import { graphApi } from './api';

interface EmptyStateProps {
  watchlist?: WatchlistItem[];
  searchQuery?: string;
  onSymbolSelect: (symbol: string, exchange: string, name: string) => void;
}

const EmptyState: React.FC<EmptyStateProps> = ({ watchlist = [], searchQuery = '', onSymbolSelect }) => {
  const [popularStocks, setPopularStocks] = useState<PopularItem[]>([]);
  const [popularIndustries, setPopularIndustries] = useState<PopularItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [expandedSections, setExpandedSections] = useState({
    watchlist: true,
    popular: true,
    industries: true
  });

  useEffect(() => {
    const loadPopularData = async () => {
      try {
        const [stocks, industries] = await Promise.all([
          graphApi.getPopularStocks(10),
          graphApi.getPopularIndustries(5)
        ]);
        setPopularStocks(stocks);
        setPopularIndustries(industries);
      } catch (error) {
        console.error('Failed to load popular data:', error);
      } finally {
        setLoading(false);
      }
    };

    loadPopularData();
  }, []);

  const toggleSection = (section: keyof typeof expandedSections) => {
    setExpandedSections(prev => ({
      ...prev,
      [section]: !prev[section]
    }));
  };

  // 前端文本匹配过滤
  const matchesSearch = (name: string, symbol?: string) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return name.toLowerCase().includes(q) || (symbol && symbol.toLowerCase().includes(q));
  };

  const filteredWatchlist = watchlist.filter(item => matchesSearch(item.name, item.symbol));
  const filteredPopularStocks = popularStocks.filter(item => matchesSearch(item.name, item.symbol));
  const filteredIndustries = popularIndustries.filter(item => matchesSearch(item.name));

  const handleStockClick = (item: PopularItem | WatchlistItem) => {
    if ('type' in item && item.type === 'stock') {
      onSymbolSelect(
        item.symbol!,
        item.exchange || 'SH',
        item.name
      );
    } else if ('symbol' in item && 'exchange' in item) {
      // WatchlistItem (has required symbol and exchange)
      onSymbolSelect(
        item.symbol as string,
        item.exchange as string,
        item.name
      );
    } else if ('type' in item && item.type === 'industry') {
      // For industry, search for stocks in that industry
      console.log('Industry clicked:', item.name);
    }
  };

  const renderStockItem = (item: PopularItem | WatchlistItem, index: number) => (
    <ListItem
      key={`${item.symbol}-${index}`}
      sx={{
        cursor: 'pointer',
        py: 1,
        px: 2,
        borderRadius: 1,
        '&:hover': {
          bgcolor: 'action.hover'
        }
      }}
      onClick={() => handleStockClick(item)}
    >
      <ListItemIcon sx={{ minWidth: 32 }}>
        <Box
          sx={{
            width: 8,
            height: 8,
            borderRadius: '50%',
            bgcolor: '#52C41A'
          }}
        />
      </ListItemIcon>
      <ListItemText
        primary={
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>
              {item.name}
            </Typography>
            {'symbol' in item && (
              <Typography variant="caption" color="text.secondary">
                {item.symbol}
              </Typography>
            )}
          </Box>
        }
      />
      {item.changePercent !== undefined && (
        <Chip
          label={`${item.changePercent >= 0 ? '+' : ''}${item.changePercent.toFixed(2)}%`}
          size="small"
          color={item.changePercent >= 0 ? 'error' : 'success'}
          sx={{ height: 20, fontSize: '10px' }}
        />
      )}
    </ListItem>
  );

  const renderIndustryItem = (item: PopularItem, index: number) => (
    <ListItem
      key={`${item.id}-${index}`}
      sx={{
        cursor: 'pointer',
        py: 1,
        px: 2,
        borderRadius: 1,
        '&:hover': {
          bgcolor: 'action.hover'
        }
      }}
      onClick={() => handleStockClick(item)}
    >
      <ListItemIcon sx={{ minWidth: 32 }}>
        <Box
          sx={{
            width: 8,
            height: 8,
            borderRadius: '50%',
            bgcolor: '#3B82F6'
          }}
        />
      </ListItemIcon>
      <ListItemText
        primary={
          <Typography variant="body2" sx={{ fontWeight: 600 }}>
            {item.name}
          </Typography>
        }
      />
    </ListItem>
  );

  if (loading) {
    return (
      <Box
        sx={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          height: '100%',
          p: 4
        }}
      >
        <CircularProgress size={40} />
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          加载热门数据...
        </Typography>
      </Box>
    );
  }

  // 如果有搜索但没有匹配结果
  const hasActiveSearch = searchQuery.trim() &&
    filteredWatchlist.length === 0 &&
    filteredPopularStocks.length === 0 &&
    filteredIndustries.length === 0;

  if (hasActiveSearch) {
    return (
      <Box sx={{ p: 4, textAlign: 'center' }}>
        <Typography color="text.secondary">
          没有找到匹配的股票
        </Typography>
      </Box>
    );
  }

  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        overflow: 'auto'
      }}
    >
      {/* Header */}
      <Box
        sx={{
          p: 2,
          textAlign: 'center',
          borderBottom: '1px solid',
          borderColor: 'divider'
        }}
      >
        <Box
          sx={{
            width: 32,
            height: 32,
            borderRadius: 1.5,
            background: 'linear-gradient(135deg, #3B82F6, #6366F1)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            mx: 'auto',
            mb: 1
          }}
        >
          <TrendingUpIcon sx={{ color: 'white', fontSize: 16 }} />
        </Box>
        <Typography variant="subtitle2" sx={{ fontWeight: 600, fontSize: '0.8rem' }} gutterBottom>
          选择股票查看知识图谱
        </Typography>
      </Box>

      {/* Watchlist Section */}
      {filteredWatchlist.length > 0 && (
        <Box>
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              px: 2,
              py: 1.5,
              cursor: 'pointer',
              '&:hover': { bgcolor: 'action.hover' }
            }}
            onClick={() => toggleSection('watchlist')}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <StarIcon fontSize="small" color="warning" />
              <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                自选股
              </Typography>
              <Chip label={filteredWatchlist.length} size="small" />
            </Box>
            {expandedSections.watchlist ? <ExpandLessIcon /> : <ExpandMoreIcon />}
          </Box>
          <Collapse in={expandedSections.watchlist}>
            <List dense disablePadding>
              {filteredWatchlist.slice(0, 6).map((item, index) =>
                renderStockItem(item, index)
              )}
            </List>
          </Collapse>
          <Divider />
        </Box>
      )}

      {/* Popular Stocks Section */}
      <Box>
        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            px: 2,
            py: 1.5,
            cursor: 'pointer',
            '&:hover': { bgcolor: 'action.hover' }
          }}
          onClick={() => toggleSection('popular')}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <TrendingUpIcon fontSize="small" color="success" />
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              热门股票
            </Typography>
          </Box>
          {expandedSections.popular ? <ExpandLessIcon /> : <ExpandMoreIcon />}
        </Box>
        <Collapse in={expandedSections.popular}>
          <List dense disablePadding>
            {filteredPopularStocks.map((item, index) =>
              renderStockItem(item, index)
            )}
          </List>
        </Collapse>
        <Divider />
      </Box>

      {/* Industries Section */}
      <Box>
        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            px: 2,
            py: 1.5,
            cursor: 'pointer',
            '&:hover': { bgcolor: 'action.hover' }
          }}
          onClick={() => toggleSection('industries')}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <IndustryIcon fontSize="small" color="info" />
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              热门行业
            </Typography>
          </Box>
          {expandedSections.industries ? <ExpandLessIcon /> : <ExpandMoreIcon />}
        </Box>
        <Collapse in={expandedSections.industries}>
          <List dense disablePadding>
            {filteredIndustries.map((item, index) =>
              renderIndustryItem(item, index)
            )}
          </List>
        </Collapse>
      </Box>
    </Box>
  );
};

export default EmptyState;
