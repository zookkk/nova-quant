import { useState, useCallback } from 'react'
import { Box, Paper, alpha } from '@mui/material'
import type { Decision } from './types'
import { DecisionLogList } from './DecisionLogList'
import { DecisionDetailPanel } from './DecisionDetailPanel'
import './AgentModule.css'

interface AgentModuleProps {
  decisions: Decision[]
}

const enrichedDecisions = (decisions: Decision[]): Decision[] => {
  return decisions.map((d) => ({
    ...d,
    events: d.events || [
      {
        id: `${d.id}-e1`,
        decision_id: d.id,
        event_type: 'context_collected',
        event_phase: 'analyzing',
        payload: { indicators: 12, timeframe: '1d' },
        timestamp: new Date(new Date(d.timestamp).getTime() - 5000).toISOString(),
      },
      {
        id: `${d.id}-e2`,
        decision_id: d.id,
        event_type: 'llm_inference',
        event_phase: 'decided',
        payload: { model: 'gpt-4', tokens: 1250 },
        timestamp: new Date(new Date(d.timestamp).getTime() - 3000).toISOString(),
      },
      {
        id: `${d.id}-e3`,
        decision_id: d.id,
        event_type: 'decision_logged',
        event_phase: 'completed',
        payload: { checksum: 'abc123' },
        timestamp: d.timestamp,
      },
    ],
  }))
}

export const AgentModule: React.FC<AgentModuleProps> = ({
  decisions: propDecisions,
}) => {
  const [decisions] = useState<Decision[]>(() => enrichedDecisions(propDecisions))
  const [selectedDecision, setSelectedDecision] = useState<Decision | null>(null)
  const [filters, setFilters] = useState<Record<string, string>>({})

  const handleSelectDecision = useCallback((decision: Decision) => {
    setSelectedDecision(decision)
  }, [])

  const handleFilterChange = useCallback((newFilters: Record<string, string>) => {
    setFilters(newFilters)
  }, [])

  const filteredDecisions = decisions.filter((d) => {
    if (filters.action && d.action !== filters.action) return false
    if (filters.market_regime && d.market_regime !== filters.market_regime) return false
    if (filters.symbol && !d.symbol.includes(filters.symbol)) return false
    if (filters.min_confidence && d.confidence < parseFloat(filters.min_confidence)) return false
    return true
  })

  return (
    <Box className="agent-module">
      {/* Left Panel: Decision Log List */}
      <Paper
        elevation={0}
        className="agent-module-left"
        sx={{
          background: alpha('#ffffff', 0.5),
          border: '1px solid rgba(255, 255, 255, 0.3)',
        }}
      >
        <DecisionLogList
          decisions={filteredDecisions}
          loading={false}
          error={null}
          onSelectDecision={handleSelectDecision}
          selectedDecisionId={selectedDecision?.id}
          filters={filters}
          onFilterChange={handleFilterChange}
          onLoadMore={() => {}}
          hasMore={false}
        />
      </Paper>

      {/* Right Panel: Detail */}
      <Paper
        elevation={0}
        className="agent-module-right"
        sx={{
          background: alpha('#ffffff', 0.5),
          border: '1px solid rgba(255, 255, 255, 0.3)',
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        <Box sx={{ flex: 1, overflow: 'hidden' }}>
          {selectedDecision ? (
            <DecisionDetailPanel
              decision={selectedDecision}
              onClose={() => setSelectedDecision(null)}
            />
          ) : (
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
              <Box sx={{ color: 'text.secondary' }}>选择一个决策查看详情</Box>
            </Box>
          )}
        </Box>
      </Paper>
    </Box>
  )
}
