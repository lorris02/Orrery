import { useEffect, useRef } from 'react'
import { ChartColumn } from 'lucide-react'
import { Link, useOutletContext } from 'react-router'
import { formatDay, formatTime } from '../format.js'
import { hasModifier, isInOverlay, isTyping } from '../keys.js'
import { changesTiming } from '../timing.js'
import BusyButton from './BusyButton.jsx'
import ChangeMark from './ChangeMark.jsx'
import ChangeText from './ChangeText.jsx'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'

const STEPS = { j: 1, ArrowDown: 1, k: -1, ArrowUp: -1 }

function groupByDay(items) {
  const days = new Map()
  items.forEach((item) => {
    const day = formatDay(item.created_at)
    days.set(day, [...(days.get(day) ?? []), item])
  })
  return [...days]
}

function useListKeys(list, onMarkRead) {
  useEffect(() => {
    function handleKey(event) {
      const { target } = event
      // Caps Lock turns the letters into capitals.
      const key = event.key.length === 1 ? event.key.toLowerCase() : event.key
      if (hasModifier(event) || isTyping(event) || isInOverlay(event)) return
      if (key === 'e') {
        onMarkRead()
        return
      }
      const inList = list.current.contains(target)
      if (!(key in STEPS) || (key.startsWith('Arrow') && !inList)) return
      event.preventDefault()
      const rows = [...list.current.querySelectorAll('.change')]
      const focused = rows.indexOf(document.activeElement)
      const now = focused < 0 ? rows.findIndex((row) => row.hasAttribute('aria-current')) : focused
      const next = rows[Math.min(rows.length - 1, Math.max(0, now + STEPS[key]))]
      next?.click()
      next?.focus()
    }
    document.addEventListener('keydown', handleKey)
    return () => document.removeEventListener('keydown', handleKey)
  }, [list, onMarkRead])
}

function Row({ item, selected }) {
  return (
    <Link
      className={item.read_at ? 'change' : 'change change--unread'}
      to={`/?change=${item.id}`}
      replace={selected !== null}
      aria-current={item.id === selected ? 'true' : undefined}
    >
      <ChangeMark type={item.type} logins={item.data.logins} avatars={item.avatars} />
      <span className="change__text">
        <ChangeText type={item.type} data={item.data} />
      </span>
      <span className="change__when">
        {!item.read_at && (
          <span className="change__dot">
            <span className="visually-hidden">Unread, </span>
          </span>
        )}
        <time dateTime={item.created_at}>{formatTime(item.created_at)}</time>
      </span>
    </Link>
  )
}

const FIRST_SHOWN = 5

function ChangeList({ notifications, selected, withSummary, onExpand }) {
  const { data, error, retry, markRead, canShowMore, loadingMore, showMore } = notifications
  const { connection } = useOutletContext()
  const list = useRef(null)
  const current = data?.notifications.find((item) => item.id === selected)
  const items = data?.notifications ?? []
  const shown = onExpand ? items.slice(0, FIRST_SHOWN) : items
  const hasMore = canShowMore || shown.length < items.length
  useListKeys(list, () => {
    if (current && !current.read_at) markRead(current.id)
  })

  function showOlder() {
    // This button goes away with the last page, so the focus moves to the last change.
    ;[...list.current.querySelectorAll('.change')].at(-1)?.focus({ preventScroll: true })
    ;(onExpand ?? showMore)()
  }

  return (
    <div className="changes" ref={list}>
      {withSummary && (
        <Link className="change" to="/" replace={Boolean(current)} aria-current={current ? undefined : 'true'}>
          <span className="glyph glyph--medium glyph--all">
            <ChartColumn size={17} />
          </span>
          <span className="change__text">
            <strong>All repos</strong>
          </span>
          <span className="change__when">90 days</span>
        </Link>
      )}
      {error && !data && <LoadError what="Your changes" onRetry={retry} />}
      {!data && !error && <Loading what="your changes" size="changes" />}
      {data?.notifications.length === 0 && (
        <p className="changes__empty">{changesTiming(connection.data)}</p>
      )}
      {groupByDay(shown).map(([day, items]) => (
        <section key={day}>
          <h2 className="changes__day">{day}</h2>
          {items.map((item) => (
            <Row key={item.id} item={item} selected={current ? selected : null} />
          ))}
        </section>
      ))}
      {error && data?.has_more && <LoadError what="Older changes" onRetry={retry} />}
      {hasMore && !error && (
        <BusyButton
          className="button button--secondary changes__more"
          type="button"
          busy={loadingMore}
          onClick={showOlder}
        >
          Show older
        </BusyButton>
      )}
      {withSummary && data?.notifications.length > 0 && (
        <p className="changes__keys">
          <kbd className="key">J</kbd> <kbd className="key">K</kbd> to move,{' '}
          <kbd className="key">E</kbd> to mark as read,{' '}
          <kbd className="key">?</kbd> for all shortcuts
        </p>
      )}
    </div>
  )
}

export default ChangeList
