import { lazy, Suspense } from 'react'

const TrendChart = lazy(() => import('./TrendChart.jsx'))

function ChartCard({ title, note, name, kind = 'line', days, error, emptyText }) {
  return (
    <section className="card chart">
      <h3 className="card__subtitle">{title}</h3>
      {note && <p className="chart__note">{note}</p>}
      {error && (
        <p className="card__text" role="alert">
          {error}
        </p>
      )}
      {!days && !error && <p className="card__text">Loading…</p>}
      {days?.length === 0 && <p className="card__text">{emptyText}</p>}
      {days?.length > 0 && (
        <Suspense fallback={<p className="card__text">Loading…</p>}>
          <TrendChart kind={kind} name={name} days={days} />
        </Suspense>
      )}
    </section>
  )
}

export default ChartCard
