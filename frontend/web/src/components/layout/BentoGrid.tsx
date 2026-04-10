import React from 'react'
import './BentoGrid.css'

export interface BentoTileProps {
  children: React.ReactNode
  colSpan?: 1 | 2 | 3 | 4
  rowSpan?: 1 | 2
  className?: string
  onClick?: () => void
}

export const BentoTile: React.FC<BentoTileProps> = ({
  children,
  colSpan = 1,
  rowSpan = 1,
  className = '',
  onClick
}) => {
  const classes = [
    'bento-tile',
    `col-span-${colSpan}`,
    `row-span-${rowSpan}`,
    onClick ? 'bento-tile-clickable' : '',
    className
  ].filter(Boolean).join(' ')

  return (
    <div className={classes} onClick={onClick}>
      {children}
    </div>
  )
}

export interface BentoGridProps {
  children: React.ReactNode
  className?: string
}

export const BentoGrid: React.FC<BentoGridProps> = ({
  children,
  className = ''
}) => {
  return (
    <div className={`bento-grid ${className}`}>
      {children}
    </div>
  )
}
