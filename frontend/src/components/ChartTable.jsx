import { formatChartDate, formatNumber } from '../format.js'

function ChartTable({ name, points }) {
  return (
    <details className="chart-table">
      <summary className="chart-table__summary">Show as a table</summary>
      <div className="chart-table__scroll" role="region" aria-label={`${name} per day`} tabIndex={0}>
        <table className="table">
          <thead>
            <tr>
              <th scope="col">Date</th>
              <th className="table__number" scope="col">
                {name}
              </th>
            </tr>
          </thead>
          <tbody>
            {points.toReversed().map((point) => (
              <tr key={point.time}>
                <td>{formatChartDate(point.time)}</td>
                <td className="table__number">{formatNumber(point.value)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}

export default ChartTable
