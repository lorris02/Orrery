import { useCallback, useEffect, useRef, useState } from 'react'
import { ChevronLeft, ChevronRight, X } from 'lucide-react'
import { Link } from 'react-router'
import { getDayTraffic } from '../api.js'
import {
  DAY_MS,
  formatCount,
  formatDayTitle,
  isOnGithub,
  toDateText,
} from '../format.js'
import { useApi } from '../useApi.js'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'

const CLOSE_AFTER_PX = 80
const ON_PHONE = '(width < 48rem)'

function useSheetDrag(onClose) {
  const [drag, setDrag] = useState(null)
  const distance = drag ? Math.max(0, drag.now - drag.start) : 0

  return {
    distance,
    handlers: {
      onPointerDown(event) {
        if (event.target.closest('button') || !window.matchMedia(ON_PHONE).matches) return
        event.currentTarget.setPointerCapture(event.pointerId)
        setDrag({ start: event.clientY, now: event.clientY })
      },
      onPointerMove(event) {
        if (drag) setDrag({ ...drag, now: event.clientY })
      },
      onPointerUp() {
        setDrag(null)
        if (distance > CLOSE_AFTER_PX) onClose()
      },
      onPointerCancel() {
        setDrag(null)
      },
    },
  }
}

function RepoTraffic({ date, kind }) {
  const load = useCallback(() => getDayTraffic(date), [date])
  const { data, error, reload } = useApi(load)
  const word = kind === 'views' ? 'view' : 'clone'

  if (error) return <LoadError what="The repos of this day" onRetry={reload} />
  if (data?.date !== date) return <Loading what="the repos of this day" size="list" />

  const repos = data.repos
    .filter((repo) => repo[kind] > 0)
    .sort((one, other) => other[kind] - one[kind])
  if (repos.length === 0) return <p className="note">No repo had {word}s that day.</p>

  return (
    <ul className="day-repos">
      {repos.map((repo) => (
        <li key={repo.id}>
          <Link className="day-repos__link" to={`/repos/${repo.id}?day=${date}`}>
            <span className="day-repos__name">{repo.name}</span>
            <span className="day-repos__amount">{formatCount(repo[kind], word)}</span>
            <span
              className="day-repos__bar"
              style={{ width: `${(repo[kind] / repos[0][kind]) * 100}%` }}
            />
          </Link>
        </li>
      ))}
    </ul>
  )
}

function DayDetail({ days, time, kind, onSelect, onClose }) {
  const sheet = useRef(null)
  const { distance, handlers } = useSheetDrag(onClose)
  const date = toDateText(time)
  const day = days.find((item) => item.date === date)
  const place = isOnGithub(time) ? 'github' : 'kept'

  useEffect(() => {
    if (!window.matchMedia(ON_PHONE).matches) return
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const section = sheet.current.closest('.section')
    const chart = section.querySelector('.day-picker') ?? section
    chart.scrollIntoView({ block: 'start', behavior: still ? 'auto' : 'smooth' })
  }, [])

  useEffect(() => {
    function handleKey(event) {
      if (event.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', handleKey)
    return () => document.removeEventListener('keydown', handleKey)
  })

  return (
    <section
      className={`day day--${place}`}
      aria-label="Selected day"
      ref={sheet}
      style={{ translate: `0 ${distance}px` }}
    >
      <header className="day__header" {...handlers}>
        <div className="day__title" aria-live="polite">
          <h3 className="day__date">{formatDayTitle(time)}</h3>
          {day ? (
            <p className="day__facts">
              {formatCount(day.views, 'view')}, {formatCount(day.clones, 'clone')}
              <span className={`day__place wall__place--${place}`}>
                {place === 'github' ? 'Still on GitHub' : 'Only here'}
              </span>
            </p>
          ) : (
            <p className="day__facts">Not saved</p>
          )}
        </div>
        <div className="day__buttons">
          <button
            className="button button--secondary button--icon"
            type="button"
            aria-label="Day before"
            disabled={date <= days[0].date}
            onClick={() => onSelect(time - DAY_MS)}
          >
            <ChevronLeft size={18} />
          </button>
          <button
            className="button button--secondary button--icon"
            type="button"
            aria-label="Day after"
            disabled={date >= days.at(-1).date}
            onClick={() => onSelect(time + DAY_MS)}
          >
            <ChevronRight size={18} />
          </button>
          <button
            className="button button--secondary button--icon"
            type="button"
            aria-label="Close"
            onClick={onClose}
          >
            <X size={18} />
          </button>
        </div>
      </header>
      <div className="day__content">{day && <RepoTraffic date={date} kind={kind} />}</div>
    </section>
  )
}

export default DayDetail
