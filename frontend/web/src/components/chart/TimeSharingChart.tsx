import { useEffect, useRef, useMemo, useState } from 'react'
import * as echarts from 'echarts'
import './TimeSharingChart.css'

export interface TimeSharingData {
  time: string
  price: number
  volume: number
  amount: number
  avgPrice?: number
}

export interface DayComparison {
  date: string
  data: TimeSharingData[]
}

interface TimeSharingChartProps {
  data: TimeSharingData[]
  comparisonData?: DayComparison[]
  height?: number
  showVolume?: boolean
}

// Dark theme colors
const UP_COLOR = '#ff4d4f'
const DOWN_COLOR = '#52c41a'
const BG_COLOR = '#0d1117'
const GRID_COLOR = '#1e293b'
const TEXT_COLOR = '#94a3b8'
const AXIS_LINE_COLOR = '#334155'
const PREV_CLOSE_COLOR = '#f59e0b'

function formatTime(time: string): string {
  const d = new Date(time)
  const hours = String(d.getHours()).padStart(2, '0')
  const minutes = String(d.getMinutes()).padStart(2, '0')
  return `${hours}:${minutes}`
}

function formatVolume(value: number): string {
  if (value >= 1e8) return `${(value / 1e8).toFixed(2)}亿`
  if (value >= 1e4) return `${(value / 1e4).toFixed(2)}万`
  return value.toString()
}

export function TimeSharingChart({
  data,
  comparisonData = [],
  height = 400,
  showVolume = true,
}: TimeSharingChartProps) {
  const chartRef = useRef<HTMLDivElement>(null)
  const chartInstance = useRef<echarts.ECharts | null>(null)
  const [activeComparison, setActiveComparison] = useState<string | null>(null)

  // Mock comparison data if none provided
  const mockComparison: DayComparison[] = useMemo(() => {
    if (comparisonData.length > 0) return comparisonData
    // Generate mock data for demonstration
    if (data.length === 0) return []
    const today = new Date()
    const yesterday = new Date(today)
    yesterday.setDate(yesterday.getDate() - 1)
    const dayBefore = new Date(today)
    dayBefore.setDate(dayBefore.getDate() - 2)

    return [
      {
        date: yesterday.toISOString().split('T')[0],
        data: data.map(d => ({
          ...d,
          time: `${yesterday.toISOString().split('T')[0]}T${d.time.split('T')[1]}`,
          price: d.price * (0.98 + Math.random() * 0.04),
          volume: d.volume * (0.8 + Math.random() * 0.4),
        })),
      },
      {
        date: dayBefore.toISOString().split('T')[0],
        data: data.map(d => ({
          ...d,
          time: `${dayBefore.toISOString().split('T')[0]}T${d.time.split('T')[1]}`,
          price: d.price * (0.96 + Math.random() * 0.06),
          volume: d.volume * (0.7 + Math.random() * 0.6),
        })),
      },
    ]
  }, [data, comparisonData])

  const option = useMemo(() => {
    if (!data.length) return {}

    const prevClose = data[0].price
    const times = data.map(d => formatTime(d.time))
    const prices = data.map(d => d.price)
    const volumes = data.map(d => d.volume)

    // Find price range
    const maxPrice = Math.max(...prices)
    const minPrice = Math.min(...prices)
    const priceRange = maxPrice - minPrice

    // Comparison series
    const comparisonSeries: any[] = []
    if (activeComparison) {
      const compDay = mockComparison.find(d => d.date === activeComparison)
      if (compDay) {
        comparisonSeries.push({
          name: compDay.date,
          type: 'line',
          data: compDay.data.map(d => d.price),
          smooth: true,
          lineStyle: { color: '#8b5cf6', width: 1.5, type: 'dashed' },
          symbol: 'none',
          yAxisIndex: 0,
        })
      }
    }

    const volumeHeight = showVolume ? 80 : 0
    const mainHeight = height - volumeHeight - 60

    return {
      backgroundColor: BG_COLOR,
      animation: false,
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' },
        backgroundColor: 'rgba(22, 31, 46, 0.95)',
        borderColor: '#1e293b',
        textStyle: { color: '#e2e8f0', fontSize: 12 },
        formatter: (params: any) => {
          const idx = params[0]?.dataIndex ?? 0
          const d = data[idx]
          if (!d) return ''
          const change = ((d.price - prevClose) / prevClose * 100).toFixed(2)
          const color = d.price >= prevClose ? UP_COLOR : DOWN_COLOR
          return `
            <div style="font-weight:600;margin-bottom:6px">${formatTime(d.time)}</div>
            <div>价格: <span style="color:${color}">${d.price.toFixed(2)}</span></div>
            <div>涨跌: <span style="color:${color}">${change}%</span></div>
            <div style="color:${TEXT_COLOR}">成交量: ${formatVolume(d.volume)}</div>
            ${activeComparison ? `<div style="color:#8b5cf6;margin-top:4px">对比: ${activeComparison}</div>` : ''}
          `
        },
      },
      grid: [
        { left: 60, right: 50, top: 20, height: mainHeight },
        ...(showVolume ? [{ left: 60, right: 50, top: mainHeight + 40, height: volumeHeight }] : []),
      ],
      xAxis: [
        {
          type: 'category',
          data: times,
          boundaryGap: false,
          axisLine: { lineStyle: { color: AXIS_LINE_COLOR } },
          axisLabel: { color: TEXT_COLOR, fontSize: 9 },
          splitLine: { show: false },
        },
        ...(showVolume ? [{
          type: 'category',
          gridIndex: 1,
          data: times,
          boundaryGap: false,
          axisLine: { lineStyle: { color: AXIS_LINE_COLOR } },
          axisLabel: { color: TEXT_COLOR, fontSize: 9 },
          splitLine: { show: false },
        }] : []),
      ],
      yAxis: [
        {
          min: minPrice - priceRange * 0.1,
          max: maxPrice + priceRange * 0.1,
          axisLine: { show: false },
          axisLabel: { color: TEXT_COLOR, fontSize: 9, formatter: '{value}' },
          splitLine: { lineStyle: { color: GRID_COLOR } },
        },
        ...(showVolume ? [{
          scale: true,
          gridIndex: 1,
          splitNumber: 3,
          axisLine: { show: false },
          axisLabel: { color: TEXT_COLOR, fontSize: 9 },
          splitLine: { lineStyle: { color: GRID_COLOR } },
        }] : []),
      ],
      series: [
        // Current day price line
        {
          name: '分时',
          type: 'line',
          data: prices,
          smooth: true,
          lineStyle: { width: 1.5, color: '#3b82f6' },
          symbol: 'none',
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(59, 130, 246, 0.3)' },
              { offset: 1, color: 'rgba(59, 130, 246, 0.02)' },
            ]),
          },
        },
        // Previous close reference line
        {
          name: '昨收',
          type: 'line',
          data: new Array(prices.length).fill(prevClose),
          lineStyle: { color: PREV_CLOSE_COLOR, width: 1, type: 'dashed' },
          symbol: 'none',
        },
        // Volume
        ...(showVolume ? [{
          name: 'Volume',
          type: 'bar',
          xAxisIndex: 1,
          yAxisIndex: 1,
          data: volumes.map((v, i) => ({
            value: v,
            itemStyle: { color: prices[i] >= prevClose ? UP_COLOR : DOWN_COLOR },
          })),
        }] : []),
        // Comparison series
        ...comparisonSeries,
      ],
    }
  }, [data, height, showVolume, activeComparison, mockComparison])

  useEffect(() => {
    if (!chartRef.current) return

    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current, 'dark')
    }

    chartInstance.current.setOption(option, true)

    const handleResize = () => chartInstance.current?.resize()
    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
    }
  }, [option])

  const hasComparison = mockComparison.length > 0

  return (
    <div className="time-sharing-chart-container">
      <div className="chart-toolbar">
        <div className="chart-title">
          <span className="toolbar-label">分时</span>
        </div>
        {hasComparison && (
          <div className="comparison-toggles">
            <span className="toolbar-label">对比</span>
            <button
              className={`comparison-btn ${activeComparison === null ? 'active' : ''}`}
              onClick={() => setActiveComparison(null)}
            >
              无
            </button>
            {mockComparison.map(day => (
              <button
                key={day.date}
                className={`comparison-btn ${activeComparison === day.date ? 'active' : ''}`}
                onClick={() => setActiveComparison(day.date)}
              >
                {day.date.slice(5)}
              </button>
            ))}
          </div>
        )}
      </div>

      <div
        ref={chartRef}
        style={{ width: '100%', height: `${height}px` }}
      />
    </div>
  )
}
