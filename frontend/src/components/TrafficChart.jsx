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
import { COLORS, TICK, axisWidth, cutAxis } from '../chartStyle.js'
import {
  DAY_MS,
  GITHUB_DAYS,
  formatChartDay,
  formatCount,
  formatLongDay,
  formatNumber,
  startOfUtcDay,
} from '../format.js'
import { useMediaQuery } from '../useMediaQuery.js'
import ChartTip from './ChartTip.jsx'
import ChartTable from './ChartTable.jsx'
import DrawIn from './DrawIn.jsx'

const HEIGHT = 280
const LABEL_HEIGHT = 28
const LABEL_ROOM = 112
const SHORT_LABEL = 70
const OLDER_LABEL = 64
const CUT_LABEL = 48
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

function GithubWindow({ x, y, width, height, plotStart, hasOlder }) {
  const wide = width > LABEL_ROOM
  const label = { y: y - 10, textAnchor: 'end', fontSize: 13, fontWeight: 600 }
  const beforeLine = Math.min(x, x + width - (wide ? 0 : SHORT_LABEL)) - 8
  // With only a few older days there is no room left of the line, so the label starts at the edge.
  const olderEnd = Math.max(beforeLine, plotStart + OLDER_LABEL)
  const crossesLine = hasOlder && olderEnd > beforeLine

  return (
    <g>
      <path
        d={`M${x} ${width > SHORT_LABEL && !crossesLine ? y - LABEL_HEIGHT + 4 : y}V${y + height}`}
        stroke={COLORS.green}
        strokeDasharray="3 3"
      />
      <text {...label} x={x + width} fill={COLORS.green}>
        {wide ? 'Still on GitHub' : 'On GitHub'}
      </text>
      {hasOlder && (
        <text
          {...label}
          x={olderEnd}
          fill={COLORS.accentText}
        >
          Only here
        </text>
      )}
    </g>
  )
}

function DayBar({ x, y, width, height, fill, payload, background, top }) {
  if (!height) return null
  const isCut = top !== null && payload.value > top
  const radius = Math.min(2, width / 2, height)
  const labelFits = x + width + CUT_LABEL < background.x + background.width + payload.roomAfter * width

  return (
    <g>
      <path
        d={`M${x} ${y + height}V${y + radius}q0 ${-radius} ${radius} ${-radius}h${width - 2 * radius}q${radius} 0 ${radius} ${radius}V${y + height}z`}
        fill={fill}
      />
      {isCut && (
        <path
          d={`M${x - 2} ${y + 18}l${width + 4} -5`}
          stroke="var(--surface, var(--bg))"
          strokeWidth={4}
        />
      )}
      {isCut && payload.showsNumber && (
        <text
          x={labelFits ? x + width + 5 : x - 5}
          y={y + 11}
          textAnchor={labelFits ? 'start' : 'end'}
          fill={COLORS.ink}
          fontSize={13}
          fontWeight={600}
          stroke="var(--surface, var(--bg))"
          strokeWidth={4}
          paintOrder="stroke"
        >
          {formatNumber(payload.value)}
        </text>
      )}
    </g>
  )
}

const STEPS = { ArrowLeft: -1, ArrowRight: 1, ArrowDown: -1, ArrowUp: 1, PageUp: -7, PageDown: 7 }

function DayPicker({ saved, shown, plotStart, name, marked, onSelect, children }) {
  const first = saved[0].time
  const last = saved.at(-1).time
  const time = marked ?? last
  const value = saved.find((point) => point.time === time)?.value

  const select = (next) => onSelect(Math.min(last, Math.max(first, next)))

  function handleClick(event) {
    const { left, right } = event.currentTarget.getBoundingClientRect()
    const place = (event.clientX - left - plotStart) / (right - left - plotStart)
    const index = Math.min(shown.length - 1, Math.floor(place * shown.length))
    if (index >= 0) select(shown[index].time)
  }

  function handleKey(event) {
    const targets = { Home: first, End: last, Enter: time, ' ': time }
    // The first key press opens the newest day, the next ones move from there.
    const step = marked ? STEPS[event.key] * DAY_MS : 0
    const next = targets[event.key] ?? (event.key in STEPS ? time + step : null)
    if (next === null) return
    event.preventDefault()
    select(next)
  }

  return (
    <div
      className="day-picker"
      role="slider"
      tabIndex={0}
      aria-label="Day"
      aria-valuemin={0}
      aria-valuemax={(last - first) / DAY_MS}
      aria-valuenow={(time - first) / DAY_MS}
      aria-valuetext={`${formatLongDay(time)}, ${
        value === undefined ? 'not saved' : `${formatNumber(value)} ${name.toLowerCase()}`
      }`}
      onClick={handleClick}
      onKeyDown={handleKey}
    >
      {children}
    </div>
  )
}

function TrafficChart({ name, days, marked, onSelect }) {
  const canHover = useMediaQuery('(hover: hover)')
  const [today] = useState(() => startOfUtcDay(Date.now()))
  const saved = days.map((day) => ({ time: Date.parse(day.date), value: day.value }))
  const last = Math.max(today, saved.at(-1).time)
  const windowStart = last - (GITHUB_DAYS - 1) * DAY_MS
  const all = fillDays(saved, Math.min(saved[0].time, windowStart), last)
  const axis = cutAxis(all.map((point) => point.value))
  const top = axis?.top ?? null
  const cut = axis ? all.filter((point) => point.value > top).length : 0
  const points = all.map((point, index) => ({
    ...point,
    // Of busy days next to each other, only the highest has room for its number.
    showsNumber: point.value >= Math.max(all[index - 1]?.value ?? 0, all[index + 1]?.value ?? 0),
    roomAfter: all.length - 1 - index,
    [groupOf(point.time, windowStart, marked)]:
      point.value !== null && axis ? Math.min(point.value, top) : point.value,
  }))
  const gone = saved.filter((point) => point.time < windowStart).length
  const yAxisWidth = axisWidth(saved.map((item) => item.value))
  const hasOlder = saved[0].time < windowStart

  const chart = (
    <DrawIn>
      <ResponsiveContainer width="100%" height={HEIGHT}>
        <BarChart
          data={points}
          margin={MARGIN}
          barCategoryGap="14%"
          title={`${name} per day`}
          accessibilityLayer={!onSelect}
        >
          <ReferenceArea
            x1={windowStart}
            x2={last}
            ifOverflow="visible"
            shape={({ x, y, width, height }) => (
              <GithubWindow
                x={x}
                y={y}
                width={width}
                height={height}
                plotStart={yAxisWidth}
                hasOlder={hasOlder}
              />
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
            width={yAxisWidth}
            allowDecimals={false}
            domain={axis ? [0, top] : undefined}
            ticks={axis?.ticks}
            tickFormatter={formatNumber}
            tick={TICK}
            tickLine={false}
            axisLine={false}
          />
          {(canHover || !onSelect) && (
            <Tooltip
              content={<ChartTip name={name} />}
              isAnimationActive={false}
              cursor={{ fill: COLORS.raised }}
            />
          )}
          {GROUPS.map(([group, color]) => (
            <Bar
              key={group}
              dataKey={group}
              name={name}
              stackId="day"
              fill={color}
              maxBarSize={24}
              shape={(bar) => <DayBar {...bar} top={top} />}
              isAnimationActive={false}
            />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </DrawIn>
  )

  return (
    <>
      {onSelect ? (
        <DayPicker
          saved={saved}
          shown={points}
          plotStart={yAxisWidth}
          name={name}
          marked={marked}
          onSelect={onSelect}
        >
          {chart}
        </DayPicker>
      ) : (
        chart
      )}
      <p className="note">
        {gone > 0 ? (
          <>
            <strong className="kept">{formatCount(gone, 'day')}</strong> of this chart{' '}
            {gone === 1 ? 'is' : 'are'} gone from GitHub and saved only here.
          </>
        ) : (
          `GitHub deletes each day after ${GITHUB_DAYS} days. From then on, it’s saved only here.`
        )}{' '}
        {cut > 0 && `The ${cut === 1 ? 'bar with a gap is' : 'bars with a gap are'} cut to fit. `}
        Days are in UTC, like on GitHub.
      </p>
      <ChartTable name={name} points={saved} />
    </>
  )
}

export default TrafficChart
