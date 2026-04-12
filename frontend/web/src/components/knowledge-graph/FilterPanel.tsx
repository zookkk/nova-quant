/**
 * 知识图谱筛选面板
 *
 * 支持按节点类型、关系类型、置信度、日期范围等条件筛选
 */
import React, { useState } from 'react';
import {
  Box,
  Paper,
  Typography,
  Checkbox,
  FormControlLabel,
  FormGroup,
  Divider,
  Slider,
  TextField,
  IconButton,
  Chip,
} from '@mui/material';
import {
  FilterList,
  Clear,
  ExpandMore,
  ExpandLess,
} from '@mui/icons-material';
import type { GraphFilter } from './types';
import { NODE_TYPE_LABELS, REL_TYPE_CONFIG } from './types';

interface FilterPanelProps {
  value: GraphFilter;
  onChange: (filter: GraphFilter) => void;
  availableNodeTypes?: string[];
  availableRelTypes?: string[];
}

export const FilterPanel: React.FC<FilterPanelProps> = ({
  value,
  onChange,
  availableNodeTypes = ['STOCK', 'INDUSTRY', 'CONCEPT', 'INDEX', 'EVENT', 'MACRO'],
  availableRelTypes = ['BELONGS_TO', 'RELATED_TO', 'AFFECTED_BY', 'HAS_EVENT'],
}) => {
  const [expanded, setExpanded] = useState(true);

  const handleNodeTypeToggle = (type: string) => {
    const nodeTypes = value.nodeTypes.includes(type)
      ? value.nodeTypes.filter(t => t !== type)
      : [...value.nodeTypes, type];
    onChange({ ...value, nodeTypes });
  };

  const handleRelTypeToggle = (type: string) => {
    const relTypes = value.relationshipTypes.includes(type)
      ? value.relationshipTypes.filter(t => t !== type)
      : [...value.relationshipTypes, type];
    onChange({ ...value, relationshipTypes: relTypes });
  };

  const handleConfidenceChange = (_: Event, newValue: number | number[]) => {
    onChange({ ...value, minConfidence: Array.isArray(newValue) ? newValue[0] : newValue });
  };

  const handleDateChange = (field: 'start' | 'end', fieldValue: string) => {
    const dateRange = { ...value.dateRange, [field]: fieldValue };
    onChange({ ...value, dateRange });
  };

  const handleClear = () => {
    onChange({
      nodeTypes: [],
      relationshipTypes: [],
    });
  };

  const hasActiveFilters = value.nodeTypes.length > 0 ||
    value.relationshipTypes.length > 0 ||
    value.minConfidence !== undefined ||
    value.dateRange !== undefined;

  return (
    <Paper
      elevation={0}
      variant="outlined"
      sx={{ p: 2 }}
    >
      {/* Header */}
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <FilterList fontSize="small" color="action" />
          <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
            筛选条件
          </Typography>
          {hasActiveFilters && (
            <Chip
              size="small"
              label={`${value.nodeTypes.length + value.relationshipTypes.length} 个条件`}
              color="primary"
              variant="outlined"
              sx={{ height: 20 }}
            />
          )}
        </Box>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          {hasActiveFilters && (
            <IconButton size="small" onClick={handleClear}>
              <Clear fontSize="small" />
            </IconButton>
          )}
          <IconButton size="small" onClick={() => setExpanded(!expanded)}>
            {expanded ? <ExpandLess fontSize="small" /> : <ExpandMore fontSize="small" />}
          </IconButton>
        </Box>
      </Box>

      {expanded && (
        <>
          <Divider sx={{ mb: 2 }} />

          <FormGroup>
            {/* 节点类型筛选 */}
            <Box sx={{ mb: 2 }}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }} gutterBottom>
                节点类型
              </Typography>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mt: 1 }}>
                {availableNodeTypes.map(type => (
                  <FormControlLabel
                    key={type}
                    control={
                      <Checkbox
                        size="small"
                        checked={value.nodeTypes.includes(type)}
                        onChange={() => handleNodeTypeToggle(type)}
                      />
                    }
                    label={NODE_TYPE_LABELS[type] || type}
                    sx={{
                      '& .MuiFormControlLabel-label': {
                        fontSize: '12px',
                      },
                      mr: 0.5,
                    }}
                  />
                ))}
              </Box>
            </Box>

            {/* 关系类型筛选 */}
            <Box sx={{ mb: 2 }}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }} gutterBottom>
                关系类型
              </Typography>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mt: 1 }}>
                {availableRelTypes.map(type => (
                  <FormControlLabel
                    key={type}
                    control={
                      <Checkbox
                        size="small"
                        checked={value.relationshipTypes.includes(type)}
                        onChange={() => handleRelTypeToggle(type)}
                      />
                    }
                    label={REL_TYPE_CONFIG[type]?.label || type}
                    sx={{
                      '& .MuiFormControlLabel-label': {
                        fontSize: '12px',
                      },
                      mr: 0.5,
                    }}
                  />
                ))}
              </Box>
            </Box>

            {/* 置信度筛选 */}
            <Box sx={{ mb: 2 }}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }} gutterBottom>
                最小置信度: {(value.minConfidence || 0).toFixed(1)}
              </Typography>
              <Slider
                value={value.minConfidence || 0}
                onChange={handleConfidenceChange}
                min={0}
                max={1}
                step={0.1}
                valueLabelDisplay="auto"
                valueLabelFormat={(v) => v.toFixed(1)}
                sx={{ mt: 1 }}
              />
            </Box>

            {/* 日期范围筛选 */}
            <Box sx={{ mb: 1 }}>
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }} gutterBottom>
                日期范围
              </Typography>
              <Box sx={{ display: 'flex', gap: 1, mt: 1, alignItems: 'center' }}>
                <TextField
                  size="small"
                  type="date"
                  value={value.dateRange?.start || ''}
                  onChange={(e) => handleDateChange('start', e.target.value)}
                  slotProps={{ inputLabel: { shrink: true } }}
                  sx={{ flex: 1 }}
                />
                <Typography variant="caption" color="text.secondary">
                  至
                </Typography>
                <TextField
                  size="small"
                  type="date"
                  value={value.dateRange?.end || ''}
                  onChange={(e) => handleDateChange('end', e.target.value)}
                  slotProps={{ inputLabel: { shrink: true } }}
                  sx={{ flex: 1 }}
                />
              </Box>
            </Box>
          </FormGroup>
        </>
      )}
    </Paper>
  );
};
