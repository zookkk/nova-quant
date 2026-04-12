/**
 * Graph RAG 混合搜索组件
 *
 * 结合语义检索和图谱推理，理解自然语言查询
 */
import React, { useState, useCallback } from 'react';
import {
  Box,
  TextField,
  InputAdornment,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Typography,
  Chip,
  CircularProgress,
  Alert,
  Paper,
  IconButton,
} from '@mui/material';
import {
  Search as SearchIcon,
  PsychologyOutlined,
  Business,
  Category,
  ShowChart,
  EventNote,
  Assessment,
} from '@mui/icons-material';
import { graphApi } from './api';
import type { RAGSearchResult, RAGSearchRequest } from './types';

interface GraphRAGSearchProps {
  symbol?: string;
  onResultSelect?: (result: any) => void;
  placeholder?: string;
  limit?: number;
}

const INTENT_CONFIG: Record<string, { label: string; color: 'primary' | 'secondary' | 'success' | 'warning' | 'info' }> = {
  stock_query: { label: '个股查询', color: 'primary' },
  industry_analysis: { label: '行业分析', color: 'secondary' },
  event_impact: { label: '事件影响', color: 'success' },
  macro_analysis: { label: '宏观分析', color: 'warning' },
  relationship: { label: '关系分析', color: 'info' },
  default: { label: '综合搜索', color: 'primary' },
};

const getNodeIcon = (type: string | undefined) => {
  switch (type?.toLowerCase()) {
    case 'industry':
      return <Business fontSize="small" />;
    case 'concept':
      return <Category fontSize="small" />;
    case 'index':
      return <ShowChart fontSize="small" />;
    case 'event':
      return <EventNote fontSize="small" />;
    case 'macro':
      return <Assessment fontSize="small" />;
    default:
      return <PsychologyOutlined fontSize="small" />;
  }
};

export const GraphRAGSearch: React.FC<GraphRAGSearchProps> = ({
  symbol,
  onResultSelect,
  placeholder = '输入自然语言查询，如"查找受LPR下调影响的银行股"',
  limit = 10,
}) => {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<RAGSearchResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [searchHistory, setSearchHistory] = useState<string[]>([]);

  const handleSearch = useCallback(async (searchQuery: string) => {
    if (!searchQuery.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const request: RAGSearchRequest = {
        query: searchQuery,
        symbol,
        limit,
      };

      const result = await graphApi.ragSearch(request);
      setResults(result);

      setSearchHistory(prev => {
        const updated = [searchQuery, ...prev.filter(q => q !== searchQuery)].slice(0, 10);
        return updated;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : '搜索失败');
    } finally {
      setLoading(false);
    }
  }, [symbol, limit]);

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSearch(query);
    }
  };

  const handleResultClick = (item: any) => {
    onResultSelect?.(item);
  };

  return (
    <Box>
      {/* 搜索输入 */}
      <TextField
        fullWidth
        placeholder={placeholder}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onKeyDown={handleKeyPress}
        slotProps={{
          input: {
            startAdornment: (
              <InputAdornment position="start">
                <PsychologyOutlined color="action" />
              </InputAdornment>
            ),
            endAdornment: (
              <InputAdornment position="end">
                {loading ? (
                  <CircularProgress size={20} />
                ) : (
                  <IconButton
                    edge="end"
                    onClick={() => handleSearch(query)}
                    disabled={!query.trim()}
                  >
                    <SearchIcon />
                  </IconButton>
                )}
              </InputAdornment>
            ),
          },
        }}
        sx={{ mb: 2 }}
      />

      {/* 搜索历史 */}
      {searchHistory.length > 0 && !results && (
        <Box sx={{ mb: 2 }}>
          <Typography variant="caption" color="text.secondary" gutterBottom>
            搜索历史
          </Typography>
          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
            {searchHistory.map((h, i) => (
              <Chip
                key={i}
                size="small"
                label={h}
                onClick={() => {
                  setQuery(h);
                  handleSearch(h);
                }}
                sx={{ fontSize: '11px' }}
              />
            ))}
          </Box>
        </Box>
      )}

      {/* 错误 */}
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {/* 搜索结果 */}
      {results && (
        <Paper elevation={0} variant="outlined">
          {/* 意图识别 */}
          {results.intent && (
            <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
              <Typography variant="caption" color="text.secondary" gutterBottom>
                识别意图
              </Typography>
              <Chip
                size="small"
                label={INTENT_CONFIG[results.intent]?.label || results.intent}
                color={INTENT_CONFIG[results.intent]?.color || 'primary'}
              />
            </Box>
          )}

          {/* 结果列表 */}
          <List sx={{ p: 0, maxHeight: 400, overflow: 'auto' }}>
            {results.results.length === 0 ? (
              <ListItem>
                <ListItemText
                  primary="未找到匹配结果"
                  secondary="尝试使用不同的关键词或更具体的描述"
                />
              </ListItem>
            ) : (
              results.results.map((item, index) => (
                <ListItem
                  key={index}
                  onClick={() => handleResultClick(item)}
                  sx={{
                    '&:hover': { bgcolor: 'action.hover' },
                    cursor: 'pointer',
                    borderBottom: index < results.results.length - 1 ? 1 : 0,
                    borderColor: 'divider',
                  }}
                >
                  <ListItemIcon sx={{ minWidth: 36 }}>
                    {getNodeIcon(item.type)}
                  </ListItemIcon>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography variant="body2" sx={{ fontWeight: 600 }}>
                          {item.title || item.name || 'Unknown'}
                        </Typography>
                        {item.symbol && (
                          <Chip
                            size="small"
                            label={item.symbol}
                            variant="outlined"
                            sx={{ fontSize: '10px', height: 20 }}
                          />
                        )}
                      </Box>
                    }
                    secondary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mt: 0.5 }}>
                        {item.type && (
                          <Typography variant="caption" color="text.secondary">
                            {item.type}
                          </Typography>
                        )}
                        {item.sentiment_score !== undefined && (
                          <Typography
                            variant="caption"
                            color={item.sentiment_score > 0 ? 'success.main' : 'error.main'}
                          >
                            情感: {(item.sentiment_score * 100).toFixed(0)}%
                          </Typography>
                        )}
                        {item.semantic_score !== undefined && (
                          <Typography variant="caption" color="text.secondary">
                            语义匹配: {(item.semantic_score * 100).toFixed(0)}%
                          </Typography>
                        )}
                      </Box>
                    }
                  />
                </ListItem>
              ))
            )}
          </List>
        </Paper>
      )}
    </Box>
  );
};
