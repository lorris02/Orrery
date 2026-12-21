import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { COLORS, TICK, TOOLTIP } from '../chartStyle.js'
import { formatChartDate, formatChartDay, formatNumber } from '../format.js'
import ChartTable from './ChartTable.jsx'

const HEIGHT = 220
const FEW_POINTS = 14
const MARGIN = { top: 8, right: 16, bottom: 0, left: 0 }
const DOT = { r: 4, fill: COLORS.petrol, stroke: '#fff' }

function HistoryChart({ name, days }) {
  const points = days.map((day) => ({ time: Date.parse(day.date), value: day.value }))

  return (
    <>
      <ResponsiveContainer width="100%" height={HEIGHT}>
        <LineChart data={points} margin={MARGIN} title={`${name} per day`}>
          <CartesianGrid vertical={false} stroke={COLORS.line} />
          <XAxis
            dataKey="time"
            type="number"
            scale="time"
            domain={['dataMin', 'dataMax']}
            padding={{ left: 12, right: 12 }}
            ticks={[...new Set([points[0].time, points.at(-1).time])]}
            tickFormatter={formatChartDay}
            tick={TICK}
            tickLine={false}
            axisLine={{ stroke: COLORS.line }}
          />
          <YAxis
            width="auto"
            allowDecimals={false}
            domain={['auto', 'auto']}
            tickFormatter={formatNumber}
            tick={TICK}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip
            {...TOOLTIP}
            formatter={(value) => [formatNumber(value), name]}
            labelFormatter={formatChartDate}
            cursor={{ stroke: COLORS.grey }}
          />
          <Line
            dataKey="value"
            name={name}
            type="linear"
            stroke={COLORS.petrol}
            strokeWidth={2}
            dot={points.length <= FEW_POINTS && DOT}
            activeDot={{ r: 5 }}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
      <ChartTable name={name} points={points} />
    </>
  )
}

export default HistoryChart
