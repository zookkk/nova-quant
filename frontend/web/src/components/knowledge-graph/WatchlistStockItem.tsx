/**
 * 自选股单项组件
 *
 * 展示单个股票的信息，包括价格、涨跌幅、GNN信号等
 */
import React from 'react';
import {
  Box,
  Typography,
  Chip,
  IconButton,
  Tooltip,
  Avatar,
  Skeleton,
} from '@mui/material';
import {
  TrendingUp,
  Remove,
  DragIndicator,
} from '@mui/icons-material';
import type { WatchlistStock } from './types';
import { GNNSignalBadge } from './GNNSignalIndicator';

interface WatchlistStockItemProps {
  stock: WatchlistStock;
  selected?: boolean;
  showGNN?: boolean;
  showMacro?: boolean;
  onDragStart?: (e: React.DragEvent) => void;
  onClick?: () => void;
  onRemove?: () => void;
}

export const WatchlistStockItem: React.FC<WatchlistStockItemProps> = ({
  stock,
  selected = false,
  showGNN = true,
  showMacro = true,
  onDragStart,
  onClick,
  onRemove,
}) => {
  const { symbol, exchange, name, changePercent, price, pe, gnnSignal, macroSensitivity } = stock;

  const isPositive = changePercent !== undefined && changePercent > 0;
  const isNegative = changePercent !== undefined && changePercent < 0;

  const getChangeColor = () => {
    if (isPositive) return 'success.main';
    if (isNegative) return 'error.main';
    return 'text.secondary';
  };

  const getSensitivityColor = () => {
    switch (macroSensitivity) {
      case 'high': return 'error';
      case 'medium': return 'warning';
      case 'low': return 'success';
      default: return 'default';
    }
  };

  const getSensitivityLabel = () => {
    switch (macroSensitivity) {
      case 'high': return '高敏感';
      case 'medium': return '中敏感';
      case 'low': return '低敏感';
      default: return '';
    }
  };

  const handleClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    onClick?.();
  };

  const handleRemove = (e: React.MouseEvent) => {
    e.stopPropagation();
    onRemove?.();
  };

  return (
    <Box
      draggable={!!onDragStart}
      onDragStart={onDragStart}
      onClick={handleClick}
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 1,
        px: 1.5,
        py: 1,
        borderRadius: 1,
        cursor: 'pointer',
        bgcolor: selected ? 'action.selected' : 'transparent',
        '&:hover': {
          bgcolor: 'action.hover',
        },
      }}
    >
      {/* 拖拽手柄 */}
      {onDragStart && (
        <Box sx={{ display: 'flex', alignItems: 'center', color: 'text.disabled' }}>
          <DragIndicator fontSize="small" />
        </Box>
      )}

      {/* 股票名称和代码 */}
      <Box sx={{ flex: 1, minWidth: 0 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Typography
            variant="body2"
            sx={{ fontWeight: 500 }}
            noWrap
          >
            {name}
          </Typography>
          <Typography
            variant="caption"
            color="text.secondary"
            sx={{ fontFamily: 'mono', fontSize: '10px' }}
          >
            {exchange}.{symbol}
          </Typography>
        </Box>

        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, mt: 0.5 }}>
          {price !== undefined && (
            <Typography variant="caption" sx={{ fontFamily: 'mono', fontWeight: 600 }}>
              {price.toFixed(2)}
            </Typography>
          )}
          {changePercent !== undefined && (
            <Chip
              label={`${changePercent > 0 ? '+' : ''}${changePercent.toFixed(2)}%`}
              size="small"
              sx={{
                height: 16,
                fontSize: '9px',
                fontWeight: 600,
                bgcolor: isPositive ? 'success.light' : isNegative ? 'error.light' : 'action.selected',
                color: getChangeColor(),
              }}
            />
          )}
          {pe !== undefined && (
            <Typography variant="caption" color="text.secondary" sx={{ fontFamily: 'mono', fontSize: '9px' }}>
              PE {pe.toFixed(1)}
            </Typography>
          )}
        </Box>
      </Box>

      {/* GNN 信号 */}
      {showGNN && gnnSignal && (
        <Box sx={{ display: 'flex', alignItems: 'center' }}>
          <Tooltip title="GNN 模型信号">
            <Box sx={{ display: 'flex', alignItems: 'center' }}>
              <GNNSignalBadge signal={gnnSignal} />
            </Box>
          </Tooltip>
        </Box>
      )}

      {/* 宏观敏感度 */}
      {showMacro && macroSensitivity && (
        <Chip
          label={getSensitivityLabel()}
          size="small"
          color={getSensitivityColor() as any}
          variant="outlined"
          sx={{ height: 16, fontSize: '9px' }}
        />
      )}

      {/* 删除按钮 */}
      {onRemove && (
        <Tooltip title="移除">
          <IconButton size="small" onClick={handleRemove} sx={{ p: 0.5 }}>
            <Remove fontSize="small" />
          </IconButton>
        </Tooltip>
      )}
    </Box>
  );
};

/**
 * 加载中占位符
 */
export const WatchlistStockItemSkeleton: React.FC = () => (
  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 1.5, py: 1 }}>
    <Skeleton variant="circular" width={20} height={20} />
    <Box sx={{ flex: 1 }}>
      <Skeleton variant="text" width="80%" height={18} />
      <Skeleton variant="text" width="60%" height={14} />
    </Box>
    <Skeleton variant="rounded" width={40} height={16} />
  </Box>
);

/**
 * 空状态占位符
 */
export const WatchlistEmptyState: React.FC<{ message?: string }> = ({ message = '暂无数据' }) => (
  <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', py: 4, px: 2 }}>
    <Avatar sx={{ width: 48, height: 48, bgcolor: 'action.selected', mb: 1 }}>
      <TrendingUp color="disabled" />
    </Avatar>
    <Typography variant="body2" color="text.secondary" align="center">
      {message}
    </Typography>
  </Box>
);
