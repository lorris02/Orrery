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
import { COLORS, TICK, TOOLTIP, axisWidth } from '../chartStyle.js'
import {
  DAY_MS,
  formatChartDate,
  formatChartDay,
  formatCount,
  formatNumber,
  startOfUtcDay,
} from '../format.js'
import ChartTable from './ChartTable.jsx'

const HEIGHT = 280
const LABEL_HEIGHT = 28
const LABEL_ROOM = 112
const SHORT_LABEL = 70
const GITHUB_DAYS = 14
const GROUPS = [
  ['kept', COLORS.accent],
  ['github', COLORS.green],
  ['marked', COLORS.ink],
]
const MARGIN = { top: LABEL_HEIGHT, right: 0, bottom: 0, left: 0 }

function fillDays(saved, first, last) {
  const values = new Map(saved.map((point) => [point.time, point.value]))
  const count = Math.round((last - first) / DAY_MS) + 1
  return Array.from({ length: count }, (_, index) => {
    const time = first + index * DAY_MS
    return { time, value: values.get(time) ?? null }
  })
}

function groupOf(time, windowStart, marked) {
  if (time === marked) return 'marked'
  return time < windowStart ? 'kept' : 'github'
}

function GithubWindow({ x, y, width, height, hasOlder }) {
  const wide = width > LABEL_ROOM
  const label = { y: y - 10, textAnchor: 'end', fontSize: 13, fontWeight: 600 }

  return (
    <g>
      <path
        d={`M${x} ${width > SHORT_LABEL ? y - LABEL_HEIGHT + 4 : y}V${y + height}`}
        stroke={COLORS.green}
        strokeDasharray="3 3"
      />
      <text {...label} x={x + width} fill={COLORS.green}>
        {wide ? 'Still on GitHub' : 'On GitHub'}
      </text>
      {hasOlder && x > LABEL_ROOM + 8 && (
        <text
          {...label}
          x={Math.min(x, x + width - (wide ? 0 : SHORT_LABEL)) - 8}
          fill={COLORS.accentText}
        >
          Only here
        </text>
      )}
    </g>
  )
}

function TrafficChart({ name, days, marked }) {
  const [today] = useState(() => startOfUtcDay(Date.now()))
  const saved = days.map((day) => ({ time: Date.parse(day.date), value: day.value }))
  const last = Math.max(today, saved.at(-1).time)
  const windowStart = last - (GITHUB_DAYS - 1) * DAY_MS
  const points = fillDays(saved, Math.min(saved[0].time, windowStart), last).map((point) => ({
    time: point.time,
    [groupOf(point.time, windowStart, marked)]: point.value,
  }))
  const gone = saved.filter((point) => point.time < windowStart).length
  const hasOlder = saved[0].time < windowStart

  return (
    <>
      <ResponsiveContainer width="100%" height={HEIGHT}>
        <BarChart data={points} margin={MARGIN} barCategoryGap="14%" title={`${name} per day`}>
          <ReferenceArea
            x1={windowStart}
            x2={last}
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
            width={axisWidth(saved.map((item) => item.value))}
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
            cursor={{ fill: COLORS.raised }}
          />
          {GROUPS.map(([group, color]) => (
            <Bar
              key={group}
              dataKey={group}
              name={name}
              stackId="day"
              fill={color}
              maxBarSize={24}
              radius={[2, 2, 0, 0]}
              isAnimationActive={false}
            />
          ))}
        </BarChart>
      </ResponsiveContainer>
      <p className="note">
        {gone > 0 ? (
          <>
            <strong className="kept">{formatCount(gone, 'day')}</strong> of this chart{' '}
            {gone === 1 ? 'is' : 'are'} gone from GitHub and saved only here.
          </>
        ) : (
          `GitHub deletes each day after ${GITHUB_DAYS} days. From then on, it is saved only here.`
        )}
      </p>
      <ChartTable name={name} points={saved} />
    </>
  )
}

export default TrafficChart
