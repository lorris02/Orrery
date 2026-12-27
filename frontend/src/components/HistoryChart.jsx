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
import { COLORS, TICK, axisWidth, closeAxis } from '../chartStyle.js'
import { formatChartDay, formatNumber } from '../format.js'
import ChartTip from './ChartTip.jsx'
import ChartTable from './ChartTable.jsx'
import DrawIn from './DrawIn.jsx'

const HEIGHT = 170
const FEW_POINTS = 14
const MARGIN = { top: 8, right: 16, bottom: 0, left: 0 }
const DOT = { r: 3, fill: COLORS.ink, stroke: 'none' }

function describeGrowth(points) {
  const change = points.at(-1).value - points[0].value
  const since = `since ${formatChartDay(points[0].time)}`
  if (change === 0) return `No change ${since}.`
  return `${change > 0 ? 'Up' : 'Down'} ${formatNumber(Math.abs(change))} ${since}.`
}

function HistoryChart({ name, days, marked }) {
  const points = days.map((day) => ({ time: Date.parse(day.date), value: day.value }))
  const { low, ticks } = closeAxis(points.map((item) => item.value))
  const point = points.find((item) => item.time === marked)

  return (
    <>
      <p className="note">
        {describeGrowth(points)}
        {low > 0 && ` The scale starts at ${formatNumber(low)}, not 0.`}
      </p>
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
              domain={[low, ticks.at(-1)]}
              ticks={ticks}
              tickFormatter={formatNumber}
              tick={TICK}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip
              content={<ChartTip name={name} />}
              isAnimationActive={false}
              cursor={{ stroke: COLORS.grey }}
            />
            <Line
              dataKey="value"
              name={name}
              type="linear"
              stroke={COLORS.ink}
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
