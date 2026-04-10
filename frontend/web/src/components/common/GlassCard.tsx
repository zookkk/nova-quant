import React from 'react'
import './GlassCard.css'

export interface GlassCardProps {
  children: React.ReactNode
  className?: string
  padding?: 'none' | 'sm' | 'md' | 'lg'
  hover?: boolean
  glow?: boolean
  onClick?: () => void
  style?: React.CSSProperties
}

export const GlassCard: React.FC<GlassCardProps> = ({
  children,
  className = '',
  padding = 'md',
  hover = true,
  glow = false,
  onClick,
  style
}) => {
  const paddingClass = {
    none: '',
    sm: 'glass-card-padding-sm',
    md: 'glass-card-padding-md',
    lg: 'glass-card-padding-lg'
  }[padding]

  const classes = [
    'glass-card',
    paddingClass,
    hover ? 'glass-card-hover' : '',
    glow ? 'glass-card-glow' : '',
    onClick ? 'glass-card-clickable' : '',
    className
  ].filter(Boolean).join(' ')

  return (
    <div
      className={classes}
      onClick={onClick}
      style={style}
      role={onClick ? 'button' : undefined}
      tabIndex={onClick ? 0 : undefined}
      onKeyDown={onClick ? (e) => e.key === 'Enter' && onClick() : undefined}
    >
      {children}
    </div>
  )
}
