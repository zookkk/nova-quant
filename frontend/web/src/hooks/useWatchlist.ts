import { useState, useEffect, useCallback } from 'react'

export interface WatchlistGroup {
  id: string
  name: string
  symbols: WatchlistSymbol[]
}

export interface WatchlistSymbol {
  symbol: string
  exchange: string
  name: string
  addedAt: string
}

const STORAGE_KEY = 'quant_watchlist'

const DEFAULT_GROUPS: WatchlistGroup[] = [
  { id: 'default', name: '自选股', symbols: [] },
]

export function useWatchlist() {
  const [groups, setGroups] = useState<WatchlistGroup[]>(DEFAULT_GROUPS)
  const [loaded, setLoaded] = useState(false)

  useEffect(() => {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) {
      try {
        setGroups(JSON.parse(stored))
      } catch {
        setGroups(DEFAULT_GROUPS)
      }
    }
    setLoaded(true)
  }, [])

  useEffect(() => {
    if (loaded) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(groups))
    }
  }, [groups, loaded])

  const addSymbol = useCallback((groupId: string, symbol: WatchlistSymbol) => {
    setGroups(prev => prev.map(g => {
      if (g.id !== groupId) return g
      if (g.symbols.some(s => s.symbol === symbol.symbol && s.exchange === symbol.exchange)) {
        return g
      }
      return { ...g, symbols: [...g.symbols, symbol] }
    }))
  }, [])

  const removeSymbol = useCallback((groupId: string, symbol: string, exchange: string) => {
    setGroups(prev => prev.map(g => {
      if (g.id !== groupId) return g
      return {
        ...g,
        symbols: g.symbols.filter(s => !(s.symbol === symbol && s.exchange === exchange)),
      }
    }))
  }, [])

  const addGroup = useCallback((name: string) => {
    const newGroup: WatchlistGroup = {
      id: `group_${Date.now()}`,
      name,
      symbols: [],
    }
    setGroups(prev => [...prev, newGroup])
  }, [])

  const removeGroup = useCallback((groupId: string) => {
    if (groupId === 'default') return // Cannot remove default group
    setGroups(prev => prev.filter(g => g.id !== groupId))
  }, [])

  const renameGroup = useCallback((groupId: string, name: string) => {
    setGroups(prev => prev.map(g =>
      g.id === groupId ? { ...g, name } : g
    ))
  }, [])

  return {
    groups,
    addSymbol,
    removeSymbol,
    addGroup,
    removeGroup,
    renameGroup,
  }
}
