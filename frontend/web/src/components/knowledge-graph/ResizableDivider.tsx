/**
 * 可拖拽分隔栏组件
 *
 * 用于自选股视图中左右分栏的拖拽调整
 */
import React, { useState, useCallback, useRef, useEffect } from 'react';
import { Box, styled } from '@mui/material';

interface ResizableDividerProps {
  /** 初始宽度（左侧面板宽度，像素） */
  initialWidth: number;
  /** 最小宽度 */
  minWidth?: number;
  /** 最大宽度 */
  maxWidth?: number;
  /** 总宽度 */
  totalWidth: number;
  /** 宽度变化回调 */
  onWidthChange: (width: number) => void;
  /** 分隔栏样式 */
  dividerWidth?: number;
}

const DividerHandle = styled(Box)(({ theme }) => ({
  width: 6,
  cursor: 'col-resize',
  backgroundColor: theme.palette.action.selected,
  transition: 'background-color 0.2s',
  '&:hover': {
    backgroundColor: theme.palette.primary.main,
  },
  '&.dragging': {
    backgroundColor: theme.palette.primary.main,
  },
}));

export const ResizableDivider: React.FC<ResizableDividerProps> = ({
  initialWidth,
  minWidth = 200,
  maxWidth,
  totalWidth,
  onWidthChange,
  dividerWidth = 6,
}) => {
  const [width, setWidth] = useState(initialWidth);
  const [isDragging, setIsDragging] = useState(false);
  const startX = useRef(0);
  const startWidth = useRef(0);
  const containerRef = useRef<HTMLDivElement>(null);

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    startX.current = e.clientX;
    startWidth.current = width;
    setIsDragging(true);
  }, [width]);

  const handleMouseMove = useCallback((e: MouseEvent) => {
    if (!isDragging) return;

    const delta = e.clientX - startX.current;
    let newWidth = startWidth.current + delta;

    // 限制最小/最大宽度
    newWidth = Math.max(minWidth, newWidth);
    if (maxWidth) {
      newWidth = Math.min(maxWidth, newWidth);
    }
    // 也不能超过总宽度减去右侧最小宽度
    newWidth = Math.min(newWidth, totalWidth - minWidth - dividerWidth);

    setWidth(newWidth);
    onWidthChange(newWidth);
  }, [isDragging, minWidth, maxWidth, totalWidth, dividerWidth, onWidthChange]);

  const handleMouseUp = useCallback(() => {
    setIsDragging(false);
  }, []);

  useEffect(() => {
    if (isDragging) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
      return () => {
        document.removeEventListener('mousemove', handleMouseMove);
        document.removeEventListener('mouseup', handleMouseUp);
      };
    }
  }, [isDragging, handleMouseMove, handleMouseUp]);

  useEffect(() => {
    if (initialWidth !== width) {
      setWidth(initialWidth);
    }
  }, [initialWidth]);

  return (
    <Box
      ref={containerRef}
      sx={{
        display: 'flex',
        alignItems: 'stretch',
        height: '100%',
      }}
    >
      <DividerHandle
        className={isDragging ? 'dragging' : ''}
        onMouseDown={handleMouseDown}
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        {isDragging && (
          <Box
            sx={{
              width: 2,
              height: 32,
              borderRadius: 1,
              bgcolor: 'primary.main',
            }}
          />
        )}
      </DividerHandle>
    </Box>
  );
};
