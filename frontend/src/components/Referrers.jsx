import { formatNumber } from '../format.js'

function Referrers({ items }) {
  if (!items) return null

  return (
    <section className="section">
      <h2 className="section__title">Where visitors come from</h2>
      <p className="note">GitHub&apos;s totals for the 14 days before the last reading.</p>
      {items.length === 0 && <p className="section__empty">No sites saved for these days.</p>}
      {items.length > 0 && (
        <table className="table">
          <thead>
            <tr>
              <th scope="col">Site</th>
              <th className="table__number" scope="col">
                Views
              </th>
              <th className="table__number" scope="col">
                Visitors
              </th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.referrer}>
                <td>{item.referrer}</td>
                <td className="table__number">{formatNumber(item.count)}</td>
                <td className="table__number">{formatNumber(item.uniques)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

export default Referrers
