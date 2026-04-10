/**
 * Format a number as percentage
 */
export function formatPercent(value: number, decimals: number = 2): string {
  return `${(value * 100).toFixed(decimals)}%`
}

/**
 * Format a number with thousand separators
 */
export function formatNumber(value: number, decimals: number = 2): string {
  return value.toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })
}

/**
 * Format timestamp to readable date string
 */
export function formatDate(timestamp: number | string | Date): string {
  const date = new Date(timestamp)
  return date.toISOString().replace('T', ' ').substring(0, 19)
}

/**
 * Calculate price change percentage
 */
export function calculateChange(current: number, previous: number): number {
  if (previous === 0) return 0
  return (current - previous) / previous
}
