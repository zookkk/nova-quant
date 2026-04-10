import React, { useEffect, useCallback } from 'react'
import './TileExpandOverlay.css'

export interface TileExpandOverlayProps {
  isOpen: boolean
  onClose: () => void
  title?: string
  children: React.ReactNode
}

export const TileExpandOverlay: React.FC<TileExpandOverlayProps> = ({
  isOpen,
  onClose,
  title,
  children
}) => {
  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    if (e.key === 'Escape' && isOpen) {
      onClose()
    }
  }, [isOpen, onClose])

  useEffect(() => {
    if (isOpen) {
      document.addEventListener('keydown', handleKeyDown)
      document.body.style.overflow = 'hidden'
    }
    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      document.body.style.overflow = ''
    }
  }, [isOpen, handleKeyDown])

  if (!isOpen) return null

  return (
    <div className="tile-overlay-backdrop" onClick={onClose}>
      <div
        className="tile-overlay-content"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-labelledby={title ? 'overlay-title' : undefined}
      >
        <div className="tile-overlay-header">
          {title && <h2 id="overlay-title" className="tile-overlay-title">{title}</h2>}
          <div className="tile-overlay-spacer" />
          <button
            className="tile-overlay-close"
            onClick={onClose}
            aria-label="关闭"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>
        <div className="tile-overlay-body">
          {children}
        </div>
      </div>
    </div>
  )
}
