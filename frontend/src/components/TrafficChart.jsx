import { useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { COLORS, TICK, TOOLTIP } from '../chartStyle.js'
import { DAY_MS, formatChartDate, formatChartDay, formatNumber, startOfUtcDay } from '../format.js'
import ChartTable from './ChartTable.jsx'

const HEIGHT = 280
const LABEL_HEIGHT = 28
const LABEL_ROOM = 100
const GITHUB_DAYS = 14
const MARGIN = { top: LABEL_HEIGHT, right: 0, bottom: 0, left: 0 }
const BEHIND_GRID = -200

function fillDays(saved, first, last) {
  const values = new Map(saved.map((point) => [point.time, point.value]))
  const count = Math.round((last - first) / DAY_MS) + 1
  return Array.from({ length: count }, (_, index) => {
    const time = first + index * DAY_MS
    return { time, value: values.get(time) ?? null }
  })
}

function GithubWindow({ x, y, width, height, hasOlder }) {
  const label = { y: y - 10, textAnchor: 'end', fontSize: 14, fill: COLORS.ink }

  return (
    <g>
      <rect
        x={x}
        y={y - LABEL_HEIGHT}
        width={width}
        height={height + LABEL_HEIGHT}
        fill={COLORS.paleGold}
      />
      <text {...label} x={x + width - 6}>
        {width > LABEL_ROOM ? 'On GitHub too' : 'GitHub'}
      </text>
      {hasOlder && x > LABEL_ROOM + 8 && (
        <text {...label} x={x - 8}>
          Only saved here
        </text>
      )}
    </g>
  )
}

function TrafficChart({ name, days }) {
  const [today] = useState(() => startOfUtcDay(Date.now()))
  const saved = days.map((day) => ({ time: Date.parse(day.date), value: day.value }))
  const last = Math.max(today, saved.at(-1).time)
  const windowStart = last - (GITHUB_DAYS - 1) * DAY_MS
  const points = fillDays(saved, Math.min(saved[0].time, windowStart), last)
  const hasOlder = saved[0].time < windowStart

  return (
    <>
      <ResponsiveContainer width="100%" height={HEIGHT}>
        <BarChart data={points} margin={MARGIN} barCategoryGap="14%" title={`${name} per day`}>
          <ReferenceArea
            x1={windowStart}
            x2={last}
            zIndex={BEHIND_GRID}
            shape={({ x, y, width, height }) => (
              <GithubWindow x={x} y={y} width={width} height={height} hasOlder={hasOlder} />
            )}
          />
          <CartesianGrid vertical={false} stroke={COLORS.line} />
          <XAxis
            dataKey="time"
            interval="equidistantPreserveStart"
            minTickGap={40}
            tickFormatter={formatChartDay}
            tick={TICK}
            tickLine={false}
            axisLine={{ stroke: COLORS.line }}
          />
          <YAxis
            width="auto"
            allowDecimals={false}
            tickFormatter={formatNumber}
            tick={TICK}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip
            {...TOOLTIP}
            formatter={(value) => [formatNumber(value), name]}
            labelFormatter={formatChartDate}
            cursor={{ fill: COLORS.line, fillOpacity: 0.5 }}
          />
          <Bar
            dataKey="value"
            name={name}
            fill={COLORS.petrol}
            maxBarSize={24}
            radius={[2, 2, 0, 0]}
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
      <p className="note">
        {saved.length === 1 ? '1 saved day' : `${saved.length} saved days`} shown. GitHub only keeps
        the last {GITHUB_DAYS}.
      </p>
      <ChartTable name={name} points={saved} />
    </>
  )
}

export default TrafficChart
