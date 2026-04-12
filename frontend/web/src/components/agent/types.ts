export interface Decision {
  id: string;
  strategy_id: string;
  strategy_name: string;
  symbol: string;
  exchange: string;
  timestamp: string;
  action: 'buy' | 'sell' | 'hold';
  quantity: number | null;
  price_limit: string | null;
  confidence: number;
  reasoning: string;
  market_regime: string | null;
  regime_confidence: number | null;
  execution_status: 'pending' | 'executing' | 'completed' | 'rejected' | 'failed';
  created_at: string;
  adjustments?: Record<string, number>;
  events?: DecisionEvent[];
  // KG Bridge signals (NEW)
  kg_signals?: KGSignals;
  kg_agreement_score?: number;
}

export interface KGSignals {
  composite_signal?: { signal: string; score: number };
  event_sentiment_signal?: { signal: string; score: number; event_count: number };
  industry_signal?: { signal: string; score: number; peer_count: number };
  chain_reaction_signal?: { signal: string; score: number; related_industries: number };
  macro_sensitivity_signal?: { signal: string; sensitivity: string };
  gnn_signal?: { signal: string; score: number; probabilities?: { BUY: number; HOLD: number; SELL: number } };
}

export interface DecisionEvent {
  id: string;
  decision_id: string;
  event_type: string;
  event_phase: string;
  payload: Record<string, unknown>;
  timestamp: string;
}

export interface MarketRegime {
  id: string;
  symbol: string;
  exchange: string;
  timestamp: string;
  regime: string;
  confidence: number;
  evidence: Record<string, number>;
}

export interface FilterOptions {
  symbol?: string;
  action?: string;
  strategy_id?: string;
  market_regime?: string;
  min_confidence?: number;
  start_time?: string;
  end_time?: string;
}

export interface DecisionStats {
  total_decisions: number;
  by_action: Record<string, { count: number; avg_confidence: number }>;
  avg_confidence: number;
  time_range: {
    start: string | null;
    end: string | null;
  };
}
