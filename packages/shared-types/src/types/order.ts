export type OrderSide = 'buy' | 'sell'
export type OrderType = 'limit' | 'market'
export type OrderStatus = 'pending' | 'submitted' | 'partial_filled' | 'filled' | 'cancelled' | 'rejected'

export interface Order {
  id: string
  strategyId: string
  symbol: string
  exchange: 'SH' | 'SZ'
  side: OrderSide
  type: OrderType
  quantity: number
  price?: number
  status: OrderStatus
  filledQuantity: number
  averagePrice?: number
  createdAt: string
  updatedAt: string
}

export interface Trade {
  id: string
  orderId: string
  symbol: string
  exchange: 'SH' | 'SZ'
  side: OrderSide
  quantity: number
  price: number
  commission: number
  timestamp: string
}
