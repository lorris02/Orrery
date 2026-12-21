import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceDot,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { COLORS, TICK, TOOLTIP, axisWidth } from '../chartStyle.js'
import { formatChartDate, formatChartDay, formatNumber } from '../format.js'
import ChartTable from './ChartTable.jsx'
import DrawIn from './DrawIn.jsx'

const HEIGHT = 220
const FEW_POINTS = 14
const MARGIN = { top: 8, right: 16, bottom: 0, left: 0 }
const DOT = { r: 3, fill: COLORS.grey, stroke: 'none' }

function HistoryChart({ name, days, marked }) {
  const points = days.map((day) => ({ time: Date.parse(day.date), value: day.value }))
  const point = points.find((item) => item.time === marked)

  return (
    <>
      <DrawIn>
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
              width={axisWidth(points.map((item) => item.value))}
              allowDecimals={false}
              domain={[0, 'auto']}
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
              stroke={COLORS.grey}
              strokeWidth={2}
              dot={points.length <= FEW_POINTS && DOT}
              activeDot={{ r: 5 }}
              isAnimationActive={false}
            />
            {point && <ReferenceLine x={point.time} stroke={COLORS.accent} />}
            {point && (
              <ReferenceDot
                x={point.time}
                y={point.value}
                r={6}
                fill={COLORS.accent}
                stroke="none"
              />
            )}
          </LineChart>
        </ResponsiveContainer>
      </DrawIn>
      <ChartTable name={name} points={points} />
    </>
  )
}

export default HistoryChart
