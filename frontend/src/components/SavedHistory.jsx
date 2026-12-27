import { formatChartDate, formatCount, formatNumber } from '../format.js'

function SavedHistory({ saved }) {
  const { repos, days, days_only_here: onlyHere, first_day: firstDay, changes } = saved

  return (
    <dl className="saved">
      <div className="saved__row">
        <dt className="note">Repos</dt>
        <dd>{formatNumber(repos)}</dd>
      </div>
      <div className="saved__row">
        <dt className="note">Traffic</dt>
        <dd>
          {days === 0
            ? 'Nothing saved yet'
            : `${formatCount(days, 'day')}, since ${formatChartDate(Date.parse(firstDay))}`}
        </dd>
      </div>
      {onlyHere > 0 && (
        <div className="saved__row">
          <dt className="note">Not on GitHub anymore</dt>
          <dd>
            <strong className="saved__only-here">{formatCount(onlyHere, 'day')}</strong> of traffic
          </dd>
        </div>
      )}
      <div className="saved__row">
        <dt className="note">Followers, stars, and forks</dt>
        <dd>{formatCount(changes, 'change')}</dd>
      </div>
    </dl>
  )
}

export default SavedHistory
