function RepoStats({ repo }) {
  return (
    <dl className="stats">
      <div className="stats__item">
        <dt className="stats__label">Stars</dt>
        <dd className="stats__value">{repo.stars.toLocaleString()}</dd>
      </div>
      <div className="stats__item">
        <dt className="stats__label">Forks</dt>
        <dd className="stats__value">{repo.forks.toLocaleString()}</dd>
      </div>
      <div className="stats__item">
        <dt className="stats__label">Language</dt>
        <dd className="stats__value">{repo.language ?? 'None'}</dd>
      </div>
    </dl>
  )
}

export default RepoStats
