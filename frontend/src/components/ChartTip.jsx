import { formatCount, formatTipDay } from '../format.js'

function ChartTip({ name, active, payload, label }) {
  const value = payload?.[0]?.payload.value
  if (!active || (value ?? null) === null) return null
  const word = name.toLowerCase().replace(/s$/, '')

  return (
    <p className="chart-tip">
      <strong>{formatCount(value, word)}</strong> · {formatTipDay(label)}
    </p>
  )
}

export default ChartTip
