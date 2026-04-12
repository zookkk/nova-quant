import { useState, useCallback } from 'react'
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  Grid,
  Paper,
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Chip,
  useTheme,
  alpha,
  Tab,
  Tabs,
} from '@mui/material'
import {
  BarChart as ChartIcon,
  SmartToy as AIIcon,
  AccountBalanceWallet as WalletIcon,
  Assessment as AssessmentIcon,
  Security as SecurityIcon,
  Settings as SettingsIcon,
  AccountTree as GraphIcon,
} from '@mui/icons-material'
import type { MarketRegime } from './components/chart/MarketRegimeBadge'
import { MarketRegimeBadge } from './components/chart/MarketRegimeBadge'
import type { Decision } from './components/agent/types'
import { AgentModule } from './components/agent/AgentModule'
import { PositionList } from './components/monitoring/PositionList'
import { OrderHistory } from './components/monitoring/OrderHistory'
import { KlineChart } from './components/chart/KlineChart'
import { Watchlist } from './components/watchlist/Watchlist'
import { StockSearch } from './components/stock-search/StockSearch'
import { MarketBoard } from './components/market/MarketBoard'
import { WatchlistPanel, StockKnowledgeGraph, GlobalKnowledgeGraph } from './components/knowledge-graph'
import { useMarketData } from './hooks/useMarketData'

type TimeFrame = '1d' | '1w' | '1M' | '3M' | '6M' | '1y' | 'all'
type ViewMode = 'overview' | 'trade' | 'backtest' | 'risk' | 'agent' | 'graph'
type GraphTab = 'stock' | 'global'
type TradingMode = 'simulation' | 'live'

const sampleDecisions: Decision[] = [
  {
    id: '1',
    strategy_id: 'strat-1',
    strategy_name: '趋势跟随策略',
    symbol: '000001',
    exchange: 'SZ',
    action: 'buy',
    quantity: 1000,
    price_limit: '11.20',
    confidence: 0.85,
    timestamp: new Date(Date.now() - 3600000).toISOString(),
    reasoning: '均线金叉，RSI进入多头区间',
    market_regime: 'trending_up',
    regime_confidence: 0.82,
    execution_status: 'pending',
    created_at: new Date(Date.now() - 3600000).toISOString(),
    adjustments: {
      '技术指标': 1.1,
      '市场环境': 1.05,
    },
  },
  {
    id: '2',
    strategy_id: 'strat-1',
    strategy_name: '趋势跟随策略',
    symbol: '600036',
    exchange: 'SH',
    action: 'hold',
    quantity: null,
    price_limit: null,
    confidence: 0.72,
    timestamp: new Date(Date.now() - 7200000).toISOString(),
    reasoning: '趋势延续，继续持有',
    market_regime: 'trending_up',
    regime_confidence: 0.75,
    execution_status: 'completed',
    created_at: new Date(Date.now() - 7200000).toISOString(),
  },
  {
    id: '3',
    strategy_id: 'strat-1',
    strategy_name: '趋势跟随策略',
    symbol: '000002',
    exchange: 'SZ',
    action: 'sell',
    quantity: 500,
    price_limit: '15.80',
    confidence: 0.78,
    timestamp: new Date(Date.now() - 10800000).toISOString(),
    reasoning: '触及止盈线，建议减仓',
    market_regime: 'ranging',
    regime_confidence: 0.68,
    execution_status: 'completed',
    created_at: new Date(Date.now() - 10800000).toISOString(),
    adjustments: {
      '止盈信号': 1.15,
      '成交量': 0.95,
    },
  },
]

const sampleMarketRegime: MarketRegime = {
  regime: 'trending_up',
  confidence: 0.82,
  timestamp: new Date().toISOString(),
}

const samplePositions = [
  {
    symbol: '000001',
    exchange: 'SZ',
    name: '平安银行',
    quantity: 1000,
    available: 1000,
    averageCost: 10.50,
    currentPrice: 11.20,
    marketValue: 11200,
    pnl: 700,
    pnlPercent: 6.67,
  },
  {
    symbol: '600036',
    exchange: 'SH',
    name: '招商银行',
    quantity: 500,
    available: 500,
    averageCost: 32.00,
    currentPrice: 34.50,
    marketValue: 17250,
    pnl: 1250,
    pnlPercent: 7.81,
  },
]

const navItems = [
  {
    id: 'overview',
    label: '行情概览',
    icon: <ChartIcon />,
  },
  {
    id: 'trade',
    label: '交易',
    icon: <WalletIcon />,
  },
  {
    id: 'backtest',
    label: '回测',
    icon: <AssessmentIcon />,
  },
  {
    id: 'risk',
    label: '风控',
    icon: <SecurityIcon />,
  },
  {
    id: 'agent',
    label: 'Agent',
    icon: <AIIcon />,
  },
  {
    id: 'graph',
    label: '知识图谱',
    icon: <GraphIcon />,
  },
]

const timeFrames: TimeFrame[] = ['1d', '1w', '1M', '3M', '6M', '1y', 'all']

function App() {
  const theme = useTheme()

  const [selectedSymbol, setSelectedSymbol] = useState<{
    symbol: string
    exchange: string
    name: string
  } | null>(null)
  const [timeFrame, setTimeFrame] = useState<TimeFrame>('3M')
  const [activeView, setActiveView] = useState<ViewMode>('overview')
  const [graphTab, setGraphTab] = useState<GraphTab>('stock')
  const tradingMode: TradingMode = 'simulation'

  const { data: ohlcvData, loading, error } = useMarketData(
    selectedSymbol?.symbol || '',
    selectedSymbol?.exchange || '',
    getDateRange(timeFrame).start,
    getDateRange(timeFrame).end
  )

  const handleSymbolSelect = useCallback(
    (symbol: string, exchange: string, name: string) => {
      setSelectedSymbol({ symbol, exchange, name })
    },
    []
  )

  const formatDateRange = () => {
    const { start, end } = getDateRange(timeFrame)
    return `${start} ~ ${end}`
  }

  const sidebarWidth = 200

  return (
    <Box sx={{ height: '100vh', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      {/* Top App Bar */}
      <AppBar
        position="static"
        elevation={0}
        sx={{
          background: alpha('#ffffff', 0.6),
          backdropFilter: 'blur(16px)',
          borderBottom: '1px solid rgba(255, 255, 255, 0.5)',
        }}
      >
        <Toolbar>
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center' }}>
            <Box sx={{ maxWidth: 320, width: '100%' }}>
              <StockSearch onSymbolSelect={handleSymbolSelect} />
            </Box>
          </Box>

          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Box
              sx={{
                display: 'flex',
                gap: 0.5,
                background: alpha('#ffffff', 0.1),
                p: 0.5,
                borderRadius: 2,
                border: '1px solid rgba(255, 255, 255, 0.15)',
              }}
            >
              {timeFrames.map((tf) => (
                <Chip
                  key={tf}
                  label={tf}
                  size="small"
                  onClick={() => setTimeFrame(tf)}
                  sx={{
                    minWidth: 36,
                    fontWeight: timeFrame === tf ? 600 : 400,
                    background: timeFrame === tf ? 'primary.main' : 'transparent',
                    color: timeFrame === tf ? 'common.white' : 'text.secondary',
                    '&:hover': {
                      background: timeFrame === tf ? 'primary.dark' : alpha('#ffffff', 0.2),
                    },
                  }}
                />
              ))}
            </Box>
            <Typography variant="caption" color="text.secondary" sx={{ fontFamily: 'mono' }}>
              {formatDateRange()}
            </Typography>
          </Box>

          <Box sx={{ flex: 1, display: 'flex', justifyContent: 'flex-end', gap: 2, alignItems: 'center' }}>
            <Chip
              icon={
                <Box
                  sx={{
                    width: 6,
                    height: 6,
                    borderRadius: '50%',
                    bgcolor: tradingMode === 'simulation' ? 'success.main' : 'warning.main',
                  }}
                />
              }
              label={tradingMode === 'simulation' ? '模拟' : '实盘'}
              size="small"
              sx={{
                background: alpha('#ffffff', 0.1),
                border: '1px solid rgba(255, 255, 255, 0.2)',
              }}
            />
            {selectedSymbol && (
              <Chip
                label={`${selectedSymbol.symbol}.${selectedSymbol.exchange}`}
                size="small"
                sx={{
                  fontWeight: 700,
                  background: alpha('#ffffff', 0.2),
                  border: '1px solid rgba(255, 255, 255, 0.25)',
                }}
              />
            )}
          </Box>
        </Toolbar>
      </AppBar>

      {/* Main Layout */}
      <Box sx={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* Navigation Drawer */}
        <Drawer
          variant="permanent"
          sx={{
            width: sidebarWidth,
            flexShrink: 0,
            '& .MuiDrawer-paper': {
              width: sidebarWidth,
              boxSizing: 'border-box',
              background: alpha('#ffffff', 0.6),
              backdropFilter: 'blur(16px)',
              borderRight: '1px solid rgba(59, 130, 246, 0.15)',
              display: 'flex',
              flexDirection: 'column',
            },
          }}
        >
          <Box sx={{ p: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
            <Box
              sx={{
                width: 36,
                height: 36,
                borderRadius: 1.5,
                background: 'linear-gradient(135deg, #3b82f6, #6366f1)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'white',
              }}
            >
              <AssessmentIcon fontSize="small" />
            </Box>
            <Typography variant="h6" sx={{ fontWeight: 700 }}>
              Quant
            </Typography>
          </Box>

          <List sx={{ flex: 1 }}>
            {navItems.map((item) => (
              <ListItem key={item.id} disablePadding>
                <ListItemButton
                  selected={activeView === item.id}
                  onClick={() => setActiveView(item.id as ViewMode)}
                  sx={{
                    py: 1.5,
                    px: 2,
                    borderRadius: 1,
                    mx: 1,
                    '&.Mui-selected': {
                      background: alpha(theme.palette.primary.main, 0.12),
                      color: 'primary.main',
                      fontWeight: 600,
                      '&:hover': {
                        background: alpha(theme.palette.primary.main, 0.16),
                      },
                    },
                    '&:hover': {
                      background: alpha('#ffffff', 0.1),
                    },
                  }}
                >
                  <ListItemIcon sx={{ minWidth: 36, color: 'inherit' }}>
                    {item.icon}
                  </ListItemIcon>
                  <ListItemText primary={item.label} />
                </ListItemButton>
              </ListItem>
            ))}
          </List>

          <List>
            <ListItem disablePadding>
              <ListItemButton
                sx={{
                  py: 1.5,
                  px: 2,
                  borderRadius: 1,
                  mx: 1,
                  '&:hover': {
                    background: alpha('#ffffff', 0.1),
                  },
                }}
              >
                <ListItemIcon sx={{ minWidth: 36 }}>
                  <SettingsIcon />
                </ListItemIcon>
                <ListItemText primary="设置" />
              </ListItemButton>
            </ListItem>
          </List>
        </Drawer>

        {/* Bento Grid Content */}
        <Box
          sx={{
            flex: 1,
            overflow: 'hidden',
            display: 'flex',
            flexDirection: 'column',
          }}
        >
          <Grid
            container
            spacing={2}
            sx={{
              flex: 1,
              overflow: 'auto',
              p: 2,
            }}
          >
            {activeView === 'overview' && (
              <>
                {/* K-line Chart - 2x2 tile */}
                <Grid size={{ xs: 12, md: 6 }}>
                  <Paper
                    elevation={0}
                    sx={{
                      height: '100%',
                      display: 'flex',
                      flexDirection: 'column',
                      overflow: 'hidden',
                    }}
                  >
                    <Box
                      sx={{
                        p: 2,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        borderBottom: '1px solid rgba(255, 255, 255, 0.15)',
                      }}
                    >
                      <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                        {selectedSymbol
                          ? `${selectedSymbol.name} (${selectedSymbol.symbol})`
                          : 'K线图表'}
                      </Typography>
                      {selectedSymbol && <MarketRegimeBadge regime={sampleMarketRegime} />}
                    </Box>
                    <Box sx={{ flex: 1, p: 2, overflow: 'hidden' }}>
                      {loading ? (
                        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
                          <Typography color="text.secondary">Loading chart data...</Typography>
                        </Box>
                      ) : error ? (
                        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
                          <Typography color="error">Error: {error}</Typography>
                        </Box>
                      ) : selectedSymbol ? (
                        <KlineChart
                          data={ohlcvData}
                          height={400}
                          showMA={true}
                          showVOL={true}
                          showMACD={true}
                          showBOLL={false}
                        />
                      ) : (
                        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
                          <Typography color="text.secondary">
                            从自选股或搜索栏选择一只股票开始
                          </Typography>
                        </Box>
                      )}
                    </Box>
                  </Paper>
                </Grid>

                {/* Watchlist - 1x2 tile */}
                <Grid size={{ xs: 12, md: 3 }}>
                  <Paper
                    elevation={0}
                    sx={{
                      height: '100%',
                      display: 'flex',
                      flexDirection: 'column',
                      overflow: 'hidden',
                    }}
                  >
                    <Box
                      sx={{
                        p: 2,
                        borderBottom: '1px solid rgba(255, 255, 255, 0.15)',
                      }}
                    >
                      <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                        自选股
                      </Typography>
                    </Box>
                    <Box sx={{ flex: 1, overflow: 'auto', p: 1 }}>
                      <Watchlist
                        onSymbolSelect={(symbol, exchange) => {
                          handleSymbolSelect(symbol, exchange, `${symbol}.${exchange}`)
                        }}
                      />
                    </Box>
                  </Paper>
                </Grid>

                {/* Market Board - 1x1 tile */}
                <Grid size={{ xs: 12, md: 3 }}>
                  <Paper
                    elevation={0}
                    sx={{
                      height: '100%',
                      display: 'flex',
                      flexDirection: 'column',
                      overflow: 'hidden',
                    }}
                  >
                    <Box
                      sx={{
                        p: 2,
                        borderBottom: '1px solid rgba(255, 255, 255, 0.15)',
                      }}
                    >
                      <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                        行情榜
                      </Typography>
                    </Box>
                    <Box sx={{ flex: 1, overflow: 'auto', p: 1 }}>
                      <MarketBoard
                        onSymbolSelect={(symbol, exchange) => {
                          handleSymbolSelect(symbol, exchange, `${symbol}.${exchange}`)
                        }}
                      />
                    </Box>
                  </Paper>
                </Grid>
              </>
            )}

            {activeView === 'trade' && (
              <>
                {/* Positions - 2x1 tile */}
                <Grid size={{ xs: 12, md: 6 }}>
                  <Paper
                    elevation={0}
                    sx={{
                      height: '100%',
                      display: 'flex',
                      flexDirection: 'column',
                      overflow: 'hidden',
                    }}
                  >
                    <Box
                      sx={{
                        p: 2,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        borderBottom: '1px solid rgba(255, 255, 255, 0.15)',
                      }}
                    >
                      <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                        持仓
                      </Typography>
                      <Chip label={samplePositions.length} size="small" />
                    </Box>
                    <Box sx={{ flex: 1, overflow: 'auto', p: 1 }}>
                      <PositionList positions={samplePositions} />
                    </Box>
                  </Paper>
                </Grid>

                {/* Order History - 2x1 tile */}
                <Grid size={{ xs: 12, md: 6 }}>
                  <Paper
                    elevation={0}
                    sx={{
                      height: '100%',
                      display: 'flex',
                      flexDirection: 'column',
                      overflow: 'hidden',
                    }}
                  >
                    <Box
                      sx={{
                        p: 2,
                        borderBottom: '1px solid rgba(255, 255, 255, 0.15)',
                      }}
                    >
                      <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                        委托历史
                      </Typography>
                    </Box>
                    <Box sx={{ flex: 1, overflow: 'auto', p: 1 }}>
                      <OrderHistory
                        onCancelOrder={(orderId) => {
                          console.log('Cancel order:', orderId)
                          alert(`委托 ${orderId} 已撤销`)
                        }}
                      />
                    </Box>
                  </Paper>
                </Grid>
              </>
            )}

            {activeView === 'backtest' && (
              <Grid size={{ xs: 12 }}>
                <Paper
                  elevation={0}
                  sx={{
                    height: '100%',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    p: 4,
                  }}
                >
                  <Typography color="text.secondary">
                    回测功能开发中...
                  </Typography>
                </Paper>
              </Grid>
            )}

            {activeView === 'risk' && (
              <Grid size={{ xs: 12 }}>
                <Paper
                  elevation={0}
                  sx={{
                    height: '100%',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    p: 4,
                  }}
                >
                  <Typography color="text.secondary">
                    风控功能开发中...
                  </Typography>
                </Paper>
              </Grid>
            )}

            {activeView === 'agent' && (
              <Grid size={{ xs: 12 }}>
                <Paper
                  elevation={0}
                  sx={{
                    height: '100%',
                    overflow: 'hidden',
                  }}
                >
                  <AgentModule
                    decisions={sampleDecisions}
                  />
                </Paper>
              </Grid>
            )}

            {activeView === 'graph' && (
              <Grid size={{ xs: 12 }}>
                <Paper
                  elevation={0}
                  sx={{
                    height: '100%',
                    overflow: 'hidden',
                    display: 'flex',
                    flexDirection: 'column',
                  }}
                >
                  {/* Tab bar */}
                  <Tabs
                    value={graphTab}
                    onChange={(_, v) => setGraphTab(v)}
                    sx={{ borderBottom: 1, borderColor: 'divider' }}
                  >
                    <Tab label="个股图谱" value="stock" />
                    <Tab label="全局图谱" value="global" />
                  </Tabs>

                  {/* Tab content */}
                  <Box sx={{ flex: 1, overflow: 'hidden', display: 'flex' }}>
                    {graphTab === 'stock' ? (
                      <>
                        {/* 左侧自选栏 */}
                        <Box sx={{ width: 280, flexShrink: 0, borderRight: 1, borderColor: 'divider' }}>
                          <WatchlistPanel
                            onStockSelect={(symbol, exchange, name) => {
                              setSelectedSymbol({ symbol, exchange, name });
                            }}
                            selectedSymbol={selectedSymbol?.symbol}
                          />
                        </Box>
                        {/* 右侧个股图谱 */}
                        <Box sx={{ flex: 1, overflow: 'hidden' }}>
                          {selectedSymbol ? (
                            <StockKnowledgeGraph
                              symbol={selectedSymbol.symbol}
                              exchange={selectedSymbol.exchange}
                              name={selectedSymbol.name}
                              onNodeSelect={(symbol) => {
                                setSelectedSymbol({ ...selectedSymbol, symbol });
                              }}
                            />
                          ) : (
                            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
                              <Typography color="text.secondary">
                                请先从自选栏或搜索栏选择一只股票
                              </Typography>
                            </Box>
                          )}
                        </Box>
                      </>
                    ) : (
                      /* 全局图谱 */
                      <Box sx={{ flex: 1, overflow: 'hidden' }}>
                        <GlobalKnowledgeGraph
                          onStockSelect={(symbol) => {
                            handleSymbolSelect(symbol, 'SH', symbol);
                            setGraphTab('stock');
                          }}
                        />
                      </Box>
                    )}
                  </Box>
                </Paper>
              </Grid>
            )}
          </Grid>
        </Box>
      </Box>

      {/* Status Bar */}
      <Box
        sx={{
          height: 28,
          background: alpha('#ffffff', 0.5),
          backdropFilter: 'blur(16px)',
          borderTop: '1px solid rgba(59, 130, 246, 0.1)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          px: 3,
          fontSize: '11px',
          fontFamily: 'mono',
          color: 'text.secondary',
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <Box
              sx={{
                width: 6,
                height: 6,
                borderRadius: '50%',
                bgcolor: 'success.main',
                boxShadow: '0 0 6px rgba(22, 163, 74, 0.4)',
              }}
            />
            已连接
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <Box
              sx={{
                width: 6,
                height: 6,
                borderRadius: '50%',
                bgcolor: 'success.main',
                animation: 'pulse 2s ease-in-out infinite',
              }}
            />
            交易中
          </Box>
        </Box>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          {new Date().toLocaleString('zh-CN', { hour12: false })}
          v2.0.0
        </Box>
      </Box>
    </Box>
  )
}

function getDateRange(timeFrame: TimeFrame): { start: string; end: string } {
  const end = new Date()
  const start = new Date()

  switch (timeFrame) {
    case '1d':
      start.setDate(start.getDate() - 1)
      break
    case '1w':
      start.setDate(start.getDate() - 7)
      break
    case '1M':
      start.setMonth(start.getMonth() - 1)
      break
    case '3M':
      start.setMonth(start.getMonth() - 3)
      break
    case '6M':
      start.setMonth(start.getMonth() - 6)
      break
    case '1y':
      start.setFullYear(start.getFullYear() - 1)
      break
    case 'all':
      start.setFullYear(start.getFullYear() - 10)
      break
  }

  return {
    start: start.toISOString().split('T')[0],
    end: end.toISOString().split('T')[0],
  }
}

export default App
