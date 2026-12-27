import { useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { Search } from 'lucide-react'
import { useSearchParams } from 'react-router'
import { formatCount } from '../format.js'
import RepoRow from './RepoRow.jsx'

const SORTS = [
  ['views', 'Most views'],
  ['stars', 'Most stars'],
  ['forks', 'Most forks'],
  ['name', 'Name'],
]

const AT_ONCE = 50
const NO_FILTER = { search: '', language: '', sort: 'views', show: String(AT_ONCE) }

function readFilter(params) {
  const filter = { ...NO_FILTER, ...Object.fromEntries(params) }
  const known = SORTS.some(([value]) => value === filter.sort)
  return known ? filter : { ...filter, sort: NO_FILTER.sort }
}

const sum = (values) => values.reduce((total, value) => total + (value ?? 0), 0)
// Many times faster than localeCompare in a long list.
const { compare } = new Intl.Collator()
const byName = (one, other) => compare(one.name, other.name)

function select(repos, { search, language, sort }) {
  const words = search.toLowerCase().split(/\s+/)
  return repos
    .filter((repo) => {
      const text = `${repo.name} ${repo.description ?? ''}`.toLowerCase()
      return (!language || repo.language === language) && words.every((word) => text.includes(word))
    })
    .map((repo) => ({ ...repo, views: sum(repo.daily_views) }))
    .sort((one, other) => (sort === 'name' ? 0 : other[sort] - one[sort]) || byName(one, other))
}

function RepoList({ repos }) {
  const [params, setParams] = useSearchParams()
  const [filter, setFilter] = useState(() => readFilter(params))
  const rows = useRef(null)
  const { search, sort } = filter
  const limit = Number(filter.show) || AT_ONCE
  const languages = [...new Set(repos.map((repo) => repo.language).filter(Boolean))].sort()
  const language = languages.includes(filter.language) ? filter.language : NO_FILTER.language
  const found = select(repos, { search, language, sort })
  const filtered = Boolean(search || language)

  function change(part) {
    const next = { ...filter, show: NO_FILTER.show, ...part }
    setFilter(next)
    // Also kept in the address, so going back from a repo shows the same list.
    const used = Object.entries(next).filter(([name, value]) => value !== NO_FILTER[name])
    setParams(used, { replace: true })
  }

  function showMore() {
    flushSync(() => change({ show: String(limit + AT_ONCE) }))
    // The button moves down or goes away, so the focus goes to the first new repo.
    rows.current.querySelectorAll('.repo-row__link')[limit]?.focus({ preventScroll: true })
  }

  function clear(event) {
    event.currentTarget.closest('.repo-list').querySelector('input').focus()
    change({ search: '', language: '' })
  }

  return (
    <div className="repo-list">
      <search className="repo-list__tools">
        <label className="repo-list__search">
          <span className="visually-hidden">Search repos</span>
          <Search className="repo-list__icon" size={18} />
          <input
            className="field__input"
            type="search"
            placeholder="Search repos"
            value={search}
            onChange={(event) => change({ search: event.target.value })}
          />
        </label>
        <select
          className="select"
          aria-label="Language"
          value={language}
          onChange={(event) => change({ language: event.target.value })}
        >
          <option value="">All languages</option>
          {languages.map((name) => (
            <option key={name}>{name}</option>
          ))}
        </select>
        <select
          className="select"
          aria-label="Sort by"
          value={sort}
          onChange={(event) => change({ sort: event.target.value })}
        >
          {SORTS.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </search>
      <p className="note" role="status">
        {filtered
          ? `${found.length} of ${formatCount(repos.length, 'repo')}`
          : formatCount(repos.length, 'repo')}
        . Views are from the last 30 days.
      </p>
      {found.length > 0 ? (
        <ul className="repo-list__rows card" ref={rows}>
          {found.slice(0, limit).map((repo) => (
            <RepoRow key={repo.id} repo={repo} />
          ))}
        </ul>
      ) : (
        <div className="state">
          <p className="state__text">No repos match your search.</p>
          <button className="button button--secondary" type="button" onClick={clear}>
            Clear search and filter
          </button>
        </div>
      )}
      {found.length > limit && (
        <button className="button button--secondary repo-list__more" type="button" onClick={showMore}>
          Show more repos
        </button>
      )}
    </div>
  )
}

export default RepoList
