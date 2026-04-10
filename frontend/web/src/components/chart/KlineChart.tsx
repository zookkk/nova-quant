import { useEffect, useRef, useMemo, useState, useCallback } from 'react'
import * as echarts from 'echarts'
import type { OHLCVData } from '../../utils/chartConfig'
import { formatDate, formatVolume, computeMA, computeMACD } from '../../utils/chartConfig'
import './KlineChart.css'

export interface KlineChartProps {
  data: OHLCVData[]
  height?: number
  showMA?: boolean
  showVOL?: boolean
  showMACD?: boolean
  showBOLL?: boolean
  onRangeChange?: (startIndex: number, endIndex: number) => void
}

// Dark theme colors
const UP_COLOR = '#ff4d4f'
const DOWN_COLOR = '#52c41a'
const BG_COLOR = '#0d1117'
const GRID_COLOR = '#1e293b'
const TEXT_COLOR = '#94a3b8'
const AXIS_LINE_COLOR = '#334155'

type IndicatorType = 'MA' | 'EMA' | 'MACD' | 'BOLL' | 'KDJ' | 'RSI'

export function KlineChart({
  data,
  height = 600,
  showMA = true,
  showVOL = true,
  showMACD = true,
}: KlineChartProps) {
  const chartRef = useRef<HTMLDivElement>(null)
  const chartInstance = useRef<echarts.ECharts | null>(null)

  // Indicator toggles
  const [indicators, setIndicators] = useState({
    MA: showMA,
    EMA: false,
    MACD: showMACD,
    BOLL: false,
    KDJ: false,
    RSI: false,
  })

  const toggleIndicator = useCallback((type: IndicatorType) => {
    setIndicators(prev => ({ ...prev, [type]: !prev[type] }))
  }, [])

  const option = useMemo(() => {
    if (!data.length) return {}

    const dates = data.map(d => formatDate(d.time))
    const ohlc = data.map(d => [d.open, d.close, d.low, d.high])
    const volumes = data.map(d => d.volume)

    // Calculate indicators
    const ma5 = indicators.MA ? computeMA(data, 5) : []
    const ma10 = indicators.MA ? computeMA(data, 10) : []
    const ma20 = indicators.MA ? computeMA(data, 20) : []

    const macdData = indicators.MACD ? computeMACD(data) : null

    // Grid configuration
    const volumeHeight = showVOL ? 100 : 0
    const indicatorHeight = indicators.MACD ? 100 : 0
    const mainHeight = height - volumeHeight - indicatorHeight - 100

    const grids: any[] = [
      { left: 70, right: 50, top: 20, height: mainHeight },
    ]

    let currentTop = mainHeight + 45
    if (showVOL) {
      grids.push({ left: 70, right: 50, top: currentTop, height: volumeHeight })
      currentTop += volumeHeight + 25
    }
    if (indicators.MACD) {
      grids.push({ left: 70, right: 50, top: currentTop, height: indicatorHeight })
    }

    const xAxes: any[] = [
      {
        type: 'category',
        data: dates,
        scale: true,
        boundaryGap: true,
        axisLine: { lineStyle: { color: AXIS_LINE_COLOR } },
        axisLabel: { color: TEXT_COLOR, fontSize: 10 },
        splitLine: { show: false },
        min: 'dataMin',
        max: 'dataMax',
      },
    ]

    if (showVOL) {
      xAxes.push({
        type: 'category',
        gridIndex: 1,
        data: dates,
        scale: true,
        boundaryGap: true,
        axisLine: { lineStyle: { color: AXIS_LINE_COLOR } },
        axisLabel: { color: TEXT_COLOR, fontSize: 10 },
        splitLine: { show: false },
      })
    }

    if (indicators.MACD) {
      xAxes.push({
        type: 'category',
        gridIndex: showVOL ? 2 : 1,
        data: dates,
        scale: true,
        boundaryGap: true,
        axisLine: { lineStyle: { color: AXIS_LINE_COLOR } },
        axisLabel: { color: TEXT_COLOR, fontSize: 10 },
        splitLine: { show: false },
      })
    }

    const yAxes: any[] = [
      {
        scale: true,
        axisLine: { show: false },
        axisLabel: { color: TEXT_COLOR, fontSize: 10, formatter: '{value}' },
        splitLine: { lineStyle: { color: GRID_COLOR } },
      },
    ]

    if (showVOL) {
      yAxes.push({
        scale: true,
        gridIndex: 1,
        splitNumber: 3,
        axisLine: { show: false },
        axisLabel: { color: TEXT_COLOR, fontSize: 10 },
        splitLine: { lineStyle: { color: GRID_COLOR } },
      })
    }

    if (indicators.MACD) {
      yAxes.push({
        scale: true,
        gridIndex: showVOL ? 2 : 1,
        splitNumber: 3,
        axisLine: { show: false },
        axisLabel: { color: TEXT_COLOR, fontSize: 10 },
        splitLine: { lineStyle: { color: GRID_COLOR } },
      })
    }

    const allXAxisIndices = [0, ...(showVOL ? [1] : []), ...(indicators.MACD ? [showVOL ? 2 : 1] : [])]

    const series: any[] = [
      {
        name: 'K线',
        type: 'candlestick',
        data: ohlc,
        itemStyle: {
          color: UP_COLOR,
          color0: DOWN_COLOR,
          borderColor: UP_COLOR,
          borderColor0: DOWN_COLOR,
        },
        barWidth: '60%',
      },
    ]

    if (indicators.MA) {
      series.push(
        { name: 'MA5', type: 'line', data: ma5, smooth: true, lineStyle: { color: '#f59e0b', width: 1 }, symbol: 'none' },
        { name: 'MA10', type: 'line', data: ma10, smooth: true, lineStyle: { color: '#3b82f6', width: 1 }, symbol: 'none' },
        { name: 'MA20', type: 'line', data: ma20, smooth: true, lineStyle: { color: '#8b5cf6', width: 1 }, symbol: 'none' },
      )
    }

    if (showVOL) {
      series.push({
        name: 'Volume',
        type: 'bar',
        xAxisIndex: 1,
        yAxisIndex: 1,
        data: volumes.map((v, i) => ({
          value: v,
          itemStyle: { color: data[i].close >= data[i].open ? UP_COLOR : DOWN_COLOR },
        })),
      })
    }

    if (indicators.MACD && macdData) {
      const macdIdx = showVOL ? 2 : 1
      series.push(
        {
          name: 'MACD',
          type: 'bar',
          xAxisIndex: macdIdx,
          yAxisIndex: macdIdx,
          data: macdData.macd.map((v: number | null) => {
            if (v === null || v === undefined) return 0
            return { value: v, itemStyle: { color: v >= 0 ? UP_COLOR : DOWN_COLOR } }
          }),
        },
        { name: 'DIFF', type: 'line', xAxisIndex: macdIdx, yAxisIndex: macdIdx, data: macdData.diff, smooth: true, lineStyle: { color: '#f59e0b', width: 1 }, symbol: 'none' },
        { name: 'DEA', type: 'line', xAxisIndex: macdIdx, yAxisIndex: macdIdx, data: macdData.dea, smooth: true, lineStyle: { color: '#3b82f6', width: 1 }, symbol: 'none' },
      )
    }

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
          const change = ((d.close - d.open) / d.open * 100).toFixed(2)
          const color = d.close >= d.open ? UP_COLOR : DOWN_COLOR
          const lines = [
            `<div style="font-weight:600;margin-bottom:6px">${formatDate(d.time)}</div>`,
            `<div style="display:flex;gap:16px">`,
            `<span>开 <span style="color:${color}">${d.open.toFixed(2)}</span></span>`,
            `<span>收 <span style="color:${color}">${d.close.toFixed(2)}</span></span>`,
            `</div>`,
            `<div style="display:flex;gap:16px;margin-top:4px">`,
            `<span>高 <span style="color:${color}">${d.high.toFixed(2)}</span></span>`,
            `<span>低 <span style="color:${color}">${d.low.toFixed(2)}</span></span>`,
            `</div>`,
            `<div style="margin-top:4px;color:${color}">涨跌 ${change}%</div>`,
            `<div style="margin-top:4px;color:${TEXT_COLOR}">成交量 ${formatVolume(d.volume)}</div>`,
          ]
          if (indicators.MA && ma5[idx] != null) {
            lines.push(`<div style="margin-top:4px;color:#f59e0b">MA5 ${ma5[idx]?.toFixed(2)}</div>`)
            lines.push(`<div style="margin-top:2px;color:#3b82f6">MA10 ${ma10[idx]?.toFixed(2)} | MA20 ${ma20[idx]?.toFixed(2)}</div>`)
          }
          return lines.join('')
        },
      },
      grid: grids,
      xAxis: xAxes,
      yAxis: yAxes,
      dataZoom: [
        { type: 'inside', xAxisIndex: allXAxisIndices, filterMode: 'empty', start: 50, end: 100 },
        {
          show: true,
          xAxisIndex: allXAxisIndices,
          type: 'slider',
          bottom: 8,
          start: 50,
          end: 100,
          backgroundColor: 'transparent',
          dataBackground: { lineStyle: { color: AXIS_LINE_COLOR }, areaStyle: { color: GRID_COLOR } },
          fillerColor: 'rgba(59, 130, 246, 0.15)',
          borderColor: AXIS_LINE_COLOR,
          handleStyle: { color: '#3b82f6' },
          textStyle: { color: TEXT_COLOR },
        },
      ],
      series: series,
    }
  }, [data, height, indicators, showVOL])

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

  const indicatorButtons = [
    { key: 'MA', label: 'MA', active: indicators.MA },
    { key: 'EMA', label: 'EMA', active: indicators.EMA },
    { key: 'MACD', label: 'MACD', active: indicators.MACD },
    { key: 'BOLL', label: 'BOLL', active: indicators.BOLL },
    { key: 'KDJ', label: 'KDJ', active: indicators.KDJ },
    { key: 'RSI', label: 'RSI', active: indicators.RSI },
  ]

  return (
    <div className="kline-chart-container">
      <div className="chart-toolbar">
        <div className="indicator-toggles">
          <span className="toolbar-label">指标</span>
          {indicatorButtons.map(btn => (
            <button
              key={btn.key}
              className={`indicator-btn ${btn.active ? 'active' : ''}`}
              onClick={() => toggleIndicator(btn.key as IndicatorType)}
            >
              {btn.label}
            </button>
          ))}
        </div>
        <div className="chart-actions">
          <button
            className="action-btn"
            onClick={() => chartInstance.current?.dispatchAction({ type: 'restore' })}
            title="重置视图"
          >
            重置
          </button>
        </div>
      </div>

      <div
        ref={chartRef}
        style={{ width: '100%', height: `${height}px`, minHeight: '400px' }}
      />
    </div>
  )
}
