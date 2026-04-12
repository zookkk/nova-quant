/**
 * 语义搜索组件
 */
import React, { useState } from 'react';
import {
  Box,
  TextField,
  Button,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Typography,
  Chip,
  CircularProgress,
  Alert
} from '@mui/material';
import { styled } from '@mui/material/styles';
import { Search as SearchIcon } from '@mui/icons-material';

import { graphApi } from './api';
import type { GraphNode } from './types';
import { NODE_TYPE_CONFIG, NODE_TYPE_LABELS } from './types';

const SearchContainer = styled(Box)(() => ({
  position: 'relative',
  width: '100%'
}));

interface SemanticSearchProps {
  onResultSelect?: (node: GraphNode) => void;
  placeholder?: string;
}

const SemanticSearch: React.FC<SemanticSearchProps> = ({
  onResultSelect,
  placeholder = '输入自然语言查询，如 "受利率政策影响大的金融股"'
}) => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searched, setSearched] = useState(false);

  const handleSearch = async () => {
    if (!query.trim()) return;

    setLoading(true);
    setError(null);
    setSearched(true);

    try {
      // 先尝试 Graph RAG 语义搜索
      try {
        const ragResults = await graphApi.ragSearch({
          query: query,
          limit: 10
        });

        if (ragResults && ragResults.results && ragResults.results.length > 0) {
          // 将 RAG 结果转换为标准节点格式
          const transformedResults = ragResults.results.map((r: any) => ({
            node: {
              name: r.name || r.title,
              symbol: r.symbol || r.id,
              label: r.label || r.type || 'STOCK',
              properties: r,
            },
            score: r.score || r.relevance || 0.5,
          }));
          setResults(transformedResults);
          setLoading(false);
          return;
        }
      } catch (ragError: any) {
        // RAG 搜索不可用时回退到普通搜索
        console.warn('RAG 搜索不可用，使用普通搜索:', ragError.message);
      }

      // 回退到普通搜索
      const fallbackResults = await graphApi.search({
        query: query.split(' ').join(' | '),
        limit: 10
      });

      if (fallbackResults && fallbackResults.length > 0) {
        setResults(fallbackResults);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || '搜索失败');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  };

  const handleSelect = (node: any) => {
    onResultSelect?.(node);
  };

  return (
    <Box>
      <SearchContainer>
        <TextField
          fullWidth
          placeholder={placeholder}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyPress={handleKeyPress}
          variant="outlined"
          size="small"
          slotProps={{
            input: {
              endAdornment: (
                <Button
                  variant="contained"
                  size="small"
                  onClick={handleSearch}
                  disabled={loading || !query.trim()}
                  startIcon={loading ? <CircularProgress size={16} /> : <SearchIcon />}
                  sx={{ minWidth: 80 }}
                >
                  {loading ? '搜索中' : '搜索'}
                </Button>
              )
            }
          }}
        />
      </SearchContainer>

      {error && (
        <Alert severity="error" sx={{ mt: 2 }}>
          {error}
        </Alert>
      )}

      {searched && !loading && results.length === 0 && !error && (
        <Box sx={{ mt: 2, textAlign: 'center', py: 3 }}>
          <Typography color="text.secondary">
            未找到匹配结果
          </Typography>
        </Box>
      )}

      {results.length > 0 && (
        <List sx={{ mt: 2 }}>
          {results.map((result: any, idx: number) => {
            const node = result.node;
            const label = Array.isArray(node.labels) ? node.labels[0] : node.label || 'STOCK';
            const config = NODE_TYPE_CONFIG[label] || { color: '#999' };
            const typeLabel = NODE_TYPE_LABELS[label] || label;

            return (
              <ListItem
                key={idx}
                onClick={() => handleSelect(node)}
                sx={{
                  cursor: 'pointer',
                  '&:hover': { bgcolor: 'action.hover' },
                  borderRadius: 1,
                  mb: 0.5
                }}
              >
                <ListItemIcon>
                  <Box
                    sx={{
                      width: 12,
                      height: 12,
                      borderRadius: '50%',
                      bgcolor: config.color
                    }}
                  />
                </ListItemIcon>
                <ListItemText
                  primary={
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Typography variant="body1" sx={{ fontWeight: 'medium' }}>
                        {node.name || node.title || node.symbol}
                      </Typography>
                      <Chip
                        label={typeLabel}
                        size="small"
                        sx={{
                          bgcolor: config.color + '20',
                          color: config.color,
                          height: 20
                        }}
                      />
                    </Box>
                  }
                  secondary={
                    node.industry || node.content?.substring(0, 80) || node.symbol
                  }
                />
                {result.score && (
                  <Typography variant="caption" color="text.secondary">
                    {(result.score * 100).toFixed(0)}%
                  </Typography>
                )}
              </ListItem>
            );
          })}
        </List>
      )}
    </Box>
  );
};

export default SemanticSearch;
