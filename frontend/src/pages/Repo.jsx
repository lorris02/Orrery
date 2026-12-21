import { useCallback } from 'react'
import { Link, useParams } from 'react-router'
import { getRepo } from '../api.js'
import Readme from '../components/Readme.jsx'
import RepoCharts from '../components/RepoCharts.jsx'
import RepoStats from '../components/RepoStats.jsx'
import { useApi } from '../useApi.js'

function Repo() {
  const { id } = useParams()
  const load = useCallback(() => getRepo(id), [id])
  const { data: repo, error } = useApi(load)

  return (
    <article>
      <p className="card__notice">
        <Link to="/repos">All repos</Link>
      </p>
      {error && (
        <p className="card__notice" role="alert">
          {error}
        </p>
      )}
      {!repo && !error && <p className="card__notice">Loading…</p>}
      {repo && (
        <>
          <header className="card">
            <h2 className="card__title">{repo.name}</h2>
            {repo.description && <p className="card__notice">{repo.description}</p>}
            <RepoStats repo={repo} />
            <div className="card__footer">
              <p className="card__text">
                <a href={repo.url}>View on GitHub</a>
              </p>
            </div>
          </header>
          <RepoCharts id={id} />
          <section className="card card--spaced" aria-label="README">
            {repo.readme_html ? (
              <Readme html={repo.readme_html} repoUrl={repo.url} />
            ) : (
              <p className="card__text">This repo has no README.</p>
            )}
          </section>
        </>
      )}
    </article>
  )
}

export default Repo
