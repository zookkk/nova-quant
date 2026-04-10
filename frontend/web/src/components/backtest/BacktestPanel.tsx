import { useState } from 'react'
import './BacktestPanel.css'

export interface BacktestStrategy {
  id: string
  name: string
  description: string
  createdAt: string
  updatedAt: string
  performance?: {
    totalReturn: number
    annualizedReturn: number
    sharpeRatio: number
    maxDrawdown: number
    winRate: number
    totalTrades: number
  }
}

export interface BacktestResult {
  strategyId: string
  startDate: string
  endDate: string
  initialCapital: number
  finalCapital: number
  totalReturn: number
  annualizedReturn: number
  sharpeRatio: number
  maxDrawdown: number
  totalTrades: number
  winningTrades: number
  winRate: number
  profitFactor: number
  avgWin: number
  avgLoss: number
  equityCurve: { date: string; value: number }[]
  trades: {
    date: string
    symbol: string
    side: 'buy' | 'sell'
    price: number
    quantity: number
    pnl: number
  }[]
}

const MOCK_STRATEGIES: BacktestStrategy[] = [
  {
    id: 'STRAT001',
    name: '双均线策略',
    description: 'MA5金叉MA20买入，死叉卖出',
    createdAt: '2026-03-15',
    updatedAt: '2026-04-08',
    performance: {
      totalReturn: 23.5,
      annualizedReturn: 47.0,
      sharpeRatio: 1.82,
      maxDrawdown: -8.3,
      winRate: 62.5,
      totalTrades: 48,
    },
  },
  {
    id: 'STRAT002',
    name: 'RSI超买超卖',
    description: 'RSI<30买入，RSI>70卖出',
    createdAt: '2026-03-20',
    updatedAt: '2026-04-05',
    performance: {
      totalReturn: 15.2,
      annualizedReturn: 30.4,
      sharpeRatio: 1.35,
      maxDrawdown: -12.1,
      winRate: 55.0,
      totalTrades: 62,
    },
  },
  {
    id: 'STRAT003',
    name: '布林带突破',
    description: '价格突破上轨买入，跌破下轨卖出',
    createdAt: '2026-04-01',
    updatedAt: '2026-04-09',
    performance: undefined,
  },
]

const DEFAULT_CODE = `# 双均线策略
# 策略逻辑：短期均线上穿长期均线时买入，下穿时卖出

def initialize(context):
    """初始化策略"""
    # 设置基准
    set_benchmark('000001.SZ')
    # 设置滑点
    set_slippage(0.002)
    # 设置手续费
    set_commission(0.0003)
    # 选择交易标的
    set_universe(['000001.SZ', '600036.SH', '000002.SZ'])


def handle_data(context, data):
    """每日数据处理"""
    for symbol in context.universe:
        # 获取历史价格
        prices = attribute_history(symbol, 30, '1d', ['close'])

        if len(prices) < 30:
            continue

        close = prices['close'].values
        ma5 = close[-5:].mean()
        ma20 = close[-20:].mean()

        # 获取当前持仓
        position = context.portfolio.positions.get(symbol, 0)

        # 金叉买入
        if ma5 > ma20 and position == 0:
            order_target_percent(symbol, 1.0)

        # 死叉卖出
        elif ma5 < ma20 and position > 0:
            order_target(symbol, 0)
`

export function BacktestPanel() {
  const [strategies] = useState<BacktestStrategy[]>(MOCK_STRATEGIES)
  const [selectedStrategy, setSelectedStrategy] = useState<string | null>(MOCK_STRATEGIES[0].id)
  const [code, setCode] = useState(DEFAULT_CODE)
  const [isRunning, setIsRunning] = useState(false)
  const [result, setResult] = useState<BacktestResult | null>(null)
  const [dateRange, setDateRange] = useState({ start: '2025-04-10', end: '2026-04-10' })
  const [initialCapital, setInitialCapital] = useState(100000)

  const handleRunBacktest = () => {
    setIsRunning(true)
    // Simulate backtest running
    setTimeout(() => {
      setResult({
        strategyId: selectedStrategy || 'NEW',
        startDate: dateRange.start,
        endDate: dateRange.end,
        initialCapital,
        finalCapital: 123500,
        totalReturn: 23.5,
        annualizedReturn: 47.0,
        sharpeRatio: 1.82,
        maxDrawdown: -8.3,
        totalTrades: 48,
        winningTrades: 30,
        winRate: 62.5,
        profitFactor: 2.1,
        avgWin: 1250,
        avgLoss: -580,
        equityCurve: generateEquityCurve(dateRange.start, dateRange.end),
        trades: generateMockTrades(),
      })
      setIsRunning(false)
    }, 2000)
  }

  const generateEquityCurve = (start: string, end: string) => {
    const days = Math.ceil((new Date(end).getTime() - new Date(start).getTime()) / (1000 * 60 * 60 * 24))
    const curve = []
    let value = initialCapital
    for (let i = 0; i <= days; i++) {
      const date = new Date(start)
      date.setDate(date.getDate() + i)
      value = value * (1 + (Math.random() - 0.48) * 0.02)
      curve.push({
        date: date.toISOString().split('T')[0],
        value: Math.round(value * 100) / 100,
      })
    }
    return curve
  }

  const generateMockTrades = () => {
    const symbols = ['000001', '600036', '000002', '600519']
    const trades = []
    for (let i = 0; i < 12; i++) {
      const date = new Date(dateRange.start)
      date.setDate(date.getDate() + Math.floor(Math.random() * 300))
      trades.push({
        date: date.toISOString().split('T')[0],
        symbol: symbols[Math.floor(Math.random() * symbols.length)],
        side: Math.random() > 0.5 ? 'buy' : 'sell' as 'buy' | 'sell',
        price: 10 + Math.random() * 100,
        quantity: Math.ceil(Math.random() * 10) * 100,
        pnl: (Math.random() - 0.4) * 2000,
      })
    }
    return trades.sort((a, b) => a.date.localeCompare(b.date))
  }

  const selectedStrategyData = strategies.find(s => s.id === selectedStrategy)
  void selectedStrategyData

  return (
    <div className="backtest-panel">
      {/* Left: Strategy List */}
      <aside className="strategy-sidebar">
        <div className="sidebar-header">
          <h3>策略管理</h3>
          <button className="new-strat-btn" title="新建策略">+</button>
        </div>
        <div className="strategy-list">
          {strategies.map(strategy => (
            <div
              key={strategy.id}
              className={`strategy-item ${selectedStrategy === strategy.id ? 'active' : ''}`}
              onClick={() => setSelectedStrategy(strategy.id)}
            >
              <div className="strategy-name">{strategy.name}</div>
              <div className="strategy-desc">{strategy.description}</div>
              {strategy.performance && (
                <div className="strategy-mini-stats">
                  <span className={strategy.performance.totalReturn >= 0 ? 'up' : 'down'}>
                    {strategy.performance.totalReturn >= 0 ? '+' : ''}{strategy.performance.totalReturn.toFixed(1)}%
                  </span>
                  <span>Sharpe: {strategy.performance.sharpeRatio.toFixed(2)}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      </aside>

      {/* Center: Code Editor */}
      <div className="editor-section">
        <div className="editor-header">
          <h3>策略代码</h3>
          <div className="editor-actions">
            <button className="action-btn" title="保存">保存</button>
            <button
              className={`run-btn ${isRunning ? 'running' : ''}`}
              onClick={handleRunBacktest}
              disabled={isRunning}
            >
              {isRunning ? '回测中...' : '运行回测'}
            </button>
          </div>
        </div>

        {/* Date Range & Capital Config */}
        <div className="backtest-config">
          <div className="config-group">
            <label>开始日期</label>
            <input
              type="date"
              value={dateRange.start}
              onChange={(e) => setDateRange({ ...dateRange, start: e.target.value })}
            />
          </div>
          <div className="config-group">
            <label>结束日期</label>
            <input
              type="date"
              value={dateRange.end}
              onChange={(e) => setDateRange({ ...dateRange, end: e.target.value })}
            />
          </div>
          <div className="config-group">
            <label>初始资金</label>
            <input
              type="number"
              value={initialCapital}
              onChange={(e) => setInitialCapital(Number(e.target.value))}
              className="capital-input"
            />
          </div>
        </div>

        <div className="code-editor">
          <div className="line-numbers">
            {code.split('\n').map((_, i) => (
              <div key={i}>{i + 1}</div>
            ))}
          </div>
          <textarea
            value={code}
            onChange={(e) => setCode(e.target.value)}
            spellCheck={false}
            className="code-textarea"
          />
        </div>
      </div>

      {/* Right: Results */}
      <aside className="results-section">
        <div className="results-header">
          <h3>回测结果</h3>
        </div>

        {!result && !isRunning && (
          <div className="results-empty">
            <p>点击"运行回测"查看结果</p>
          </div>
        )}

        {isRunning && (
          <div className="results-loading">
            <div className="loading-spinner" />
            <p>回测运行中...</p>
          </div>
        )}

        {result && (
          <div className="results-content">
            {/* Summary Stats */}
            <div className="results-summary">
              <div className="stat-card">
                <div className="stat-label">总收益</div>
                <div className={`stat-value ${result.totalReturn >= 0 ? 'up' : 'down'}`}>
                  {result.totalReturn >= 0 ? '+' : ''}{result.totalReturn.toFixed(2)}%
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-label">年化收益</div>
                <div className={`stat-value ${result.annualizedReturn >= 0 ? 'up' : 'down'}`}>
                  {result.annualizedReturn.toFixed(2)}%
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-label">夏普比率</div>
                <div className="stat-value">{result.sharpeRatio.toFixed(2)}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">最大回撤</div>
                <div className="stat-value down">{result.maxDrawdown.toFixed(2)}%</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">胜率</div>
                <div className="stat-value">{result.winRate.toFixed(1)}%</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">总交易次数</div>
                <div className="stat-value">{result.totalTrades}</div>
              </div>
            </div>

            {/* Equity Curve Placeholder */}
            <div className="equity-chart">
              <div className="chart-title">收益曲线</div>
              <div className="chart-placeholder">
                <svg viewBox="0 0 400 150" className="equity-svg">
                  <polyline
                    fill="none"
                    stroke="var(--color-up)"
                    strokeWidth="2"
                    points={result.equityCurve.map((p, i) => {
                      const x = (i / (result.equityCurve.length - 1)) * 400
                      const minVal = Math.min(...result.equityCurve.map(v => v.value))
                      const maxVal = Math.max(...result.equityCurve.map(v => v.value))
                      const y = 150 - ((p.value - minVal) / (maxVal - minVal)) * 130 - 10
                      return `${x},${y}`
                    }).join(' ')}
                  />
                  <line x1="0" y1="75" x2="400" y2="75" stroke="var(--color-border)" strokeDasharray="4,4" />
                </svg>
              </div>
            </div>

            {/* Trade List */}
            <div className="trade-history">
              <div className="section-title">交易记录</div>
              <table className="trade-table">
                <thead>
                  <tr>
                    <th>日期</th>
                    <th>代码</th>
                    <th>方向</th>
                    <th>价格</th>
                    <th>数量</th>
                    <th>盈亏</th>
                  </tr>
                </thead>
                <tbody>
                  {result.trades.map((trade, i) => (
                    <tr key={i}>
                      <td>{trade.date.slice(5)}</td>
                      <td className="symbol">{trade.symbol}</td>
                      <td className={`side ${trade.side}`}>{trade.side === 'buy' ? '买入' : '卖出'}</td>
                      <td className="num">{trade.price.toFixed(2)}</td>
                      <td className="num">{trade.quantity}</td>
                      <td className={`num ${trade.pnl >= 0 ? 'up' : 'down'}`}>
                        {trade.pnl >= 0 ? '+' : ''}{trade.pnl.toFixed(0)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </aside>
    </div>
  )
}
