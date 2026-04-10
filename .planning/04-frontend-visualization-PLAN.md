# Phase 4: Frontend Visualization (行情可视化) - Implementation Plan

## Overview

**目标**：构建专业的K线图表和行情展示界面

**预计工期**：7-10天（1人）

**前置条件**：
- Phase 1 基础设施已完成（React + TypeScript + Vite 前端骨架）
- Phase 2 行情数据服务已完成（REST API 和 WebSocket 实时推送）
- Node.js 18+ 环境
- 后端市场数据API可正常访问

## Task Dependencies

```
Task 1 (项目准备) ──────────────────────────┐
                                            ├──> Task 3 (K线图表核心)
Task 2 (ECharts 集成) ──────────────────────┘
                          ┌─────────────────> Task 4 (技术指标)
                          │
Task 3 (K线图表核心) ─────┘                   ┌──> Task 6 (自选股管理)
                          ┌─────────────────┐
Task 4 (技术指标) ────────┘                 ├──> Task 7 (股票搜索)
                                            │
Task 5 (画线工具) ──────────────────────────┘   ┌──> Task 8 (集成测试)
                          ┌─────────────────┘
Task 6 (自选股) ──────────┘                   ┌──> Task 9 (性能优化)
                          ┌─────────────────┐
Task 7 (搜索和列表) ──────┘                 └──> Task 10 (文档和验收)
```

---

## Task 1: 项目准备和架构设计

### 1.1 创建前端目录结构

**文件路径**：`apps/web/src/`

创建以下目录结构：

```
apps/web/src/
├── components/
│   ├── chart/
│   │   ├── KlineChart.tsx
│   │   ├── KlineChart.module.css
│   │   ├── ChartToolbar.tsx
│   │   ├── ChartToolbar.module.css
│   │   ├── TimeframeSelector.tsx
│   │   └── TimeframeSelector.module.css
│   ├── indicators/
│   │   ├── IndicatorPanel.tsx
│   │   ├── IndicatorPanel.module.css
│   │   ├── MASettings.tsx
│   │   ├── MACDSettings.tsx
│   │   ├── BOLLSettings.tsx
│   │   └── KDJSettings.tsx
│   ├── drawing/
│   │   ├── DrawingToolbar.tsx
│   │   ├── DrawingToolbar.module.css
│   │   └── DrawingManager.tsx
│   ├── watchlist/
│   │   ├── WatchlistPanel.tsx
│   │   ├── WatchlistPanel.module.css
│   │   ├── WatchlistItem.tsx
│   │   ├── WatchlistGroup.tsx
│   │   └── WatchlistManager.tsx
│   ├── stocksearch/
│   │   ├── StockSearch.tsx
│   │   ├── StockSearch.module.css
│   │   ├── StockList.tsx
│   │   └── StockList.module.css
│   └── layout/
│       ├── MainLayout.tsx
│       ├── MainLayout.module.css
│       ├── Header.tsx
│       └── Sidebar.tsx
├── hooks/
│   ├── useMarketData.ts
│   ├── useWebSocket.ts
│   ├── useWatchlist.ts
│   └── useChartDrawing.ts
├── services/
│   ├── marketDataApi.ts
│   ├── websocketService.ts
│   └── storageService.ts
├── types/
│   ├── chart.ts
│   ├── indicator.ts
│   └── watchlist.ts
├── utils/
│   ├── indicatorCalculators.ts
│   ├── chartConfig.ts
│   └── dateFormatters.ts
├── stores/
│   └── chartStore.ts
├── App.tsx (updated)
├── main.tsx (updated)
└── index.css (updated)
```

**验证**：
```bash
cd apps/web
mkdir -p src/components/{chart,indicators,drawing,watchlist,stocksearch,layout}
mkdir -p src/hooks src/services src/types src/utils src/stores
```

### 1.2 更新共享类型定义

**文件**：`packages/shared/src/types/market.ts`

扩展类型定义以支持前端需求：

```typescript
export interface OHLCV {
  timestamp: number
  open: number
  high: number
  low: number
  close: number
  volume: number
  amount?: number
}

export interface Stock {
  symbol: string
  name: string
  exchange: 'SH' | 'SZ'
  listDate?: string
  industry?: string
  marketCap?: number
  outstandingShares?: number
}

export interface MarketDataQuery {
  symbol: string
  exchange: 'SH' | 'SZ'
  startDate: string
  endDate: string
  frequency: '1m' | '5m' | '15m' | '30m' | '60m' | '1d' | '1w' | '1M'
  adjustType?: 'qfq' | 'hfq' | 'none'
}

export type Frequency = '1m' | '5m' | '15m' | '30m' | '60m' | '1d' | '1w' | '1M'

export interface Indicator {
  type: 'MA' | 'EMA' | 'VOL' | 'MACD' | 'KDJ' | 'BOLL'
  params?: Record<string, number>
  visible?: boolean
}

export interface DrawingObject {
  id: string
  type: 'trendline' | 'horizontalline' | 'rectangle' | 'text'
  points: [number, number][]
  properties?: Record<string, any>
}

export interface WatchlistItem {
  symbol: string
  exchange: 'SH' | 'SZ'
  name: string
  groupId?: string
  addedAt: number
}

export interface WatchlistGroup {
  id: string
  name: string
  collapsed?: boolean
}
```

**验证**：
```bash
cd packages/shared
npm run build
```

---

## Task 2: ECharts 集成和配置

### 2.1 安装 ECharts 依赖

**命令**：
```bash
cd apps/web
npm install echarts@^5.4.3
npm install --save-dev @types/echarts@^4.9.20
```

### 2.2 创建 ECharts 配置工具类

**文件**：`apps/web/src/utils/chartConfig.ts`

```typescript
import * as echarts from 'echarts'

export const KLINE_COLORS = {
  up: '#ef5350',      // 红色（A股上涨为红）
  down: '#26a69a',    // 绿色（A股下跌为绿）
  neutral: '#999999',
  background: '#ffffff',
  grid: '#f0f0f0',
  text: '#333333',
  crosshair: '#666666',
}

export const createKlineChartOption = (
  data: any[],
  periods: number[],
  indicators?: any
): echarts.EChartsOption => {
  return {
    backgroundColor: KLINE_COLORS.background,
    animation: false,
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      },
      borderWidth: 1,
      borderColor: '#ccc',
      padding: 10,
      textStyle: {
        color: '#000'
      },
      position: function (pos, params, dom, rect, size) {
        const obj = { top: 10 }
        obj[['left', 'right'][+(pos[0] < size.viewSize[0] / 2)]] = 30
        return obj
      },
      formatter: function (params: any[]) {
        const datum = params[0].data
        const date = new Date(datum[0])
        const dateStr = `${date.getFullYear()}-${(date.getMonth()+1).toString().padStart(2,'0')}-${date.getDate().toString().padStart(2,'0')} ${date.getHours().toString().padStart(2,'0')}:${date.getMinutes().toString().padStart(2,'0')}`
        
        let html = `<div style="margin-bottom:5px"><strong>${dateStr}</strong></div>`
        html += `<div>开：${datum[1].toFixed(2)}</div>`
        html += `<div>最高：${datum[2].toFixed(2)}</div>`
        html += `<div>最低：${datum[3].toFixed(2)}</div>`
        html += `<div>收：${datum[4].toFixed(2)}</div>`
        html += `<div>成交量：${datum[5].toLocaleString()}</div>`
        
        if (datum[6]) {
          html += `<div>成交额：${(datum[6]/10000).toFixed(2)}万</div>`
        }
        
        return html
      }
    },
    axisPointer: {
      link: [
        { xAxisIndex: 'all' }
      ],
      label: {
        backgroundColor: '#777'
      }
    },
    dataZoom: [
      {
        type: 'inside',
        xAxisIndex: [0, 1, 2],
        start: 50,
        end: 100,
        zoomOnMouseWheel: true,
        moveOnMouseMove: true,
        moveOnMouseWheel: true,
      },
      {
        show: true,
        xAxisIndex: [0, 1, 2],
        type: 'slider',
        bottom: 10,
        start: 50,
        end: 100,
        height: 20,
        backgroundColor: '#f0f0f0',
        dataBackground: {
          lineStyle: {
            color: '#8ca6ff'
          },
          areaStyle: {
            color: '#8ca6ff'
          }
        },
        selectedDataBackground: {
          lineStyle: {
            color: '#ffa0a0'
          },
          areaStyle: {
            color: '#ffa0a0'
          }
        },
        handleStyle: {
          color: '#ffa0a0'
        },
        textStyle: {
          color: '#333'
        },
        borderColor: '#ccc'
      }
    ],
    grid: [
      {
        left: 80,
        right: 50,
        top: 60,
        height: 250
      },
      {
        left: 80,
        right: 50,
        top: 330,
        height: 80
      },
      {
        left: 80,
        right: 50,
        top: 430,
        height: 120
      }
    ],
    xAxis: [
      {
        type: 'category',
        data: data.map(d => {
          const date = new Date(d[0])
          return `${date.getMonth()+1}/${date.getDate()} ${date.getHours().toString().padStart(2,'0')}:${date.getMinutes().toString().padStart(2,'0')}`
        }),
        scale: true,
        boundaryGap: true,
        axisLine: { onZero: false },
        splitLine: { show: false },
        splitNumber: 20,
        min: 'dataMin',
        max: 'dataMax',
        axisPointer: {
          z: 100
        },
        gridIndex: 0
      },
      {
        type: 'category',
        gridIndex: 1,
        data: data.map(d => {
          const date = new Date(d[0])
          return `${date.getMonth()+1}/${date.getDate()} ${date.getHours().toString().padStart(2,'0')}:${date.getMinutes().toString().padStart(2,'0')}`
        }),
        scale: true,
        boundaryGap: true,
        axisLine: { onZero: false },
        axisTick: { show: false },
        splitLine: { show: false },
        axisLabel: { show: false },
        min: 'dataMin',
        max: 'dataMax',
        gridIndex: 1
      },
      {
        type: 'category',
        gridIndex: 2,
        data: data.map(d => {
          const date = new Date(d[0])
          return `${date.getMonth()+1}/${date.getDate()} ${date.getHours().toString().padStart(2,'0')}:${date.getMinutes().toString().padStart(2,'0')}`
        }),
        scale: true,
        boundaryGap: true,
        axisLine: { onZero: false },
        axisTick: { show: false },
        splitLine: { show: false },
        axisLabel: { show: false },
        min: 'dataMin',
        max: 'dataMax',
        gridIndex: 2
      }
    ],
    yAxis: [
      {
        scale: true,
        splitArea: {
          show: true,
          areaStyle: {
            color: ['#fff', '#f9f9f9']
          }
        },
        gridIndex: 0
      },
      {
        scale: true,
        gridIndex: 1,
        splitNumber: 2,
        axisLabel: { show: false },
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { show: false }
      },
      {
        scale: true,
        gridIndex: 2,
        splitNumber: 3,
        axisLabel: { show: true },
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { show: false }
      }
    ],
    series: [
      {
        name: '日K',
        type: 'candlestick',
        data: data,
        itemStyle: {
          color: KLINE_COLORS.up,
          color0: KLINE_COLORS.down,
          borderColor: KLINE_COLORS.up,
          borderColor0: KLINE_COLORS.down
        },
        xAxisIndex: 0,
        yAxisIndex: 0
      },
      {
        name: '成交量',
        type: 'bar',
        xAxisIndex: 1,
        yAxisIndex: 1,
        data: data.map((d, i) => {
          return d[5] * (d[4] >= d[1] ? 1 : -1)
        }),
        itemStyle: {
          color: function(params: any) {
            const idx = params.dataIndex
            const datum = data[idx]
            return datum[4] >= datum[1] ? KLINE_COLORS.up : KLINE_COLORS.down
          }
        }
      },
      // MA lines will be added dynamically
      ...createMASeries(data, periods)
    ]
  }
}

const createMASeries = (data: any[], periods: number[]) => {
  const colors = ['#ff9800', '#9c27b0', '#2196f3', '#00bcd4']
  
  return periods.map((period, idx) => {
    const maData = calculateMA(data, period)
    return {
      name: `MA${period}`,
      type: 'line',
      data: maData,
      smooth: true,
      lineStyle: {
        width: 1,
        color: colors[idx % colors.length]
      },
      symbol: 'none',
      xAxisIndex: 0,
      yAxisIndex: 0,
      showSymbol: false,
      emphasis: {
        focus: 'series'
      }
    }
  })
}

const calculateMA = (data: any[], count: number) => {
  const result = []
  for (let i = 0; i < data.length; i++) {
    if (i < count - 1) {
      result.push('-')
    } else {
      let sum = 0
      for (let j = 0; j < count; j++) {
        sum += data[i - j][4] // close price
      }
      result.push((sum / count).toFixed(2))
    }
  }
  return result
}

export const createMACDOption = (data: any[], fastPeriod = 12, slowPeriod = 26, signalPeriod = 9) => {
  const macdData = calculateMACD(data, fastPeriod, slowPeriod, signalPeriod)
  
  return {
    series: [
      {
        name: 'MACD',
        type: 'bar',
        xAxisIndex: 2,
        yAxisIndex: 2,
        data: macdData.histogram,
        itemStyle: {
          color: function(params: any) {
            return params.data >= 0 ? KLINE_COLORS.up : KLINE_COLORS.down
          }
        }
      },
      {
        name: 'DIF',
        type: 'line',
        xAxisIndex: 2,
        yAxisIndex: 2,
        data: macdData.dif,
        smooth: true,
        lineStyle: { width: 1 },
        symbol: 'none',
        showSymbol: false
      },
      {
        name: 'DEA',
        type: 'line',
        xAxisIndex: 2,
        yAxisIndex: 2,
        data: macdData.dea,
        smooth: true,
        lineStyle: { width: 1 },
        symbol: 'none',
        showSymbol: false
      }
    ]
  }
}

const calculateMACD = (data: any[], fastPeriod: number, slowPeriod: number, signalPeriod: number) => {
  const ema = (arr: number[], period: number) => {
    const result = []
    let multiplier = 2 / (period + 1)
    let emaValue = arr[0]
    result.push(emaValue)
    
    for (let i = 1; i < arr.length; i++) {
      emaValue = (arr[i] - emaValue) * multiplier + emaValue
      result.push(emaValue)
    }
    return result
  }
  
  const closes = data.map(d => d[4])
  const fastEMA = ema(closes, fastPeriod)
  const slowEMA = ema(closes, slowPeriod)
  
  const dif = fastEMA.map((f, i) => f - slowEMA[i])
  const dea = ema(dif, signalPeriod)
  const histogram = dif.map((d, i) => (d - dea[i]) * 2)
  
  return { dif, dea, histogram }
}

export const createBOLLOption = (data: any[], period = 20, stdDev = 2) => {
  const bollData = calculateBOLL(data, period, stdDev)
  
  return {
    series: [
      {
        name: 'BOLL-UPPER',
        type: 'line',
        data: bollData.upper,
        smooth: true,
        lineStyle: { width: 1, color: '#ff9800' },
        symbol: 'none',
        showSymbol: false,
        xAxisIndex: 0,
        yAxisIndex: 0
      },
      {
        name: 'BOLL-MID',
        type: 'line',
        data: bollData.mid,
        smooth: true,
        lineStyle: { width: 1, color: '#9c27b0' },
        symbol: 'none',
        showSymbol: false,
        xAxisIndex: 0,
        yAxisIndex: 0
      },
      {
        name: 'BOLL-LOWER',
        type: 'line',
        data: bollData.lower,
        smooth: true,
        lineStyle: { width: 1, color: '#ff9800' },
        symbol: 'none',
        showSymbol: false,
        xAxisIndex: 0,
        yAxisIndex: 0
      }
    ]
  }
}

const calculateBOLL = (data: any[], period: number, stdDev: number) => {
  const upper = []
  const mid = []
  const lower = []
  
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      upper.push('-')
      mid.push('-')
      lower.push('-')
    } else {
      let sum = 0
      const slice = []
      for (let j = 0; j < period; j++) {
        const val = data[i - j][4]
        sum += val
        slice.push(val)
      }
      const mean = sum / period
      const variance = slice.reduce((acc, val) => acc + Math.pow(val - mean, 2), 0) / period
      const std = Math.sqrt(variance)
      
      upper.push((mean + stdDev * std).toFixed(2))
      mid.push(mean.toFixed(2))
      lower.push((mean - stdDev * std).toFixed(2))
    }
  }
  
  return { upper, mid, lower }
}

export const createKDJOption = (data: any[], rsvPeriod = 9, kPeriod = 3, dPeriod = 3) => {
  const kdjData = calculateKDJ(data, rsvPeriod, kPeriod, dPeriod)
  
  return {
    series: [
      {
        name: 'K',
        type: 'line',
        xAxisIndex: 2,
        yAxisIndex: 2,
        data: kdjData.k,
        smooth: true,
        lineStyle: { width: 1, color: '#ff9800' },
        symbol: 'none',
        showSymbol: false
      },
      {
        name: 'D',
        type: 'line',
        xAxisIndex: 2,
        yAxisIndex: 2,
        data: kdjData.d,
        smooth: true,
        lineStyle: { width: 1, color: '#9c27b0' },
        symbol: 'none',
        showSymbol: false
      },
      {
        name: 'J',
        type: 'line',
        xAxisIndex: 2,
        yAxisIndex: 2,
        data: kdjData.j,
        smooth: true,
        lineStyle: { width: 1, color: '#2196f3' },
        symbol: 'none',
        showSymbol: false
      }
    ]
  }
}

const calculateKDJ = (data: any[], rsvPeriod: number, kPeriod: number, dPeriod: number) => {
  const k = []
  const d = []
  const j = []
  
  let prevK = 50
  let prevD = 50
  
  for (let i = 0; i < data.length; i++) {
    if (i < rsvPeriod - 1) {
      k.push('-')
      d.push('-')
      j.push('-')
    } else {
      let lowest = Infinity
      let highest = -Infinity
      for (let n = 0; n < rsvPeriod; n++) {
        const low = data[i - n][3]
        const high = data[i - n][2]
        if (low < lowest) lowest = low
        if (high > highest) highest = high
      }
      const close = data[i][4]
      const rsv = highest !== lowest ? ((close - lowest) / (highest - lowest)) * 100 : 0
      
      const kValue = ((2 / (kPeriod + 1)) * prevK) + ((2 / (kPeriod + 1)) * rsv)
      const dValue = ((2 / (dPeriod + 1)) * prevD) + ((2 / (dPeriod + 1)) * kValue)
      const jValue = (3 * kValue) - (2 * dValue)
      
      k.push(kValue.toFixed(2))
      d.push(dValue.toFixed(2))
      j.push(jValue.toFixed(2))
      
      prevK = kValue
      prevD = dValue
    }
  }
  
  return { k, d, j }
}
```

**验证**：
```bash
cd apps/web
npm run build
```

---

## Task 3: K线图表核心组件

### 3.1 创建 K线图表主组件

**文件**：`apps/web/src/components/chart/KlineChart.tsx`

```typescript
import React, { useEffect, useRef, useState, useCallback, useMemo } from 'react'
import * as echarts from 'echarts'
import styles from './KlineChart.module.css'
import { OHLCV, Indicator, Frequency, DrawingObject } from '../../types/chart'
import { createKlineChartOption, createMACDOption, createBOLLOption, createKDJOption } from '../../utils/chartConfig'
import { useMarketData } from '../../hooks/useMarketData'
import { useWebSocket } from '../../hooks/useWebSocket'
import ChartToolbar from './ChartToolbar'
import TimeframeSelector from './TimeframeSelector'

interface KlineChartProps {
  symbol: string
  exchange: 'SH' | 'SZ'
  name?: string
  initialFrequency?: Frequency
  onSymbolChange?: (symbol: string, exchange: 'SH' | 'SZ') => void
}

const KlineChart: React.FC<KlineChartProps> = ({
  symbol,
  exchange,
  name,
  initialFrequency = '1d',
  onSymbolChange
}) => {
  const chartRef = useRef<HTMLDivElement>(null)
  const chartInstance = useRef<echarts.ECharts | null>(null)
  const [frequency, setFrequency] = useState<Frequency>(initialFrequency)
  const [indicators, setIndicators] = useState<Indicator[]>([
    { type: 'MA', params: { periods: [5, 10, 20, 60] }, visible: true }
  ])
  const [drawings, setDrawings] = useState<DrawingObject[]>([])
  const [isDrawingMode, setIsDrawingMode] = useState(false)
  const [drawingType, setDrawingType] = useState<'trendline' | 'horizontalline'>('trendline')
  
  const { data, loading, error, refetch } = useMarketData(symbol, exchange, frequency)
  const { subscribe, unsubscribe, lastPrice } = useWebSocket(`${symbol}.${exchange}`)

  // 初始化图表
  useEffect(() => {
    if (chartRef.current && !chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current)
    }
    
    return () => {
      if (chartInstance.current) {
        chartInstance.current.dispose()
        chartInstance.current = null
      }
    }
  }, [])

  // 更新图表数据
  useEffect(() => {
    if (!chartInstance.current || !data || data.length === 0) return
    
    const option = createKlineChartOption(data, [5, 10, 20, 60])
    
    // 添加其他指标
    const indicatorOptions = indicators
      .filter(ind => ind.visible)
      .map(ind => {
        switch (ind.type) {
          case 'MACD':
            return createMACDOption(data, ind.params?.fast || 12, ind.params?.slow || 26, ind.params?.signal || 9)
          case 'BOLL':
            return createBOLLOption(data, ind.params?.period || 20, ind.params?.stdDev || 2)
          case 'KDJ':
            return createKDJOption(data, ind.params?.rsv || 9, ind.params?.k || 3, ind.params?.d || 3)
          default:
            return {}
        }
      })
    
    // 合并指标配置
    if (indicatorOptions.length > 0) {
      const mergedSeries = indicatorOptions.reduce((acc, opt) => {
        return acc.concat(opt.series || [])
      }, [] as any[])
      
      option.series = [...(option.series || []), ...mergedSeries]
    }
    
    chartInstance.current.setOption(option, true)
  }, [data, indicators])

  // 实时数据更新
  useEffect(() => {
    if (!chartInstance.current || !lastPrice) return
    
    // 更新最新K线
    const option = chartInstance.current.getOption()
    const series = option.series as any[]
    
    if (series && series[0] && series[0].data) {
      const klineData = series[0].data
      const lastKline = klineData[klineData.length - 1]
      
      // 如果是同一根K线，更新；否则添加新K线
      if (lastKline && lastKline[0] === lastPrice.timestamp) {
        lastKline[4] = lastPrice.close
        if (lastPrice.high > lastKline[2]) lastKline[2] = lastPrice.high
        if (lastPrice.low < lastKline[3]) lastKline[3] = lastPrice.low
      } else {
        klineData.push([
          lastPrice.timestamp,
          lastPrice.open,
          lastPrice.high,
          lastPrice.low,
          lastPrice.close,
          lastPrice.volume
        ])
      }
      
      chartInstance.current.setOption({ series: series })
    }
  }, [lastPrice])

  // 窗口大小调整
  useEffect(() => {
    const handleResize = () => {
      if (chartInstance.current) {
        chartInstance.current.resize()
      }
    }
    
    window.addEventListener('resize', handleResize)
    return () => window.removeEventListener('resize', handleResize)
  }, [])

  // 订阅WebSocket
  useEffect(() => {
    subscribe()
    return () => unsubscribe()
  }, [symbol, exchange])

  const handleTimeframeChange = (newFrequency: Frequency) => {
    setFrequency(newFrequency)
    refetch()
  }

  const handleIndicatorToggle = (indicatorType: Indicator['type']) => {
    setIndicators(prev => prev.map(ind => 
      ind.type === indicatorType ? { ...ind, visible: !ind.visible } : ind
    ))
  }

  const handleAddIndicator = (indicator: Indicator) => {
    setIndicators(prev => [...prev, indicator])
  }

  const handleRemoveIndicator = (indicatorType: Indicator['type']) => {
    setIndicators(prev => prev.filter(ind => ind.type !== indicatorType))
  }

  const handleExportChart = () => {
    if (chartInstance.current) {
      const url = chartInstance.current.getDataURL({
        type: 'png',
        pixelRatio: 2,
        backgroundColor: '#fff'
      })
      const a = document.createElement('a')
      a.href = url
      a.download = `${symbol}_${new Date().toISOString().split('T')[0]}.png`
      a.click()
    }
  }

  if (loading) {
    return (
      <div className={styles.loading}>
        <div className={styles.spinner}></div>
        <span>加载数据中...</span>
      </div>
    )
  }

  if (error) {
    return (
      <div className={styles.error}>
        <span>加载失败: {error}</span>
        <button onClick={() => refetch()}>重试</button>
      </div>
    )
  }

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <div className={styles.stockInfo}>
          <span className={styles.symbol}>{symbol}.{exchange}</span>
          <span className={styles.name}>{name}</span>
          {lastPrice && (
            <span className={styles.price}>
              ¥{lastPrice.close.toFixed(2)}
              <span className={
                lastPrice.close >= lastPrice.prevClose ? styles.up : styles.down
              }>
                {' '}{((lastPrice.close - lastPrice.prevClose) / lastPrice.prevClose * 100).toFixed(2)}%
              </span>
            </span>
          )}
        </div>
        <div className={styles.toolbar}>
          <TimeframeSelector 
            value={frequency} 
            onChange={handleTimeframeChange} 
          />
          <ChartToolbar
            indicators={indicators}
            onIndicatorToggle={handleIndicatorToggle}
            onAddIndicator={handleAddIndicator}
            onRemoveIndicator={handleRemoveIndicator}
            isDrawingMode={isDrawingMode}
            drawingType={drawingType}
            onDrawingModeChange={setIsDrawingMode}
            onDrawingTypeChange={setDrawingType}
            onExport={handleExportChart}
          />
        </div>
      </div>
      
      <div 
        ref={chartRef} 
        className={styles.chart}
        style={{ cursor: isDrawingMode ? 'crosshair' : 'default' }}
      />
      
      {isDrawingMode && (
        <div className={styles.drawingHint}>
          点击图表绘制{drawingType === 'trendline' ? '趋势线' : '水平线'}，按ESC退出
        </div>
      )}
    </div>
  )
}

export default KlineChart
```

### 3.2 创建 K线图表样式

**文件**：`apps/web/src/components/chart/KlineChart.module.css`

```css
.container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #fff;
  border-radius: 4px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
  flex-wrap: wrap;
  gap: 12px;
}

.stockInfo {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.symbol {
  font-size: 18px;
  font-weight: 600;
  color: #333;
}

.name {
  font-size: 14px;
  color: #666;
}

.price {
  font-size: 20px;
  font-weight: 600;
  color: #333;
}

.up {
  color: #ef5350;
}

.down {
  color: #26a69a;
}

.toolbar {
  display: flex;
  gap: 8px;
  align-items: center;
}

.chart {
  flex: 1;
  min-height: 400px;
  position: relative;
}

.loading {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 400px;
  gap: 12px;
  color: #666;
}

.spinner {
  width: 24px;
  height: 24px;
  border: 3px solid #f3f3f3;
  border-top: 3px solid #3498db;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.error {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 400px;
  gap: 12px;
  color: #f44336;
}

.drawingHint {
  position: absolute;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(0,0,0,0.7);
  color: white;
  padding: 8px 16px;
  border-radius: 4px;
  font-size: 12px;
  z-index: 100;
}
```

### 3.3 创建图表工具栏组件

**文件**：`apps/web/src/components/chart/ChartToolbar.tsx`

```typescript
import React, { useState } from 'react'
import styles from './ChartToolbar.module.css'
import { Indicator } from '../../types/chart'

interface ChartToolbarProps {
  indicators: Indicator[]
  onIndicatorToggle: (type: Indicator['type']) => void
  onAddIndicator: (indicator: Indicator) => void
  onRemoveIndicator: (type: Indicator['type']) => void
  isDrawingMode: boolean
  drawingType: 'trendline' | 'horizontalline'
  onDrawingModeChange: (active: boolean) => void
  onDrawingTypeChange: (type: 'trendline' | 'horizontalline') => void
  onExport: () => void
}

const ChartToolbar: React.FC<ChartToolbarProps> = ({
  indicators,
  onIndicatorToggle,
  onAddIndicator,
  onRemoveIndicator,
  isDrawingMode,
  drawingType,
  onDrawingModeChange,
  onDrawingTypeChange,
  onExport
}) => {
  const [showIndicatorMenu, setShowIndicatorMenu] = useState(false)
  
  const availableIndicators: Omit<Indicator, 'visible'>[] = [
    { type: 'MA', params: { periods: [5, 10, 20, 60] } },
    { type: 'EMA', params: { periods: [12, 26] } },
    { type: 'MACD', params: { fast: 12, slow: 26, signal: 9 } },
    { type: 'BOLL', params: { period: 20, stdDev: 2 } },
    { type: 'KDJ', params: { rsv: 9, k: 3, d: 3 } }
  ]

  const handleAddIndicator = (indicator: Omit<Indicator, 'visible'>) => {
    onAddIndicator({ ...indicator, visible: true })
    setShowIndicatorMenu(false)
  }

  return (
    <div className={styles.toolbar}>
      <div className={styles.group}>
        <span className={styles.label}>指标:</span>
        {indicators.filter(i => i.visible).map(ind => (
          <button
            key={ind.type}
            className={`${styles.button} ${styles.active}`}
            onClick={() => onIndicatorToggle(ind.type)}
            title={`点击隐藏${ind.type}`}
          >
            {ind.type}
            <span className={styles.close} onClick={(e) => {
              e.stopPropagation()
              onRemoveIndicator(ind.type)
            }}>×</span>
          </button>
        ))}
        <div className={styles.dropdown}>
          <button 
            className={styles.button}
            onClick={() => setShowIndicatorMenu(!showIndicatorMenu)}
          >
            + 添加指标
          </button>
          {showIndicatorMenu && (
            <div className={styles.menu}>
              {availableIndicators
                .filter(ind => !indicators.find(i => i.type === ind.type))
                .map(ind => (
                  <button
                    key={ind.type}
                    className={styles.menuItem}
                    onClick={() => handleAddIndicator(ind)}
                  >
                    {ind.type}
                  </button>
                ))}
            </div>
          )}
        </div>
      </div>

      <div className={styles.group}>
        <span className={styles.label}>画线:</span>
        <button
          className={`${styles.button} ${isDrawingMode ? styles.active : ''}`}
          onClick={() => onDrawingModeChange(!isDrawingMode)}
        >
          {isDrawingMode ? '退出画线' : '画线工具'}
        </button>
        {isDrawingMode && (
          <>
            <button
              className={`${styles.button} ${drawingType === 'trendline' ? styles.active : ''}`}
              onClick={() => onDrawingTypeChange('trendline')}
            >
              趋势线
            </button>
            <button
              className={`${styles.button} ${drawingType === 'horizontalline' ? styles.active : ''}`}
              onClick={() => onDrawingTypeChange('horizontalline')}
            >
              水平线
            </button>
          </>
        )}
      </div>

      <div className={styles.group}>
        <button className={styles.button} onClick={onExport}>
          导出图片
        </button>
      </div>
    </div>
  )
}

export default ChartToolbar
```

### 3.4 创建周期选择器组件

**文件**：`apps/web/src/components/chart/TimeframeSelector.tsx`

```typescript
import React from 'react'
import styles from './TimeframeSelector.module.css'
import { Frequency } from '../../types/chart'

interface TimeframeSelectorProps {
  value: Frequency
  onChange: (frequency: Frequency) => void
}

const TIMEFRAMES: { value: Frequency; label: string }[] = [
  { value: '1m', label: '1分钟' },
  { value: '5m', label: '5分钟' },
  { value: '15m', label: '15分钟' },
  { value: '30m', label: '30分钟' },
  { value: '60m', label: '60分钟' },
  { value: '1d', label: '日K' },
  { value: '1w', label: '周K' },
  { value: '1M', label: '月K' },
]

const TimeframeSelector: React.FC<TimeframeSelectorProps> = ({
  value,
  onChange
}) => {
  return (
    <div className={styles.container}>
      {TIMEFRAMES.map(tf => (
        <button
          key={tf.value}
          className={`${styles.button} ${value === tf.value ? styles.active : ''}`}
          onClick={() => onChange(tf.value)}
        >
          {tf.label}
        </button>
      ))}
    </div>
  )
}

export default TimeframeSelector
```

**验证**：
```bash
cd apps/web
npm run build
```

---

## Task 4: 技术指标实现

### 4.1 创建指标计算器工具

**文件**：`apps/web/src/utils/indicatorCalculators.ts`

```typescript
import { OHLCV } from '../types/chart'

export interface IndicatorResult {
  [key: string]: (number | string)[]
}

/**
 * 计算移动平均线 (MA)
 */
export const calculateMA = (data: OHLCV[], periods: number[]): IndicatorResult => {
  const result: IndicatorResult = {}
  
  periods.forEach(period => {
    const maKey = `MA${period}`
    const maData: (number | string)[] = []
    
    for (let i = 0; i < data.length; i++) {
      if (i < period - 1) {
        maData.push('-')
      } else {
        let sum = 0
        for (let j = 0; j < period; j++) {
          sum += data[i - j].close
        }
        maData.push(+(sum / period).toFixed(4))
      }
    }
    
    result[maKey] = maData
  })
  
  return result
}

/**
 * 计算指数移动平均线 (EMA)
 */
export const calculateEMA = (data: OHLCV[], periods: number[]): IndicatorResult => {
  const result: IndicatorResult = {}
  
  periods.forEach(period => {
    const emaKey = `EMA${period}`
    const emaData: (number | string)[] = []
    const multiplier = 2 / (period + 1)
    
    emaData.push(data[0].close)
    
    for (let i = 1; i < data.length; i++) {
      const ema = (data[i].close - emaData[i - 1] as number) * multiplier + (emaData[i - 1] as number)
      emaData.push(+ema.toFixed(4))
    }
    
    result[emaKey] = emaData
  })
  
  return result
}

/**
 * 计算MACD
 */
export const calculateMACD = (
  data: OHLCV[], 
  fastPeriod = 12, 
  slowPeriod = 26, 
  signalPeriod = 9
): IndicatorResult => {
  const ema = (arr: number[], period: number) => {
    const result = [arr[0]]
    const multiplier = 2 / (period + 1)
    
    for (let i = 1; i < arr.length; i++) {
      const emaValue = (arr[i] - result[i - 1]) * multiplier + result[i - 1]
      result.push(emaValue)
    }
    return result
  }
  
  const closes = data.map(d => d.close)
  const fastEMA = ema(closes, fastPeriod)
  const slowEMA = ema(closes, slowPeriod)
  
  const dif = fastEMA.map((f, i) => +(f - slowEMA[i]).toFixed(4))
  const dea = ema(dif, signalPeriod)
  const histogram = dif.map((d, i) => +((d - dea[i]) * 2).toFixed(4))
  
  return {
    DIF: dif,
    DEA: dea,
    MACD: histogram
  }
}

/**
 * 计算布林带 (BOLL)
 */
export const calculateBOLL = (
  data: OHLCV[], 
  period = 20, 
  stdDev = 2
): IndicatorResult => {
  const upper: (number | string)[] = []
  const mid: (number | string)[] = []
  const lower: (number | string)[] = []
  
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      upper.push('-')
      mid.push('-')
      lower.push('-')
    } else {
      const slice = []
      for (let j = 0; j < period; j++) {
        slice.push(data[i - j].close)
      }
      
      const mean = slice.reduce((a, b) => a + b, 0) / period
      const variance = slice.reduce((acc, val) => acc + Math.pow(val - mean, 2), 0) / period
      const std = Math.sqrt(variance)
      
      upper.push(+(mean + stdDev * std).toFixed(4))
      mid.push(+mean.toFixed(4))
      lower.push(+(mean - stdDev * std).toFixed(4))
    }
  }
  
  return {
    BOLL_UPPER: upper,
    BOLL_MID: mid,
    BOLL_LOWER: lower
  }
}

/**
 * 计算KDJ
 */
export const calculateKDJ = (
  data: OHLCV[],
  rsvPeriod = 9,
  kPeriod = 3,
  dPeriod = 3
): IndicatorResult => {
  const k: (number | string)[] = []
  const d: (number | string)[] = []
  const j: (number | string)[] = []
  
  let prevK = 50
  let prevD = 50
  
  for (let i = 0; i < data.length; i++) {
    if (i < rsvPeriod - 1) {
      k.push('-')
      d.push('-')
      j.push('-')
    } else {
      let lowest = Infinity
      let highest = -Infinity
      
      for (let n = 0; n < rsvPeriod; n++) {
        const low = data[i - n].low
        const high = data[i - n].high
        if (low < lowest) lowest = low
        if (high > highest) highest = high
      }
      
      const close = data[i].close
      const rsv = highest !== lowest 
        ? ((close - lowest) / (highest - lowest)) * 100 
        : 0
      
      const kValue = ((2 / (kPeriod + 1)) * prevK) + ((2 / (kPeriod + 1)) * rsv)
      const dValue = ((2 / (dPeriod + 1)) * prevD) + ((2 / (dPeriod + 1)) * kValue)
      const jValue = (3 * kValue) - (2 * dValue)
      
      k.push(+kValue.toFixed(4))
      d.push(+dValue.toFixed(4))
      j.push(+jValue.toFixed(4))
      
      prevK = kValue
      prevD = dValue
    }
  }
  
  return {
    K: k,
    D: d,
    J: j
  }
}

/**
 * 计算成交量移动平均
 */
export const calculateVOLUME_MA = (data: OHLCV[], periods: number[]): IndicatorResult => {
  const result: IndicatorResult = {}
  
  periods.forEach(period => {
    const vmaKey = `VMA${period}`
    const vmaData: (number | string)[] = []
    
    for (let i = 0; i < data.length; i++) {
      if (i < period - 1) {
        vmaData.push('-')
      } else {
        let sum = 0
        for (let j = 0; j < period; j++) {
          sum += data[i - j].volume
        }
        vmaData.push(Math.round(sum / period))
      }
    }
    
    result[vmaKey] = vmaData
  })
  
  return result
}

/**
 * 计算RSI
 */
export const calculateRSI = (data: OHLCV[], period = 14): IndicatorResult => {
  const rsi: (number | string)[] = []
  let gains: number[] = []
  let losses: number[] = []
  
  for (let i = 0; i < data.length; i++) {
    if (i === 0) {
      rsi.push('-')
      continue
    }
    
    const change = data[i].close - data[i - 1].close
    const gain = change > 0 ? change : 0
    const loss = change < 0 ? -change : 0
    
    gains.push(gain)
    losses.push(loss)
    
    if (i < period) {
      rsi.push('-')
    } else {
      const avgGain = gains.reduce((a, b) => a + b, 0) / period
      const avgLoss = losses.reduce((a, b) => a + b, 0) / period
      
      if (avgLoss === 0) {
        rsi.push(100)
      } else {
        const rs = avgGain / avgLoss
        const rsiValue = 100 - (100 / (1 + rs))
        rsi.push(+rsiValue.toFixed(4))
      }
      
      // 移除最早的数据以保持窗口大小
      if (gains.length > period) {
        gains.shift()
        losses.shift()
      }
    }
  }
  
  return {
    RSI: rsi
  }
}
```

**验证**：
```bash
cd apps/web
npm run build
```

---

## Task 5: 画线工具实现

### 5.1 创建画线管理器 Hook

**文件**：`apps/web/src/hooks/useChartDrawing.ts`

```typescript
import { useState, useCallback, useRef } from 'react'
import * as echarts from 'echarts'
import { DrawingObject } from '../types/chart'

export const useChartDrawing = (chartInstance: React.MutableRefObject<echarts.ECharts | null>) => {
  const [drawings, setDrawings] = useState<DrawingObject[]>([])
  const [isDrawingMode, setIsDrawingMode] = useState(false)
  const [drawingType, setDrawingType] = useState<'trendline' | 'horizontalline'>('trendline')
  const [currentDrawing, setCurrentDrawing] = useState<{
    type: 'trendline' | 'horizontalline'
    startPoint: [number, number]
    endPoint?: [number, number]
  } | null>(null)
  
  const drawingIdRef = useRef(0)

  const startDrawing = useCallback((point: [number, number]) => {
    if (!isDrawingMode) return
    
    setCurrentDrawing({
      type: drawingType,
      startPoint: point,
      endPoint: drawingType === 'horizontalline' ? [point[0] + 1, point[1]] : undefined
    })
  }, [isDrawingMode, drawingType])

  const updateDrawing = useCallback((point: [number, number]) => {
    if (!currentDrawing) return
    
    if (drawingType === 'trendline') {
      setCurrentDrawing(prev => prev ? { ...prev, endPoint: point } : null)
    } else if (drawingType === 'horizontalline') {
      setCurrentDrawing(prev => prev ? { 
        ...prev, 
        endPoint: [point[0], prev.startPoint[1]] 
      } : null)
    }
  }, [currentDrawing, drawingType])

  const finishDrawing = useCallback(() => {
    if (!currentDrawing || !currentDrawing.endPoint) return
    
    const newDrawing: DrawingObject = {
      id: `drawing-${drawingIdRef.current++}`,
      type: currentDrawing.type,
      points: [currentDrawing.startPoint, currentDrawing.endPoint],
      properties: {
        color: '#ff9800',
        width: 2,
        style: 'solid'
      }
    }
    
    setDrawings(prev => [...prev, newDrawing])
    setCurrentDrawing(null)
  }, [currentDrawing])

  const cancelDrawing = useCallback(() => {
    setCurrentDrawing(null)
  }, [])

  const removeDrawing = useCallback((id: string) => {
    setDrawings(prev => prev.filter(d => d.id !== id))
  }, [])

  const updateDrawingProperties = useCallback((id: string, properties: Partial<DrawingObject['properties']>) => {
    setDrawings(prev => prev.map(d => 
      d.id === id ? { ...d, properties: { ...d.properties, ...properties } } : d
    ))
  }, [])

  const getDrawingSeries = useCallback(() => {
    const allDrawings = [...drawings]
    if (currentDrawing && currentDrawing.endPoint) {
      allDrawings.push({
        id: 'current-drawing',
        type: currentDrawing.type,
        points: [currentDrawing.startPoint, currentDrawing.endPoint],
        properties: {
          color: '#ff9800',
          width: 2,
          style: 'dashed'
        }
      })
    }
    
    return allDrawings.map(drawing => {
      const { points, type, properties } = drawing
      
      if (type === 'trendline') {
        return {
          type: 'line' as const,
          data: points,
          lineStyle: {
            color: properties?.color || '#ff9800',
            width: properties?.width || 2,
            type: properties?.style || 'solid'
          },
          symbol: 'none',
          xAxisIndex: 0,
          yAxisIndex: 0,
          silent: false,
          emphasis: {
            lineStyle: {
              width: properties?.width ? properties.width + 2 : 4
            }
          }
        }
      } else if (type === 'horizontalline') {
        const yValue = points[0][1]
        return {
          type: 'line' as const,
          data: [[0, yValue], [points[1][0], yValue]],
          lineStyle: {
            color: properties?.color || '#ff9800',
            width: properties?.width || 2,
            type: properties?.style || 'solid'
          },
          symbol: 'none',
          xAxisIndex: 0,
          yAxisIndex: 0,
          silent: false,
          emphasis: {
            lineStyle: {
              width: properties?.width ? properties.width + 2 : 4
            }
          }
        }
      }
      
      return null
    }).filter(Boolean)
  }, [drawings, currentDrawing])

  return {
    drawings,
    isDrawingMode,
    drawingType,
    currentDrawing,
    setIsDrawingMode,
    setDrawingType,
    startDrawing,
    updateDrawing,
    finishDrawing,
    cancelDrawing,
    removeDrawing,
    updateDrawingProperties,
    getDrawingSeries
  }
}
```

### 5.2 创建画线工具栏组件

**文件**：`apps/web/src/components/drawing/DrawingToolbar.tsx`

```typescript
import React from 'react'
import styles from './DrawingToolbar.module.css'

interface DrawingToolbarProps {
  isDrawingMode: boolean
  drawingType: 'trendline' | 'horizontalline'
  onToggleDrawingMode: () => void
  onDrawingTypeChange: (type: 'trendline' | 'horizontalline') => void
  onClearAll: () => void
}

const DrawingToolbar: React.FC<DrawingToolbarProps> = ({
  isDrawingMode,
  drawingType,
  onToggleDrawingMode,
  onDrawingTypeChange,
  onClearAll
}) => {
  return (
    <div className={styles.toolbar}>
      <button
        className={`${styles.button} ${isDrawingMode ? styles.active : ''}`}
        onClick={onToggleDrawingMode}
        title="画线工具"
      >
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M12 19l7-7 3 3-7 7-3-3z" />
          <path d="M18 13l-1.5-7.5L2 2l3.5 14.5L13 18l5-5z" />
          <path d="M2 2l7.586 7.586" />
          <circle cx="11" cy="11" r="2" />
        </svg>
        画线
      </button>
      
      {isDrawingMode && (
        <>
          <button
            className={`${styles.button} ${drawingType === 'trendline' ? styles.active : ''}`}
            onClick={() => onDrawingTypeChange('trendline')}
            title="趋势线"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="3" y1="21" x2="21" y2="3" />
            </svg>
            趋势线
          </button>
          
          <button
            className={`${styles.button} ${drawingType === 'horizontalline' ? styles.active : ''}`}
            onClick={() => onDrawingTypeChange('horizontalline')}
            title="水平线"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="3" y1="12" x2="21" y2="12" />
            </svg>
            水平线
          </button>
          
          <button
            className={styles.button}
            onClick={onClearAll}
            title="清除所有画线"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polyline points="3 6 5 6 21 6" />
              <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
            </svg>
            清除
          </button>
        </>
      )}
    </div>
  )
}

export default DrawingToolbar
```

**验证**：
```bash
cd apps/web
npm run build
```

---

## Task 6: 自选股管理

### 6.1 创建本地存储 Hook

**文件**：`apps/web/src/hooks/useWatchlist.ts`

```typescript
import { useState, useEffect, useCallback } from 'react'
import { WatchlistItem, WatchlistGroup } from '../types/watchlist'

const STORAGE_KEYS = {
  ITEMS: 'watchlist_items',
  GROUPS: 'watchlist_groups'
}

export const useWatchlist = () => {
  const [items, setItems] = useState<WatchlistItem[]>([])
  const [groups, setGroups] = useState<WatchlistGroup[]>([])
  const [loading, setLoading] = useState(true)

  // 从localStorage加载数据
  useEffect(() => {
    try {
      const storedItems = localStorage.getItem(STORAGE_KEYS.ITEMS)
      const storedGroups = localStorage.getItem(STORAGE_KEYS.GROUPS)
      
      if (storedItems) {
        setItems(JSON.parse(storedItems))
      }
      
      if (storedGroups) {
        setGroups(JSON.parse(storedGroups))
      } else {
        // 默认分组
        setGroups([
          { id: 'default', name: '默认', collapsed: false },
          { id: 'favorites', name: '自选', collapsed: false }
        ])
      }
    } catch (error) {
      console.error('Failed to load watchlist from storage:', error)
    } finally {
      setLoading(false)
    }
  }, [])

  // 保存到localStorage
  const saveToStorage = useCallback((newItems: WatchlistItem[], newGroups: WatchlistGroup[]) => {
    try {
      localStorage.setItem(STORAGE_KEYS.ITEMS, JSON.stringify(newItems))
      localStorage.setItem(STORAGE_KEYS.GROUPS, JSON.stringify(newGroups))
    } catch (error) {
      console.error('Failed to save watchlist to storage:', error)
    }
  }, [])

  // 添加到自选
  const addItem = useCallback((item: Omit<WatchlistItem, 'addedAt'>, groupId?: string) => {
    const newItem: WatchlistItem = {
      ...item,
      addedAt: Date.now()
    }
    
    const newItems = [...items, newItem]
    setItems(newItems)
    saveToStorage(newItems, groups)
    
    return newItem
  }, [items, groups, saveToStorage])

  // 从自选移除
  const removeItem = useCallback((symbol: string, exchange: 'SH' | 'SZ') => {
    const newItems = items.filter(
      item => !(item.symbol === symbol && item.exchange === exchange)
    )
    setItems(newItems)
    saveToStorage(newItems, groups)
  }, [items, groups, saveToStorage])

  // 检查是否已在自选
  const isInWatchlist = useCallback((symbol: string, exchange: 'SH' | 'SZ') => {
    return items.some(
      item => item.symbol === symbol && item.exchange === exchange
    )
  }, [items])

  // 创建分组
  const createGroup = useCallback((name: string) => {
    const newGroup: WatchlistGroup = {
      id: `group-${Date.now()}`,
      name,
      collapsed: false
    }
    
    const newGroups = [...groups, newGroup]
    setGroups(newGroups)
    saveToStorage(items, newGroups)
    
    return newGroup
  }, [items, groups, saveToStorage])

  // 删除分组
  const deleteGroup = useCallback((groupId: string) => {
    if (groupId === 'default') return // 不能删除默认分组
    
    const newGroups = groups.filter(g => g.id !== groupId)
    const newItems = items.map(item => 
      item.groupId === groupId ? { ...item, groupId: 'default' } : item
    )
    
    setGroups(newGroups)
    setItems(newItems)
    saveToStorage(newItems, newGroups)
  }, [items, groups, saveToStorage])

  // 重命名分组
  const renameGroup = useCallback((groupId: string, name: string) => {
    const newGroups = groups.map(g => 
      g.id === groupId ? { ...g, name } : g
    )
    
    setGroups(newGroups)
    saveToStorage(items, newGroups)
  }, [items, groups, saveToStorage])

  // 切换分组折叠状态
  const toggleGroup = useCallback((groupId: string) => {
    const newGroups = groups.map(g => 
      g.id === groupId ? { ...g, collapsed: !g.collapsed } : g
    )
    
    setGroups(newGroups)
  }, [groups])

  // 移动项目到分组
  const moveItemToGroup = useCallback((symbol: string, exchange: 'SH' | 'SZ', groupId: string) => {
    const newItems = items.map(item => 
      item.symbol === symbol && item.exchange === exchange
        ? { ...item, groupId }
        : item
    )
    
    setItems(newItems)
    saveToStorage(newItems, groups)
  }, [items, groups, saveToStorage])

  // 按分组获取项目
  const getItemsByGroup = useCallback((groupId?: string) => {
    if (!groupId) return items
    return items.filter(item => item.groupId === groupId)
  }, [items])

  // 获取所有分组及其项目
  const getGroupsWithItems = useCallback(() => {
    return groups.map(group => ({
      ...group,
      items: items.filter(item => item.groupId === group.id)
    }))
  }, [items, groups])

  // 导入自选
  const importWatchlist = useCallback((importedItems: WatchlistItem[]) => {
    const newItems = [...items, ...importedItems.filter(item => 
      !items.some(existing => 
        existing.symbol === item.symbol && existing.exchange === item.exchange
      )
    )]
    
    setItems(newItems)
    saveToStorage(newItems, groups)
  }, [items, groups, saveToStorage])

  // 导出自选
  const exportWatchlist = useCallback(() => {
    return JSON.stringify(items, null, 2)
  }, [items])

  return {
    items,
    groups,
    loading,
    addItem,
    removeItem,
    isInWatchlist,
    createGroup,
    deleteGroup,
    renameGroup,
    toggleGroup,
    moveItemToGroup,
    getItemsByGroup,
    getGroupsWithItems,
    importWatchlist,
    exportWatchlist
  }
}
```

### 6.2 创建自选股面板组件

**文件**：`apps/web/src/components/watchlist/WatchlistPanel.tsx`

```typescript
import React, { useState } from 'react'
import styles from './WatchlistPanel.module.css'
import { useWatchlist } from '../../hooks/useWatchlist'
import WatchlistGroup from './WatchlistGroup'
import StockSearch from '../stocksearch/StockSearch'

interface WatchlistPanelProps {
  onStockSelect: (symbol: string, exchange: 'SH' | 'SZ') => void
}

const WatchlistPanel: React.FC<WatchlistPanelProps> = ({ onStockSelect }) => {
  const {
    getGroupsWithItems,
    createGroup,
    deleteGroup,
    renameGroup,
    toggleGroup,
    moveItemToGroup,
    removeItem,
    isInWatchlist,
    addItem
  } = useWatchlist()
  
  const [showSearch, setShowSearch] = useState(false)
  const [showAddGroup, setShowAddGroup] = useState(false)
  const [newGroupName, setNewGroupName] = useState('')
  const groupsWithItems = getGroupsWithItems()

  const handleAddGroup = () => {
    if (newGroupName.trim()) {
      createGroup(newGroupName.trim())
      setNewGroupName('')
      setShowAddGroup(false)
    }
  }

  const handleStockSelect = (symbol: string, exchange: 'SH' | 'SZ', name: string) => {
    if (!isInWatchlist(symbol, exchange)) {
      addItem({ symbol, exchange, name })
    }
    onStockSelect(symbol, exchange)
    setShowSearch(false)
  }

  return (
    <div className={styles.panel}>
      <div className={styles.header}>
        <h3>自选股</h3>
        <div className={styles.actions}>
          <button 
            className={styles.iconButton}
            onClick={() => setShowSearch(!showSearch)}
            title="添加股票"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="11" cy="11" r="8" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
          </button>
          <button 
            className={styles.iconButton}
            onClick={() => setShowAddGroup(!showAddGroup)}
            title="添加分组"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="12" y1="5" x2="12" y2="19" />
              <line x1="5" y1="12" x2="19" y2="12" />
            </svg>
          </button>
        </div>
      </div>

      {showSearch && (
        <div className={styles.searchContainer}>
          <StockSearch 
            onSelect={handleStockSelect}
            onClose={() => setShowSearch(false)}
          />
        </div>
      )}

      {showAddGroup && (
        <div className={styles.addGroupForm}>
          <input
            type="text"
            value={newGroupName}
            onChange={(e) => setNewGroupName(e.target.value)}
            placeholder="分组名称"
            onKeyPress={(e) => e.key === 'Enter' && handleAddGroup()}
            autoFocus
          />
          <div className={styles.formActions}>
            <button onClick={handleAddGroup}>确定</button>
            <button onClick={() => setShowAddGroup(false)}>取消</button>
          </div>
        </div>
      )}

      <div className={styles.groups}>
        {groupsWithItems.map(group => (
          <WatchlistGroup
            key={group.id}
            group={group}
            onToggle={toggleGroup}
            onRename={renameGroup}
            onDelete={deleteGroup}
            onRemoveItem={removeItem}
            onMoveItem={moveItemToGroup}
            onStockSelect={onStockSelect}
            canDelete={group.id !== 'default'}
          />
        ))}
      </div>
    </div>
  )
}

export default WatchlistPanel
```

**验证**：
```bash
cd apps/web
npm run build
```

---

## Task 7: 股票搜索和列表

### 7.1 创建股票搜索组件

**文件**：`apps/web/src/components/stocksearch/StockSearch.tsx`

```typescript
import React, { useState, useEffect, useRef } from 'react'
import styles from './StockSearch.module.css'
import { useMarketDataApi } from '../../services/marketDataApi'

interface StockSearchProps {
  onSelect: (symbol: string, exchange: 'SH' | 'SZ', name: string) => void
  onClose: () => void
}

const StockSearch: React.FC<StockSearchProps> = ({ onSelect, onClose }) => {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<any[]>([])
  const [showResults, setShowResults] = useState(false)
  const [selectedIndex, setSelectedIndex] = useState(-1)
  const inputRef = useRef<HTMLInputElement>(null)
  const resultsRef = useRef<HTMLUListElement>(null)
  const { searchStocks } = useMarketDataApi()

  useEffect(() => {
    if (query.trim().length >= 1) {
      const timer = setTimeout(async () => {
        try {
          const data = await searchStocks(query)
          setResults(data)
          setShowResults(true)
          setSelectedIndex(-1)
        } catch (error) {
          console.error('Search failed:', error)
        }
      }, 300)
      
      return () => clearTimeout(timer)
    } else {
      setResults([])
      setShowResults(false)
    }
  }, [query, searchStocks])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!showResults || results.length === 0) return
    
    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault()
        setSelectedIndex(prev => 
          prev < results.length - 1 ? prev + 1 : prev
        )
        break
      case 'ArrowUp':
        e.preventDefault()
        setSelectedIndex(prev => prev > 0 ? prev - 1 : prev)
        break
      case 'Enter':
        e.preventDefault()
        if (selectedIndex >= 0 && selectedIndex < results.length) {
          const stock = results[selectedIndex]
          onSelect(stock.symbol, stock.exchange, stock.name)
        }
        break
      case 'Escape':
        onClose()
        break
    }
  }

  const handleSelect = (stock: any) => {
    onSelect(stock.symbol, stock.exchange, stock.name)
  }

  useEffect(() => {
    if (selectedIndex >= 0 && resultsRef.current) {
      const selectedElement = resultsRef.current.children[selectedIndex]
      if (selectedElement) {
        selectedElement.scrollIntoView({ block: 'nearest' })
      }
    }
  }, [selectedIndex])

  return (
    <div className={styles.container}>
      <div className={styles.inputWrapper}>
        <input
          ref={inputRef}
          type="text"
          className={styles.input}
          placeholder="输入股票代码或名称..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          autoFocus
        />
        <button className={styles.closeButton} onClick={onClose}>
          ×
        </button>
      </div>
      
      {showResults && results.length > 0 && (
        <ul ref={resultsRef} className={styles.results}>
          {results.map((stock, index) => (
            <li
              key={`${stock.symbol}.${stock.exchange}`}
              className={`${styles.result} ${index === selectedIndex ? styles.selected : ''}`}
              onClick={() => handleSelect(stock)}
              onMouseEnter={() => setSelectedIndex(index)}
            >
              <span className={styles.symbol}>
                {stock.symbol}.{stock.exchange}
              </span>
              <span className={styles.name}>{stock.name}</span>
              {stock.industry && (
                <span className={styles.industry}>{stock.industry}</span>
              )}
            </li>
          ))}
        </ul>
      )}
      
      {showResults && results.length === 0 && query.trim().length > 1 && (
        <div className={styles.noResults}>
          未找到匹配的股票
        </div>
      )}
    </div>
  )
}

export default StockSearch
```

### 7.2 创建股票列表组件

**文件**：`apps/web/src/components/stocksearch/StockList.tsx`

```typescript
import React, { useState, useEffect } from 'react'
import styles from './StockList.module.css'
import { useMarketDataApi } from '../../services/marketDataApi'

interface Stock {
  symbol: string
  exchange: 'SH' | 'SZ'
  name: string
  industry?: string
  marketCap?: number
}

interface StockListProps {
  onStockSelect: (symbol: string, exchange: 'SH' | 'SZ') => void
  selectedSymbol?: string
}

const StockList: React.FC<StockListProps> = ({
  onStockSelect,
  selectedSymbol
}) => {
  const { listStocks } = useMarketDataApi()
  const [stocks, setStocks] = useState<Stock[]>([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState<'all' | 'SH' | 'SZ'>('all')
  const [sortBy, setSortBy] = useState<'symbol' | 'name'>('symbol')

  useEffect(() => {
    const fetchStocks = async () => {
      try {
        setLoading(true)
        const data = await listStocks(filter === 'all' ? undefined : filter)
        setStocks(data)
      } catch (error) {
        console.error('Failed to fetch stocks:', error)
      } finally {
        setLoading(false)
      }
    }
    
    fetchStocks()
  }, [filter, listStocks])

  const sortedStocks = [...stocks].sort((a, b) => {
    if (sortBy === 'symbol') {
      return a.symbol.localeCompare(b.symbol)
    } else {
      return a.name.localeCompare(b.name)
    }
  })

  const groupedStocks = sortedStocks.reduce((acc, stock) => {
    if (!acc[stock.exchange]) {
      acc[stock.exchange] = []
    }
    acc[stock.exchange].push(stock)
    return acc
  }, {} as Record<string, Stock[]>)

  if (loading) {
    return <div className={styles.loading}>加载中...</div>
  }

  return (
    <div className={styles.container}>
      <div className={styles.filters}>
        <select 
          value={filter} 
          onChange={(e) => setFilter(e.target.value as any)}
          className={styles.select}
        >
          <option value="all">全部市场</option>
          <option value="SH">上海证券交易所</option>
          <option value="SZ">深圳证券交易所</option>
        </select>
        
        <select 
          value={sortBy} 
          onChange={(e) => setSortBy(e.target.value as any)}
          className={styles.select}
        >
          <option value="symbol">按代码排序</option>
          <option value="name">按名称排序</option>
        </select>
      </div>

      <div className={styles.list}>
        {Object.entries(groupedStocks).map(([exchange, exchangeStocks]) => (
          <div key={exchange} className={styles.group}>
            <div className={styles.groupHeader}>
              {exchange === 'SH' ? '上海证券交易所' : '深圳证券交易所'}
              <span className={styles.count}>{exchangeStocks.length}</span>
            </div>
            <div className={styles.groupContent}>
              {exchangeStocks.map(stock => (
                <div
                  key={`${stock.symbol}.${stock.exchange}`}
                  className={`${styles.item} ${
                    selectedSymbol === `${stock.symbol}.${stock.exchange}` ? styles.selected : ''
                  }`}
                  onClick={() => onStockSelect(stock.symbol, stock.exchange)}
                >
                  <span className={styles.symbol}>
                    {stock.symbol}.{stock.exchange}
                  </span>
                  <span className={styles.name}>{stock.name}</span>
                  {stock.industry && (
                    <span className={styles.industry}>{stock.industry}</span>
                  )}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default StockList
```

**验证**：
```bash
cd apps/web
npm run build
```

---

## Task 8: API 服务集成

### 8.1 创建市场数据 API 服务

**文件**：`apps/web/src/services/marketDataApi.ts`

```typescript
import axios from 'axios'
import { OHLCV, Stock, Frequency } from '../types/chart'

const API_BASE = '/api/market'

export const useMarketDataApi = () => {
  const getOHLCV = async (
    symbol: string,
    exchange: 'SH' | 'SZ',
    startDate: string,
    endDate: string,
    frequency?: Frequency
  ): Promise<OHLCV[]> => {
    const params = new URLSearchParams({
      symbol,
      exchange,
      start_date: startDate,
      end_date: endDate
    })
    
    if (frequency) {
      params.append('frequency', frequency)
    }
    
    const response = await axios.get(`${API_BASE}/ohlcv?${params.toString()}`)
    return response.data
  }

  const getLatestOHLCV = async (
    symbol: string,
    exchange: 'SH' | 'SZ',
    limit = 1000
  ): Promise<OHLCV[]> => {
    const params = new URLSearchParams({
      symbol,
      exchange,
      limit: limit.toString()
    })
    
    const response = await axios.get(`${API_BASE}/ohlcv/latest?${params.toString()}`)
    return response.data
  }

  const getStockInfo = async (
    symbol: string,
    exchange: 'SH' | 'SZ'
  ): Promise<Stock> => {
    const params = new URLSearchParams({ exchange })
    const response = await axios.get(`${API_BASE}/stocks/${symbol}?${params.toString()}`)
    return response.data
  }

  const listStocks = async (
    exchange?: 'SH' | 'SZ',
    industry?: string,
    limit = 1000
  ): Promise<Stock[]> => {
    const params = new URLSearchParams()
    
    if (exchange) params.append('exchange', exchange)
    if (industry) params.append('industry', industry)
    params.append('limit', limit.toString())
    
    const response = await axios.get(`${API_BASE}/stocks?${params.toString()}`)
    return response.data
  }

  const searchStocks = async (query: string): Promise<Stock[]> => {
    const response = await axios.get(`${API_BASE}/stocks/search?q=${encodeURIComponent(query)}`)
    return response.data
  }

  const getTradingCalendar = async (
    exchange: 'SH' | 'SZ',
    startDate: string,
    endDate: string
  ) => {
    const params = new URLSearchParams({
      exchange,
      start_date: startDate,
      end_date: endDate
    })
    
    const response = await axios.get(`${API_BASE}/calendar?${params.toString()}`)
    return response.data
  }

  return {
    getOHLCV,
    getLatestOHLCV,
    getStockInfo,
    listStocks,
    searchStocks,
    getTradingCalendar
  }
}
```

### 8.2 创建 WebSocket 服务

**文件**：`apps/web/src/services/websocketService.ts`

```typescript
export class WebSocketService {
  private ws: WebSocket | null = null
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000
  private messageQueue: any[] = []
  private subscribers: Map<string, Set<(data: any) => void>> = new Map()
  private heartbeatTimer: number | null = null

  constructor(private baseUrl: string = 'ws://localhost:8000/api/ws') {}

  connect(symbols: string[]) {
    if (this.ws?.readyState === WebSocket.OPEN) return
    
    const symbolsParam = symbols.join(',')
    const url = `${this.baseUrl}/market/realtime?symbols=${encodeURIComponent(symbolsParam)}`
    
    this.ws = new WebSocket(url)
    
    this.ws.onopen = () => {
      console.log('WebSocket connected')
      this.reconnectAttempts = 0
      this.startHeartbeat()
      // 发送队列中的消息
      this.messageQueue.forEach(msg => this.send(msg))
      this.messageQueue = []
    }

    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        
        if (data.type === 'heartbeat') {
          return
        }
        
        const symbol = data.symbol
        const handlers = this.subscribers.get(symbol)
        if (handlers) {
          handlers.forEach(handler => handler(data))
        }
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error)
      }
    }

    this.ws.onclose = () => {
      console.log('WebSocket closed')
      this.stopHeartbeat()
      this.attemptReconnect(symbols)
    }

    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }
  }

  private attemptReconnect(symbols: string[]) {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      console.log(`Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})`)
      
      setTimeout(() => {
        this.connect(symbols)
      }, this.reconnectDelay * this.reconnectAttempts)
    } else {
      console.error('Max reconnection attempts reached')
    }
  }

  send(message: any) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message))
    } else {
      this.messageQueue.push(message)
    }
  }

  subscribe(symbol: string, handler: (data: any) => void) {
    if (!this.subscribers.has(symbol)) {
      this.subscribers.set(symbol, new Set())
    }
    this.subscribers.get(symbol)!.add(handler)
    
    // 发送订阅消息
    this.send({ action: 'subscribe', symbol })
  }

  unsubscribe(symbol: string, handler: (data: any) => void) {
    const handlers = this.subscribers.get(symbol)
    if (handlers) {
      handlers.delete(handler)
      if (handlers.size === 0) {
        this.subscribers.delete(symbol)
        this.send({ action: 'unsubscribe', symbol })
      }
    }
  }

  private startHeartbeat() {
    this.heartbeatTimer = window.setInterval(() => {
      this.send({ action: 'ping' })
    }, 30000)
  }

  private stopHeartbeat() {
    if (this.heartbeatTimer !== null) {
      clearInterval(this.heartbeatTimer)
      this.heartbeatTimer = null
    }
  }

  disconnect() {
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
    this.stopHeartbeat()
    this.subscribers.clear()
  }
}

// 导出单例
export const websocketService = new WebSocketService()
```

**验证**：
```bash
cd apps/web
npm run build
```

---

## Task 9: 主应用集成

### 9.1 更新 App.tsx

**文件**：`apps/web/src/App.tsx`

```typescript
import React, { useState } from 'react'
import styles from './App.module.css'
import MainLayout from './components/layout/MainLayout'
import KlineChart from './components/chart/KlineChart'
import WatchlistPanel from './components/watchlist/WatchlistPanel'
import StockSearch from './components/stocksearch/StockSearch'

function App() {
  const [currentSymbol, setCurrentSymbol] = useState('000001')
  const [currentExchange, setCurrentExchange] = useState<'SH' | 'SZ'>('SZ')
  const [showSearch, setShowSearch] = useState(false)

  const handleStockSelect = (symbol: string, exchange: 'SH' | 'SZ') => {
    setCurrentSymbol(symbol)
    setCurrentExchange(exchange)
  }

  return (
    <MainLayout>
      <div className={styles.container}>
        <div className={styles.main}>
          <KlineChart
            symbol={currentSymbol}
            exchange={currentExchange}
            onSymbolChange={handleStockSelect}
          />
        </div>
        
        <div className={styles.sidebar}>
          <WatchlistPanel onStockSelect={handleStockSelect} />
        </div>
      </div>

      {showSearch && (
        <div className={styles.searchOverlay}>
          <StockSearch
            onSelect={handleStockSelect}
            onClose={() => setShowSearch(false)}
          />
        </div>
      )}

      <button 
        className={styles.searchButton}
        onClick={() => setShowSearch(true)}
        title="搜索股票 (Ctrl+K)"
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="11" cy="11" r="8" />
          <line x1="21" y1="21" x2="16.65" y2="16.65" />
        </svg>
      </button>
    </MainLayout>
  )
}

export default App
```

### 9.2 创建主布局组件

**文件**：`apps/web/src/components/layout/MainLayout.tsx`

```typescript
import React from 'react'
import styles from './MainLayout.module.css'

interface MainLayoutProps {
  children: React.ReactNode
}

const MainLayout: React.FC<MainLayoutProps> = ({ children }) => {
  return (
    <div className={styles.layout}>
      <header className={styles.header}>
        <div className={styles.logo}>
          <h1>量化交易平台</h1>
        </div>
        <nav className={styles.nav}>
          <a href="#" className={styles.navLink}>行情</a>
          <a href="#" className={styles.navLink}>交易</a>
          <a href="#" className={styles.navLink}>回测</a>
          <a href="#" className={styles.navLink}>风控</a>
        </nav>
        <div className={styles.user}>
          <span>用户</span>
        </div>
      </header>
      
      <main className={styles.main}>
        {children}
      </main>
    </div>
  )
}

export default MainLayout
```

**验证**：
```bash
cd apps/web
npm run build
```

---

## Task 10: 性能优化和测试

### 10.1 实现数据缓存

**文件**：`apps/web/src/services/cacheService.ts`

```typescript
interface CacheEntry<T> {
  data: T
  timestamp: number
  ttl: number
}

export class CacheService {
  private cache = new Map<string, CacheEntry<any>>()
  private defaultTTL = 5 * 60 * 1000 // 5 minutes

  get<T>(key: string): T | null {
    const entry = this.cache.get(key)
    
    if (!entry) return null
    
    if (Date.now() - entry.timestamp > entry.ttl) {
      this.cache.delete(key)
      return null
    }
    
    return entry.data
  }

  set<T>(key: string, data: T, ttl?: number): void {
    this.cache.set(key, {
      data,
      timestamp: Date.now(),
      ttl: ttl || this.defaultTTL
    })
  }

  invalidate(key: string): void {
    this.cache.delete(key)
  }

  clear(): void {
    this.cache.clear()
  }

  // 为特定类型的键生成缓存键
  static keys = {
    ohlcv: (symbol: string, exchange: string, frequency: string, start: string, end: string) =>
      `ohlcv:${symbol}:${exchange}:${frequency}:${start}:${end}`,
    stockInfo: (symbol: string, exchange: string) =>
      `stock:${symbol}:${exchange}`,
    stockList: (exchange?: string, industry?: string) =>
      `stocks:${exchange || 'all'}:${industry || 'all'}`
  }
}

export const cacheService = new CacheService()
```

### 10.2 实现虚拟滚动（针对大型股票列表）

**文件**：`apps/web/src/components/stocksearch/VirtualizedStockList.tsx`

```typescript
import React, { useState, useRef, useEffect } from 'react'

interface VirtualizedStockListProps {
  items: any[]
  itemHeight: number
  containerHeight: number
  renderItem: (item: any, index: number) => React.ReactNode
}

const VirtualizedStockList: React.FC<VirtualizedStockListProps> = ({
  items,
  itemHeight,
  containerHeight,
  renderItem
}) => {
  const [scrollTop, setScrollTop] = useState(0)
  const containerRef = useRef<HTMLDivElement>(null)

  const visibleCount = Math.ceil(containerHeight / itemHeight)
  const startIndex = Math.floor(scrollTop / itemHeight)
  const endIndex = Math.min(startIndex + visibleCount + 1, items.length)
  
  const visibleItems = items.slice(startIndex, endIndex)
  const offsetY = startIndex * itemHeight

  const handleScroll = (e: React.UIEvent<HTMLDivElement>) => {
    setScrollTop(e.currentTarget.scrollTop)
  }

  return (
    <div 
      ref={containerRef}
      onScroll={handleScroll}
      style={{ 
        height: containerHeight, 
        overflow: 'auto',
        position: 'relative'
      }}
    >
      <div style={{ height: items.length * itemHeight, position: 'relative' }}>
        <div style={{ 
          position: 'absolute', 
          top: offsetY, 
          left: 0, 
          right: 0 
        }}>
          {visibleItems.map((item, index) => 
            renderItem(item, startIndex + index)
          )}
        </div>
      </div>
    </div>
  )
}

export default VirtualizedStockList
```

### 10.3 性能测试清单

**验证步骤**：

1. **K线图性能测试**：
   ```bash
   # 加载1000+条K线数据，测试渲染性能
   # 测试缩放、拖拽的流畅度
   # 测试实时数据更新时的性能
   ```

2. **内存泄漏测试**：
   ```bash
   # 使用Chrome DevTools Memory面板
   # 检查组件卸载后是否正确清理
   # 检查WebSocket连接是否正确关闭
   ```

3. **响应式测试**：
   ```bash
   # 测试不同屏幕尺寸下的布局
   # 测试窗口resize时图表是否正确调整
   ```

4. **浏览器兼容性测试**：
   ```bash
   # Chrome/Firefox/Safari/Edge 主要版本
   # 移动端浏览器（如果支持）
   ```

**验证**：
```bash
cd apps/web
npm run build
npm run preview
```

---

## Task 11: 文档编写和最终验收

### 11.1 创建用户文档

**文件**：`apps/web/README.md`

```markdown
# 量化交易平台 - 前端使用指南

## 功能特性

### K线图
- 支持多周期：1分钟、5分钟、15分钟、30分钟、60分钟、日K、周K、月K
- 支持缩放、拖拽
- 实时数据更新（WebSocket推送）

### 技术指标
- MA（移动平均线）：支持自定义周期
- MACD：指数平滑异同移动平均线
- BOLL：布林带
- KDJ：随机指标

### 画线工具
- 趋势线
- 水平线
- 支持自定义颜色和线型

### 自选股管理
- 添加/删除自选股
- 分组管理
- 数据本地存储

## 快捷键

- `Ctrl+K`：打开股票搜索
- `ESC`：关闭搜索/退出画线模式
- 鼠标滚轮：缩放K线图
- 鼠标拖拽：平移K线图

## API配置

前端通过Vite代理访问后端API，默认配置：
- API地址：`http://localhost:8000`
- WebSocket地址：`ws://localhost:8000`

## 开发命令

```bash
# 开发模式
npm run dev

# 构建生产版本
npm run build

# 预览生产构建
npm run preview

# 代码检查
npm run lint
```
```

### 11.2 最终验收测试

**验收清单**：

- [ ] K线图流畅展示，支持缩放、拖拽
- [ ] 支持多周期切换（1m, 5m, 15m, 30m, 60m, 1d, 1w, 1M）
- [ ] 技术指标计算准确，渲染正确（MA, MACD, BOLL, KDJ）
- [ ] 画线工具可用（趋势线、水平线）
- [ ] 实时数据更新正常（WebSocket推送）
- [ ] 自选股管理功能完整（添加、删除、分组）
- [ ] 自选股数据持久化（localStorage）
- [ ] 股票搜索功能正常
- [ ] 响应式布局适配
- [ ] 无明显内存泄漏
- [ ] 关键操作有加载状态提示
- [ ] 错误处理完善

**验收步骤**：

```bash
# 1. 启动后端API
cd apps/api
uvicorn src.main:app --reload

# 2. 启动前端
cd apps/web
npm run dev

# 3. 访问 http://localhost:3000

# 4. 测试流程：
#    a. 搜索并选择一只股票
#    b. 切换不同周期
#    c. 添加技术指标
#    d. 使用画线工具
#    e. 添加到自选股
#    f. 刷新页面验证数据持久化
#    g. 测试实时数据更新
```

---

## 总结

本实施计划涵盖了Phase 4的所有核心功能，包括：

1. **项目架构**：清晰的组件结构和模块划分
2. **ECharts集成**：专业的K线图配置和指标计算
3. **实时数据**：WebSocket推送和实时更新
4. **交互功能**：画线工具、自选股管理、股票搜索
5. **性能优化**：数据缓存、虚拟滚动
6. **用户体验**：响应式设计、快捷键支持

**预计工期**：7-10天（1人）

**关键依赖**：
- Phase 2 的市场数据API必须完成
- ECharts 5.4+ 版本
- React 18+ 和 TypeScript

**风险提示**：
- ECharts配置复杂，需要充分测试
- WebSocket连接稳定性需要保障
- 大量数据渲染可能影响性能，需要优化
