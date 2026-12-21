import { formatCount, formatTipDay } from '../format.js'

function ChartTip({ name, active, payload, label }) {
  const value = payload?.find((entry) => entry.value !== null && entry.value !== undefined)?.value
  if (!active || value === undefined) return null
  const word = name.toLowerCase().replace(/s$/, '')

  return (
    <p className="chart-tip">
      <strong>{formatCount(value, word)}</strong> · {formatTipDay(label)}
    </p>
  )
}

export default ChartTip
