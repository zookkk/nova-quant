import { useState, useEffect, useCallback, useRef } from 'react';
import type { Decision, DecisionEvent, FilterOptions, DecisionStats } from './types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

interface UseDecisionsResult {
  decisions: Decision[];
  loading: boolean;
  error: string | null;
  hasMore: boolean;
  loadMore: () => void;
  refresh: () => void;
  total: number;
}

export function useDecisions(filters: FilterOptions = {}): UseDecisionsResult {
  const [decisions, setDecisions] = useState<Decision[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [hasMore, setHasMore] = useState(true);
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const limit = 50;
  const loadingRef = useRef(false);

  const fetchDecisions = useCallback(async (append = false) => {
    if (loadingRef.current) return;
    loadingRef.current = true;
    setLoading(true);
    setError(null);

    try {
      const params = new URLSearchParams();
      if (filters.symbol) params.append('symbol', filters.symbol);
      if (filters.action) params.append('action', filters.action);
      if (filters.strategy_id) params.append('strategy_id', filters.strategy_id);
      if (filters.market_regime) params.append('market_regime', filters.market_regime);
      if (filters.min_confidence) params.append('min_confidence', String(filters.min_confidence));
      if (filters.start_time) params.append('start_time', filters.start_time);
      if (filters.end_time) params.append('end_time', filters.end_time);
      params.append('limit', String(limit));
      params.append('offset', String(append ? offset : 0));

      const response = await fetch(`${API_BASE}/agent/decisions?${params}`);
      if (!response.ok) throw new Error('Failed to fetch decisions');

      const data = await response.json();

      if (append) {
        setDecisions(prev => [...prev, ...data.decisions]);
      } else {
        setDecisions(data.decisions);
      }
      setTotal(data.total || data.length);
      setHasMore(data.length === limit);
      setOffset(append ? offset + data.length : data.length);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
      loadingRef.current = false;
    }
  }, [filters, offset]);

  const loadMore = useCallback(() => {
    if (!loadingRef.current && hasMore) {
      fetchDecisions(true);
    }
  }, [hasMore, fetchDecisions]);

  const refresh = useCallback(() => {
    setOffset(0);
    setHasMore(true);
    fetchDecisions(false);
  }, [fetchDecisions]);

  useEffect(() => {
    refresh();
  }, [filters]);

  return {
    decisions,
    loading,
    error,
    hasMore,
    loadMore,
    refresh,
    total
  };
}

export function useDecisionEvents(decisionId: string) {
  const [events, setEvents] = useState<DecisionEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchEvents = async () => {
      try {
        const response = await fetch(`${API_BASE}/agent/decisions/${decisionId}/events`);
        if (!response.ok) throw new Error('Failed to fetch events');
        const data = await response.json();
        setEvents(data.events || data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unknown error');
      } finally {
        setLoading(false);
      }
    };

    if (decisionId) {
      fetchEvents();
    }
  }, [decisionId]);

  return { events, loading, error };
}

export function useDecisionStats(strategyId?: string) {
  const [stats, setStats] = useState<DecisionStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const params = strategyId ? `?strategy_id=${strategyId}` : '';
        const response = await fetch(`${API_BASE}/agent/decisions/stats${params}`);
        if (!response.ok) throw new Error('Failed to fetch stats');
        const data = await response.json();
        setStats(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unknown error');
      } finally {
        setLoading(false);
      }
    };

    fetchStats();
  }, [strategyId]);

  return { stats, loading, error };
}
