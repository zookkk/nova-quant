import { calculateMA, calculateMACD, calculateBOLL } from './technicalIndicators'

export interface OHLCVData {
  time: string | Date
  open: number
  high: number
  low: number
  close: number
  volume: number
  amount?: number
}

export function formatVolume(value: number): string {
  if (value >= 1e8) return `${(value / 1e8).toFixed(2)}亿`
  if (value >= 1e4) return `${(value / 1e4).toFixed(2)}万`
  return value.toString()
}

export function formatDate(date: string | Date): string {
  const d = new Date(date)
  const year = d.getFullYear()
  const month = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const hours = String(d.getHours()).padStart(2, '0')
  const minutes = String(d.getMinutes()).padStart(2, '0')
  return `${year}-${month}-${day} ${hours}:${minutes}`
}

export function computeMA(data: OHLCVData[], period: number): (number | null)[] {
  return calculateMA(data.map(d => d.close), period)
}

export function computeMACD(data: OHLCVData[]) {
  const closes = data.map(d => d.close)
  return calculateMACD(closes)
}

export function computeBOLL(data: OHLCVData[], period: number = 20) {
  const closes = data.map(d => d.close)
  return calculateBOLL(closes, period)
}
