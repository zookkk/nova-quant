import './AccountInfo.css'

interface AccountInfoProps {
  initialCapital?: number
  cash?: number
  marketValue?: number
  totalValue?: number
  dailyPnl?: number
  totalPnl?: number
}

export function AccountInfo({
  initialCapital = 100000,
  cash = 50000,
  marketValue = 60000,
  totalValue = 110000,
  dailyPnl = 2000,
  totalPnl = 10000,
}: AccountInfoProps) {
  const positionPct = ((totalValue - cash) / totalValue * 100).toFixed(1)
  const totalReturnPct = ((totalValue - initialCapital) / initialCapital * 100)
  const dailyReturnPct = (dailyPnl / totalValue * 100)
  const totalReturn = totalReturnPct.toFixed(2)
  const dailyReturn = dailyReturnPct.toFixed(2)

  return (
    <div className="account-info">
      <h3>账户信息</h3>

      <div className="account-grid">
        <div className="account-card primary">
          <div className="card-label">总资产</div>
          <div className="card-value">{totalValue.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</div>
        </div>

        <div className="account-card">
          <div className="card-label">可用资金</div>
          <div className="card-value">{cash.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</div>
        </div>

        <div className="account-card">
          <div className="card-label">持仓市值</div>
          <div className="card-value">{marketValue.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</div>
        </div>

        <div className="account-card">
          <div className="card-label">仓位</div>
          <div className="card-value">{positionPct}%</div>
        </div>

        <div className="account-card">
          <div className="card-label">总盈亏</div>
          <div className={`card-value ${totalPnl >= 0 ? 'positive' : 'negative'}`}>
            {totalPnl >= 0 ? '+' : ''}{totalPnl.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
          </div>
        </div>

        <div className="account-card">
          <div className="card-label">总收益率</div>
          <div className={`card-value ${totalReturnPct >= 0 ? 'positive' : 'negative'}`}>
            {totalReturnPct >= 0 ? '+' : ''}{totalReturn}%
          </div>
        </div>

        <div className="account-card">
          <div className="card-label">今日盈亏</div>
          <div className={`card-value ${dailyPnl >= 0 ? 'positive' : 'negative'}`}>
            {dailyPnl >= 0 ? '+' : ''}{dailyPnl.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
          </div>
        </div>

        <div className="account-card">
          <div className="card-label">今日收益</div>
          <div className={`card-value ${dailyReturnPct >= 0 ? 'positive' : 'negative'}`}>
            {dailyReturnPct >= 0 ? '+' : ''}{dailyReturn}%
          </div>
        </div>
      </div>
    </div>
  )
}
