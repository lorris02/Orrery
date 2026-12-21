import { formatCount } from '../format.js'

const WIDTH = 112
const HEIGHT = 32
const PADDING = 3
const BASELINE = HEIGHT - PADDING

function Sparkline({ values }) {
  const top = Math.max(1, ...values)
  const points = values
    .map((value, index) => ({
      value,
      x: PADDING + (index * (WIDTH - 2 * PADDING)) / (values.length - 1),
    }))
    .filter((point) => point.value !== null)
    .map(({ value, x }) => {
      const y = BASELINE - (value / top) * (HEIGHT - 2 * PADDING)
      return `${x.toFixed(1)},${y.toFixed(1)}`
    })
  const [x, y] = points.at(-1).split(',')

  return (
    <svg className="sparkline" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} aria-hidden="true">
      <line className="sparkline__base" x1={PADDING} x2={WIDTH - PADDING} y1={BASELINE} y2={BASELINE} />
      <polyline className="sparkline__line" points={points.join(' ')} />
      <circle className="sparkline__end" cx={x} cy={y} r={2.5} />
    </svg>
  )
}

function RecentViews({ values, total }) {
  if (values.length === 0) return <p className="note">No traffic yet</p>
  return (
    <>
      <Sparkline values={values} />
      <p className="note">
        {formatCount(total, 'view')}
        <span className="visually-hidden"> in 30 days</span>
      </p>
    </>
  )
}

export default RecentViews
