import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

const HEIGHT = 220
const MAX_TICKS = 6
const MARGIN = { top: 8, right: 16, bottom: 0, left: 0 }
const TICK = { fill: '#59636e', fontSize: 12 }

const shortDate = new Intl.DateTimeFormat(undefined, {
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
})
const fullDate = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeZone: 'UTC' })
const formatNumber = (value) => value.toLocaleString()

function pickTicks(points) {
  const step = Math.max(1, Math.ceil(points.length / MAX_TICKS))
  return points.filter((_, index) => index % step === 0).map((point) => point.time)
}

function TrendChart({ kind, name, days }) {
  const points = days.map((day) => ({ time: Date.parse(day.date), value: day.value }))
  const isBar = kind === 'bar'
  const Chart = isBar ? BarChart : LineChart

  return (
    <>
      <ResponsiveContainer width="100%" height={HEIGHT}>
        <Chart data={points} margin={MARGIN} title={`${name} per day`}>
          <CartesianGrid vertical={false} stroke="#e4e8ec" />
          <XAxis
            dataKey="time"
            type={isBar ? 'category' : 'number'}
            scale={isBar ? 'auto' : 'time'}
            domain={isBar ? undefined : ['dataMin', 'dataMax']}
            padding={isBar ? undefined : { left: 12, right: 12 }}
            ticks={pickTicks(points)}
            tickFormatter={(time) => shortDate.format(time)}
            tick={TICK}
            tickLine={false}
            axisLine={{ stroke: '#d1d9e0' }}
          />
          <YAxis
            width="auto"
            allowDecimals={false}
            domain={isBar ? [0, 'auto'] : [(min) => Math.max(0, min - 1), (max) => max + 1]}
            tickFormatter={formatNumber}
            tick={TICK}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip
            formatter={(value) => [formatNumber(value), name]}
            labelFormatter={(time) => fullDate.format(time)}
            itemStyle={{ color: '#1f2328' }}
            cursor={isBar ? { fill: '#f0f6fc' } : { stroke: '#818b98' }}
            isAnimationActive={false}
          />
          {isBar ? (
            <Bar
              dataKey="value"
              name={name}
              fill="#257de0"
              maxBarSize={24}
              radius={[4, 4, 0, 0]}
              isAnimationActive={false}
            />
          ) : (
            <Line
              dataKey="value"
              name={name}
              type="linear"
              stroke="#257de0"
              strokeWidth={2}
              dot={points.length <= 14 ? { r: 4, fill: '#257de0', stroke: '#ffffff' } : false}
              activeDot={{ r: 5 }}
              isAnimationActive={false}
            />
          )}
        </Chart>
      </ResponsiveContainer>
      <details className="chart__details">
        <summary>Show as a table</summary>
        <div className="chart__scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">Date</th>
                <th scope="col">{name}</th>
              </tr>
            </thead>
            <tbody>
              {points.toReversed().map((point) => (
                <tr key={point.time}>
                  <td>{fullDate.format(point.time)}</td>
                  <td>{formatNumber(point.value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  )
}

export default TrendChart
