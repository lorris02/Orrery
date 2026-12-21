import { lazy, Suspense } from 'react'
import { formatChartDay } from '../format.js'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'

const HistoryChart = lazy(() => import('./HistoryChart.jsx'))
const TrafficChart = lazy(() => import('./TrafficChart.jsx'))

function ChartSection({
  title,
  note,
  controls,
  kind,
  name,
  days,
  marked,
  onSelect,
  children,
  error,
  onRetry,
  emptyText,
}) {
  const Chart = kind === 'traffic' ? TrafficChart : HistoryChart

  return (
    <section className="section card">
      <header className="section__header">
        <h2 className="section__title">{title}</h2>
        {controls && <div className="section__controls">{controls}</div>}
      </header>
      {note && <p className="note">{note}</p>}
      {error && !days && <LoadError what={title} onRetry={onRetry} />}
      {!days && !error && <Loading what={title} size="chart" />}
      {days?.length === 0 && <p className="section__empty">{emptyText}</p>}
      {days?.length === 1 && (
        <p className="section__waiting">
          Tracking started {formatChartDay(Date.parse(days[0].date))}. The chart fills in from here.
        </p>
      )}
      {days?.length > 1 && (
        <Suspense fallback={<Loading what={title} size="chart" />}>
          <Chart name={name} days={days} marked={marked} onSelect={onSelect} />
        </Suspense>
      )}
      {children}
    </section>
  )
}

export default ChartSection
