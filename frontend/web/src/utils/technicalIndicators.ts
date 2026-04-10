export function calculateMA(closes: number[], period: number): (number | null)[] {
  const result: (number | null)[] = []
  for (let i = 0; i < closes.length; i++) {
    if (i < period - 1) {
      result.push(null)
      continue
    }
    const slice = closes.slice(i - period + 1, i + 1)
    const avg = slice.reduce((a, b) => a + b, 0) / period
    result.push(parseFloat(avg.toFixed(4)))
  }
  return result
}

export function calculateEMA(closes: number[], period: number): (number | null)[] {
  const result: (number | null)[] = []
  const multiplier = 2 / (period + 1)

  for (let i = 0; i < closes.length; i++) {
    if (i < period - 1) {
      result.push(null)
      continue
    }
    if (i === period - 1) {
      const slice = closes.slice(0, period)
      const avg = slice.reduce((a, b) => a + b, 0) / period
      result.push(parseFloat(avg.toFixed(4)))
      continue
    }
    const ema = (closes[i] - (result[i - 1] || closes[i])) * multiplier + (result[i - 1] || closes[i])
    result.push(parseFloat(ema.toFixed(4)))
  }
  return result
}

export function calculateMACD(closes: number[], fast: number = 12, slow: number = 26, signal: number = 9) {
  const emaFast = calculateEMA(closes, fast)
  const emaSlow = calculateEMA(closes, slow)

  const diff: (number | null)[] = []
  for (let i = 0; i < closes.length; i++) {
    if (emaFast[i] === null || emaSlow[i] === null) {
      diff.push(null)
    } else {
      diff.push(parseFloat(((emaFast[i]! - emaSlow[i]!) as number).toFixed(4)))
    }
  }

  const validDiff = diff.filter((d): d is number => d !== null)
  const dea = calculateEMA(validDiff, signal)

  // Reconstruct DEA with nulls
  const deaFull: (number | null)[] = []
  let deaIdx = 0
  for (let i = 0; i < diff.length; i++) {
    if (diff[i] === null) {
      deaFull.push(null)
    } else {
      deaFull.push(dea[deaIdx] || null)
      deaIdx++
    }
  }

  const macd: (number | null)[] = []
  for (let i = 0; i < diff.length; i++) {
    if (diff[i] === null || deaFull[i] === null) {
      macd.push(null)
    } else {
      macd.push(parseFloat(((2 * (diff[i]! - deaFull[i]!)) as number).toFixed(4)))
    }
  }

  return { diff, dea: deaFull, macd }
}

export function calculateBOLL(closes: number[], period: number = 20, k: number = 2) {
  const ma = calculateMA(closes, period)
  const upper: (number | null)[] = []
  const lower: (number | null)[] = []

  for (let i = 0; i < closes.length; i++) {
    if (ma[i] === null || i < period - 1) {
      upper.push(null)
      lower.push(null)
      continue
    }

    const slice = closes.slice(i - period + 1, i + 1)
    const mean = slice.reduce((a, b) => a + b, 0) / period
    const variance = slice.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / period
    const std = Math.sqrt(variance)

    upper.push(parseFloat((mean + k * std).toFixed(4)))
    lower.push(parseFloat((mean - k * std).toFixed(4)))
  }

  return { middle: ma, upper, lower }
}

export function calculateRSI(closes: number[], period: number = 14) {
  const result: (number | null)[] = []

  for (let i = 0; i < closes.length; i++) {
    if (i < period) {
      result.push(null)
      continue
    }

    let gains = 0
    let losses = 0
    for (let j = i - period + 1; j <= i; j++) {
      const change = closes[j] - closes[j - 1]
      if (change > 0) gains += change
      else losses -= change
    }

    const rs = losses === 0 ? 100 : gains / losses
    const rsi = 100 - (100 / (1 + rs))
    result.push(parseFloat(rsi.toFixed(4)))
  }

  return result
}

export function calculateKDJ(highs: number[], lows: number[], closes: number[],
  n: number = 9, m1: number = 3, m2: number = 3) {
  const k: (number | null)[] = []
  const d: (number | null)[] = []
  const j: (number | null)[] = []

  let prevK = 50
  let prevD = 50

  for (let i = 0; i < closes.length; i++) {
    if (i < n - 1) {
      k.push(null)
      d.push(null)
      j.push(null)
      continue
    }

    const sliceHighs = highs.slice(i - n + 1, i + 1)
    const sliceLows = lows.slice(i - n + 1, i + 1)
    const highestHigh = Math.max(...sliceHighs)
    const lowestLow = Math.min(...sliceLows)

    const rsv = highestHigh === lowestLow
      ? 50
      : ((closes[i] - lowestLow) / (highestHigh - lowestLow)) * 100

    const currentK = (2 / (m1 + 1)) * prevK + (1 - 2 / (m1 + 1)) * rsv
    const currentD = (2 / (m2 + 1)) * prevD + (1 - 2 / (m2 + 1)) * currentK
    const currentJ = 3 * currentK - 2 * currentD

    k.push(parseFloat(currentK.toFixed(4)))
    d.push(parseFloat(currentD.toFixed(4)))
    j.push(parseFloat(currentJ.toFixed(4)))

    prevK = currentK
    prevD = currentD
  }

  return { k, d, j }
}
