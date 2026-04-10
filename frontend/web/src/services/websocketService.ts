import { useEffect, useRef, useCallback } from 'react'

interface WebSocketMessage {
  type: 'heartbeat' | 'market_data'
  symbol?: string
  time?: string
  [key: string]: unknown
}

type MessageHandler = (message: WebSocketMessage) => void

class WebSocketService {
  private ws: WebSocket | null = null
  private reconnectInterval = 3000
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private handlers: Set<MessageHandler> = new Set()
  private subscriptions: Set<string> = new Set()

  connect(symbols: string[]) {
    const baseUrl = import.meta.env.VITE_WS_URL || window.location.origin.replace('http', 'ws')
    const url = `${baseUrl}/api/ws/market/realtime?symbols=${symbols.join(',')}`

    this.ws = new WebSocket(url)

    this.ws.onopen = () => {
      console.log('WebSocket connected')
      this.subscriptions.forEach((symbol) => {
        this.send({ action: 'subscribe', symbol })
      })
    }

    this.ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data) as WebSocketMessage
        this.handlers.forEach((handler) => handler(message))
      } catch (e) {
        console.error('Failed to parse WebSocket message:', e)
      }
    }

    this.ws.onclose = () => {
      console.log('WebSocket closed, reconnecting...')
      this.reconnect(symbols)
    }

    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }
  }

  private reconnect(symbols: string[]) {
    if (this.reconnectTimer) return
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null
      this.connect(symbols)
    }, this.reconnectInterval)
  }

  disconnect() {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
  }

  send(message: object) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message))
    }
  }

  subscribe(symbol: string) {
    this.subscriptions.add(symbol)
    this.send({ action: 'subscribe', symbol })
  }

  unsubscribe(symbol: string) {
    this.subscriptions.delete(symbol)
    this.send({ action: 'unsubscribe', symbol })
  }

  onMessage(handler: MessageHandler) {
    this.handlers.add(handler)
    return () => this.handlers.delete(handler)
  }
}

export const wsService = new WebSocketService()

export function useWebSocket(symbols: string[], onMessage?: MessageHandler) {
  const onMessageRef = useRef(onMessage)
  onMessageRef.current = onMessage

  useEffect(() => {
    if (symbols.length === 0) return

    wsService.connect(symbols)

    if (onMessageRef.current) {
      const unsubscribe = wsService.onMessage(onMessageRef.current)
      return () => {
        unsubscribe()
        wsService.disconnect()
      }
    }

    return () => {
      wsService.disconnect()
    }
  }, [symbols])

  const subscribe = useCallback((symbol: string) => {
    wsService.subscribe(symbol)
  }, [])

  const unsubscribe = useCallback((symbol: string) => {
    wsService.unsubscribe(symbol)
  }, [])

  return { subscribe, unsubscribe }
}
