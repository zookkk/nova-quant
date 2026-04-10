import React from 'react'
import './NavigationSidebar.css'

export interface NavItem {
  id: string
  label: string
  icon: React.ReactNode
}

export interface NavigationSidebarProps {
  items: NavItem[]
  activeItem: string
  onItemSelect: (id: string) => void
  className?: string
}

export const NavigationSidebar: React.FC<NavigationSidebarProps> = ({
  items,
  activeItem,
  onItemSelect,
  className = ''
}) => {
  return (
    <nav className={`navigation-sidebar ${className}`} role="navigation" aria-label="主导航">
      <div className="nav-logo">
        <span className="nav-logo-icon">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
          </svg>
        </span>
        <span className="nav-logo-text">Quant</span>
      </div>

      <div className="nav-items">
        {items.map(item => (
          <button
            key={item.id}
            className={`nav-item ${activeItem === item.id ? 'nav-item-active' : ''}`}
            onClick={() => onItemSelect(item.id)}
            aria-current={activeItem === item.id ? 'page' : undefined}
          >
            <span className="nav-item-icon">{item.icon}</span>
            <span className="nav-item-label">{item.label}</span>
          </button>
        ))}
      </div>

      <div className="nav-footer">
        <button className="nav-item" aria-label="设置">
          <span className="nav-item-icon">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="3" />
              <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83" />
            </svg>
          </span>
          <span className="nav-item-label">设置</span>
        </button>
      </div>
    </nav>
  )
}
