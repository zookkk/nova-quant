import { useState } from 'react'
import './OrderHistory.css'

export interface OrderRecord {
  orderId: string
  symbol: string
  exchange: string
  name: string
  side: 'buy' | 'sell'
  orderType: 'limit' | 'market'
  price: number
  quantity: number
  filledQuantity: number
  status: 'pending' | 'partial' | 'filled' | 'cancelled' | 'rejected'
  createdAt: string
  updatedAt: string
}

export interface TradeRecord {
  tradeId: string
  orderId: string
  symbol: string
  exchange: string
  name: string
  side: 'buy' | 'sell'
  price: number
  quantity: number
  amount: number
  commission: number
  tradedAt: string
}

interface OrderHistoryProps {
  orders?: OrderRecord[]
  trades?: TradeRecord[]
  onCancelOrder?: (orderId: string) => void
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr)
  const month = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const hours = String(d.getHours()).padStart(2, '0')
  const minutes = String(d.getMinutes()).padStart(2, '0')
  return `${month}-${day} ${hours}:${minutes}`
}

// Mock data
const MOCK_ORDERS: OrderRecord[] = [
  { orderId: 'ORD001', symbol: '000001', exchange: 'SZ', name: '平安银行', side: 'buy', orderType: 'limit', price: 11.20, quantity: 1000, filledQuantity: 1000, status: 'filled', createdAt: '2026-04-10T09:35:00', updatedAt: '2026-04-10T09:35:12' },
  { orderId: 'ORD002', symbol: '600036', exchange: 'SH', name: '招商银行', side: 'buy', orderType: 'limit', price: 34.50, quantity: 500, filledQuantity: 500, status: 'filled', createdAt: '2026-04-10T10:12:00', updatedAt: '2026-04-10T10:12:08' },
  { orderId: 'ORD003', symbol: '000002', exchange: 'SZ', name: '万科A', side: 'sell', orderType: 'limit', price: 8.50, quantity: 1000, filledQuantity: 0, status: 'pending', createdAt: '2026-04-10T11:30:00', updatedAt: '2026-04-10T11:30:00' },
  { orderId: 'ORD004', symbol: '600519', exchange: 'SH', name: '贵州茅台', side: 'buy', orderType: 'limit', price: 1680.00, quantity: 100, filledQuantity: 50, status: 'partial', createdAt: '2026-04-10T13:45:00', updatedAt: '2026-04-10T14:02:00' },
]

const MOCK_TRADES: TradeRecord[] = [
  { tradeId: 'TRD001', orderId: 'ORD001', symbol: '000001', exchange: 'SZ', name: '平安银行', side: 'buy', price: 11.20, quantity: 1000, amount: 11200, commission: 5.6, tradedAt: '2026-04-10T09:35:12' },
  { tradeId: 'TRD002', orderId: 'ORD002', symbol: '600036', exchange: 'SH', name: '招商银行', side: 'buy', price: 34.50, quantity: 500, amount: 17250, commission: 8.63, tradedAt: '2026-04-10T10:12:08' },
  { tradeId: 'TRD003', orderId: 'ORD004', symbol: '600519', exchange: 'SH', name: '贵州茅台', side: 'buy', price: 1680.00, quantity: 50, amount: 84000, commission: 42, tradedAt: '2026-04-10T14:02:00' },
]

export function OrderHistory({ orders = MOCK_ORDERS, trades = MOCK_TRADES, onCancelOrder }: OrderHistoryProps) {
  const [activeTab, setActiveTab] = useState<'orders' | 'trades'>('orders')
  const [statusFilter, setStatusFilter] = useState<'all' | OrderRecord['status']>('all')

  const filteredOrders = statusFilter === 'all'
    ? orders
    : orders.filter(o => o.status === statusFilter)

  const statusLabels: Record<OrderRecord['status'], string> = {
    pending: '待成交',
    partial: '部分成交',
    filled: '已成交',
    cancelled: '已撤单',
    rejected: '已拒绝',
  }

  const statusColors: Record<OrderRecord['status'], string> = {
    pending: 'var(--color-warning)',
    partial: 'var(--color-info)',
    filled: 'var(--color-success)',
    cancelled: 'var(--color-text-muted)',
    rejected: 'var(--color-error)',
  }

  return (
    <div className="order-history">
      <div className="panel-header">
        <h3>委托与成交</h3>
        <div className="tab-selector">
          <button
            className={`tab-btn ${activeTab === 'orders' ? 'active' : ''}`}
            onClick={() => setActiveTab('orders')}
          >
            委托
          </button>
          <button
            className={`tab-btn ${activeTab === 'trades' ? 'active' : ''}`}
            onClick={() => setActiveTab('trades')}
          >
            成交
          </button>
        </div>
      </div>

      {activeTab === 'orders' && (
        <>
          <div className="filter-bar">
            <span className="filter-label">状态</span>
            {(['all', 'pending', 'partial', 'filled', 'cancelled'] as const).map(status => (
              <button
                key={status}
                className={`filter-btn ${statusFilter === status ? 'active' : ''}`}
                onClick={() => setStatusFilter(status)}
              >
                {status === 'all' ? '全部' : statusLabels[status]}
              </button>
            ))}
          </div>
          <div className="table-wrapper">
            <table className="history-table">
              <thead>
                <tr>
                  <th>委托编号</th>
                  <th>代码</th>
                  <th>名称</th>
                  <th>方向</th>
                  <th>类型</th>
                  <th>价格</th>
                  <th>数量</th>
                  <th>成交</th>
                  <th>状态</th>
                  <th>时间</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                {filteredOrders.map(order => (
                  <tr key={order.orderId}>
                    <td className="order-id">{order.orderId}</td>
                    <td>
                      <span className="symbol-code">{order.symbol}</span>
                      <span className="exchange-tag">{order.exchange}</span>
                    </td>
                    <td className="symbol-name">{order.name}</td>
                    <td className={`side ${order.side}`}>
                      {order.side === 'buy' ? '买入' : '卖出'}
                    </td>
                    <td>{order.orderType === 'limit' ? '限价' : '市价'}</td>
                    <td className="num">{order.price.toFixed(2)}</td>
                    <td className="num">{order.quantity.toLocaleString()}</td>
                    <td className="num">
                      {order.filledQuantity}/{order.quantity}
                    </td>
                    <td>
                      <span
                        className="status-badge"
                        style={{ color: statusColors[order.status] }}
                      >
                        {statusLabels[order.status]}
                      </span>
                    </td>
                    <td className="time">{formatDate(order.createdAt)}</td>
                    <td>
                      {(order.status === 'pending' || order.status === 'partial') && (
                        <button
                          className="cancel-btn"
                          onClick={() => onCancelOrder?.(order.orderId)}
                        >
                          撤单
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filteredOrders.length === 0 && (
              <div className="empty-message">暂无委托记录</div>
            )}
          </div>
        </>
      )}

      {activeTab === 'trades' && (
        <div className="table-wrapper">
          <table className="history-table">
            <thead>
              <tr>
                <th>成交编号</th>
                <th>委托编号</th>
                <th>代码</th>
                <th>名称</th>
                <th>方向</th>
                <th>成交价</th>
                <th>成交量</th>
                <th>成交金额</th>
                <th>手续费</th>
                <th>时间</th>
              </tr>
            </thead>
            <tbody>
              {trades.map(trade => (
                <tr key={trade.tradeId}>
                  <td className="order-id">{trade.tradeId}</td>
                  <td className="order-id">{trade.orderId}</td>
                  <td>
                    <span className="symbol-code">{trade.symbol}</span>
                    <span className="exchange-tag">{trade.exchange}</span>
                  </td>
                  <td className="symbol-name">{trade.name}</td>
                  <td className={`side ${trade.side}`}>
                    {trade.side === 'buy' ? '买入' : '卖出'}
                  </td>
                  <td className="num">{trade.price.toFixed(2)}</td>
                  <td className="num">{trade.quantity.toLocaleString()}</td>
                  <td className="num">{trade.amount.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</td>
                  <td className="num">{trade.commission.toFixed(2)}</td>
                  <td className="time">{formatDate(trade.tradedAt)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {trades.length === 0 && (
            <div className="empty-message">暂无成交记录</div>
          )}
        </div>
      )}
    </div>
  )
}
