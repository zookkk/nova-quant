import React from 'react'
import { Box, Typography, Chip } from '@mui/material'

export interface Decision {
  id: string
  symbol: string
  action: 'buy' | 'sell' | 'hold'
  quantity?: number
  price?: number
  confidence: number
  timestamp: string
  reasoning: string
}

export interface AgentDecisionTileProps {
  decisions?: Decision[]
  onSymbolSelect?: (symbol: string) => void
}

export const AgentDecisionTile: React.FC<AgentDecisionTileProps> = ({
  decisions = [],
  onSymbolSelect,
}) => {
  const getActionColor = (action: string) => {
    switch (action) {
      case 'buy': return 'var(--color-up)'
      case 'sell': return 'var(--color-down)'
      default: return 'var(--color-text-muted)'
    }
  }

  const getActionLabel = (action: string) => {
    switch (action) {
      case 'buy': return '买入'
      case 'sell': return '卖出'
      default: return '持有'
    }
  }

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp)
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  }

  if (decisions.length === 0) {
    return (
      <Box sx={{ p: 2, height: '100%', display: 'flex', flexDirection: 'column' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2z" />
            <path d="M12 16v-4" />
            <path d="M12 8h.01" />
          </svg>
          <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
            AI 决策日志
          </Typography>
        </Box>
        <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <Typography color="text.secondary">暂无决策数据</Typography>
        </Box>
      </Box>
    )
  }

  return (
    <Box sx={{ p: 2, height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" />
          </svg>
          <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
            AI 决策日志
          </Typography>
        </Box>
        <Chip label={`${decisions.length} 条`} size="small" />
      </Box>

      <Box sx={{ flex: 1, overflow: 'auto' }}>
        {decisions.slice(0, 6).map(decision => (
          <Box
            key={decision.id}
            onClick={() => onSymbolSelect?.(decision.symbol)}
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              py: 1,
              px: 1.5,
              mx: -1.5,
              borderRadius: 1,
              cursor: onSymbolSelect ? 'pointer' : 'default',
              '&:hover': onSymbolSelect ? { bgcolor: 'action.hover' } : undefined,
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
              <Box
                sx={{
                  color: getActionColor(decision.action),
                  bgcolor: `${getActionColor(decision.action)}15`,
                  px: 1,
                  py: 0.5,
                  borderRadius: 1,
                  fontSize: '12px',
                  fontWeight: 600,
                }}
              >
                {getActionLabel(decision.action)}
              </Box>
              <Typography
                variant="body2"
                sx={{
                  fontWeight: 600,
                  color: 'primary.main',
                  cursor: onSymbolSelect ? 'pointer' : 'default',
                }}
                onClick={(e) => {
                  e.stopPropagation()
                  onSymbolSelect?.(decision.symbol)
                }}
              >
                {decision.symbol}
              </Typography>
            </Box>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <Typography variant="body2" sx={{ fontWeight: 600, fontFamily: 'mono' }}>
                {(decision.confidence * 100).toFixed(0)}%
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {formatTime(decision.timestamp)}
              </Typography>
            </Box>
          </Box>
        ))}
      </Box>

      {decisions.length > 6 && (
        <Typography variant="caption" color="text.secondary" sx={{ mt: 1 }}>
          还有 {decisions.length - 6} 条决策...
        </Typography>
      )}
    </Box>
  )
}
