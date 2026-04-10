import { useState, useEffect, useRef, useCallback } from 'react';
import type { Decision, DecisionEvent, MarketRegime } from './types';

const WS_BASE = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000/api/ws';

interface DecisionMessage {
  type: 'decision_event' | 'heartbeat' | 'regime_detected' | 'strategy_signal';
  event_type?: string;
  decision_id?: string;
  phase?: string;
  payload?: Record<string, unknown>;
  regime?: string;
  confidence?: number;
  symbol?: string;
  strategy_name?: string;
  action?: string;
  timestamp: string;
}

interface UseDecisionWebSocketOptions {
  strategyId?: string;
  symbol?: string;
  onDecision?: (decision: Decision) => void;
  onEvent?: (event: DecisionEvent) => void;
  onRegime?: (regime: MarketRegime) => void;
  onError?: (error: Error) => void;
}

export function useDecisionWebSocket(options: UseDecisionWebSocketOptions = {}) {
  const {
    strategyId,
    symbol,
    onDecision,
    onEvent,
    onRegime,
    onError
  } = options;

  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<number | undefined>(undefined);
  const heartbeatTimeoutRef = useRef<number | undefined>(undefined);

  const connect = useCallback(() => {
    const params = new URLSearchParams();
    if (strategyId) params.append('strategy_id', strategyId);
    if (symbol) params.append('symbol', symbol);

    const wsUrl = `${WS_BASE}/agent/decisions?${params.toString()}`;
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      setConnected(true);
      setError(null);
      console.log('Decision WebSocket connected');
    };

    ws.onmessage = (event) => {
      try {
        const message: DecisionMessage = JSON.parse(event.data);

        if (message.type === 'heartbeat') {
          // Reset heartbeat timeout
          clearTimeout(heartbeatTimeoutRef.current);
          heartbeatTimeoutRef.current = setTimeout(() => {
            console.warn('Heartbeat timeout, reconnecting...');
            ws.close();
          }, 60000);
          return;
        }

        if (message.type === 'decision_event' && message.payload) {
          const decision: Decision = {
            id: message.decision_id || '',
            strategy_id: strategyId || '',
            strategy_name: message.payload.strategy_name as string || '',
            symbol: message.payload.symbol as string || '',
            exchange: message.payload.exchange as string || '',
            timestamp: message.timestamp,
            action: message.payload.action as 'buy' | 'sell' | 'hold',
            quantity: message.payload.quantity as number | null,
            price_limit: message.payload.price_limit as string | null,
            confidence: message.payload.confidence as number,
            reasoning: message.payload.reasoning as string || '',
            market_regime: message.payload.market_regime as string | null,
            regime_confidence: message.payload.regime_confidence as number | null,
            execution_status: 'pending',
            created_at: message.timestamp
          };

          onDecision?.(decision);

          const event: DecisionEvent = {
            id: crypto.randomUUID(),
            decision_id: message.decision_id || '',
            event_type: message.event_type || '',
            event_phase: message.phase || '',
            payload: message.payload,
            timestamp: message.timestamp
          };

          onEvent?.(event);
        }

        if (message.type === 'regime_detected') {
          const regime: MarketRegime = {
            id: crypto.randomUUID(),
            symbol: message.symbol || '',
            exchange: '',
            timestamp: message.timestamp,
            regime: message.regime || '',
            confidence: message.confidence || 0,
            evidence: {}
          };
          onRegime?.(regime);
        }
      } catch (err) {
        console.error('Failed to parse WebSocket message:', err);
      }
    };

    ws.onerror = () => {
      const error = new Error('WebSocket error');
      setError(error);
      onError?.(error);
    };

    ws.onclose = () => {
      setConnected(false);
      clearTimeout(heartbeatTimeoutRef.current);

      // Attempt reconnect
      reconnectTimeoutRef.current = setTimeout(() => {
        console.log('Attempting to reconnect...');
        connect();
      }, 3000);
    };

    wsRef.current = ws;
  }, [strategyId, symbol, onDecision, onEvent, onRegime, onError]);

  const disconnect = useCallback(() => {
    clearTimeout(reconnectTimeoutRef.current);
    clearTimeout(heartbeatTimeoutRef.current);
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setConnected(false);
  }, []);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return {
    connected,
    error,
    disconnect
  };
}
