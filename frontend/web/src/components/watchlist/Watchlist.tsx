import { useState } from 'react'
import { useWatchlist } from '../../hooks/useWatchlist'
import type { WatchlistGroup, WatchlistSymbol } from '../../hooks/useWatchlist'
import './Watchlist.css'

interface WatchlistProps {
  onSymbolSelect?: (symbol: string, exchange: string) => void
}

export function Watchlist({ onSymbolSelect }: WatchlistProps) {
  const { groups, removeSymbol, addGroup, removeGroup } = useWatchlist()
  const [expandedGroups, setExpandedGroups] = useState<Set<string>>(new Set(['default']))
  const [newGroupName, setNewGroupName] = useState('')
  const [showAddGroup, setShowAddGroup] = useState(false)

  const toggleGroup = (groupId: string) => {
    setExpandedGroups(prev => {
      const next = new Set(prev)
      if (next.has(groupId)) next.delete(groupId)
      else next.add(groupId)
      return next
    })
  }

  const handleAddGroup = () => {
    if (newGroupName.trim()) {
      addGroup(newGroupName.trim())
      setNewGroupName('')
      setShowAddGroup(false)
    }
  }

  const handleRemoveGroup = (groupId: string) => {
    if (confirm('确定删除该分组？')) {
      removeGroup(groupId)
    }
  }

  return (
    <div className="watchlist">
      <div className="watchlist-header">
        <h3>自选股</h3>
        <button
          className="btn-add-group"
          onClick={() => setShowAddGroup(!showAddGroup)}
          title="新建分组"
        >
          +
        </button>
      </div>

      {showAddGroup && (
        <div className="add-group-form">
          <input
            type="text"
            value={newGroupName}
            onChange={(e) => setNewGroupName(e.target.value)}
            placeholder="分组名称"
            onKeyDown={(e) => e.key === 'Enter' && handleAddGroup()}
          />
          <button onClick={handleAddGroup}>确认</button>
        </div>
      )}

      <div className="watchlist-groups">
        {groups.map((group: WatchlistGroup) => (
          <div key={group.id} className="watchlist-group">
            <div
              className="group-header"
              onClick={() => toggleGroup(group.id)}
            >
              <span className="group-toggle">
                {expandedGroups.has(group.id) ? '▼' : '▶'}
              </span>
              <span className="group-name">{group.name}</span>
              <span className="group-count">({group.symbols.length})</span>
              {group.id !== 'default' && (
                <button
                  className="btn-remove-group"
                  onClick={(e) => { e.stopPropagation(); handleRemoveGroup(group.id) }}
                >
                  ×
                </button>
              )}
            </div>

            {expandedGroups.has(group.id) && (
              <div className="group-symbols">
                {group.symbols.length === 0 ? (
                  <div className="empty-message">暂无股票</div>
                ) : (
                  group.symbols.map((item: WatchlistSymbol) => (
                    <div
                      key={`${item.symbol}.${item.exchange}`}
                      className="symbol-item"
                      onClick={() => onSymbolSelect?.(item.symbol, item.exchange)}
                    >
                      <span className="symbol-code">{item.symbol}</span>
                      <span className="symbol-name">{item.name}</span>
                      <button
                        className="btn-remove-symbol"
                        onClick={(e) => {
                          e.stopPropagation()
                          removeSymbol(group.id, item.symbol, item.exchange)
                        }}
                      >
                        ×
                      </button>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
