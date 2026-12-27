import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useOutletContext, useSearchParams } from 'react-router'
import { API_URL, getDashboard } from '../api.js'
import ChangeDetail from '../components/ChangeDetail.jsx'
import ChangeList from '../components/ChangeList.jsx'
import ChangeText from '../components/ChangeText.jsx'
import ExampleWall from '../components/ExampleWall.jsx'
import InstallApp from '../components/InstallApp.jsx'
import Loading from '../components/Loading.jsx'
import Summary from '../components/Summary.jsx'
import { formatCount, formatNumber } from '../format.js'
import { showToast } from '../toast.js'
import { useApi } from '../useApi.js'
import { useChangeKeys } from '../useChangeKeys.js'
import { focusLinkTo } from '../useFadedLocation.js'
import { useFirstFetch } from '../useFirstFetch.js'
import { useMediaQuery } from '../useMediaQuery.js'
import { usePageTitle } from '../usePageTitle.js'
import { useReloadOnReturn } from '../useReloadOnReturn.js'
import { useVisitNumber } from '../visitNumber.js'

function ConnectGithub() {
  return (
    <div className="page connect">
      <div>
        <h1 className="page__title">Save the 14 days GitHub still has</h1>
        <p>
          GitHub deletes your views and clones after two weeks. Connect your account, and Orrery
          saves what’s left today and every new day after that.
        </p>
        <ol className="connect__steps">
          <li>Connect your GitHub account.</li>
          <li>Install Orrery on the repos you want to track.</li>
        </ol>
        <a className="button" href={`${API_URL}/github/connect`}>
          Connect GitHub
        </a>
        <p className="note">Orrery can only read. It can’t change anything on GitHub.</p>
      </div>
      <figure className="connect__days">
        <ExampleWall onlyGithub />
        <figcaption className="note">
          The green days can still be saved. Tomorrow the oldest one is gone.
        </figcaption>
      </figure>
    </div>
  )
}

function Reconnect() {
  return (
    <section className="notice notice--action" aria-labelledby="stopped-title">
      <h2 className="notice__title" id="stopped-title">
        Tracking has stopped
      </h2>
      <p>
        Orrery no longer has access to your GitHub account. Reconnect it to continue. Your
        saved history is still here.
      </p>
      <Link className="button" to="/settings/github">
        Go to Settings
      </Link>
    </section>
  )
}

function Notices({ stopped, missing, fetching, needsInstall }) {
  return (
    <>
      <div role="status">
        {fetching && (
          <p className="notice">
            We’re pulling your GitHub data. This usually takes a few minutes.
          </p>
        )}
        {missing && <p className="notice">This change isn’t in your list anymore.</p>}
      </div>
      {stopped && <Reconnect />}
      {needsInstall && <InstallApp />}
    </>
  )
}

function weekChange(change) {
  if (change === 0) return ''
  return ` (${change > 0 ? '+' : '−'}${formatNumber(Math.abs(change))} in 7 days)`
}

function Header({ data, notifications }) {
  const title = useRef(null)

  function markAll() {
    // The button goes away once everything is read, so the focus needs a new place.
    title.current.focus()
    notifications.markAllRead()
  }

  return (
    <header className="inbox__header">
      <h1 className="page__title inbox__title" ref={title} tabIndex={-1}>
        Overview
      </h1>
      {notifications.data?.unread_count > 0 && (
        <button className="link-button inbox__mark-all" type="button" onClick={markAll}>
          Mark all as read
        </button>
      )}
      {data && (
        <p className="note">
          {data.followers !== null && (
            <span className="inbox__total">
              {formatCount(data.followers, 'follower')}
              {weekChange(data.followers_change)}
            </span>
          )}
          <span className="inbox__total">
            {formatCount(data.stars, 'star')}
            {weekChange(data.stars_change)}
          </span>
        </p>
      )}
    </header>
  )
}

// On a phone the change replaces the list, and with it the list's own keys.
function usePhoneChange({ item, notifications, enabled }) {
  const navigate = useNavigate()
  const opened = useRef(null)
  const id = item?.id

  useChangeKeys({
    enabled: enabled && Boolean(item),
    onStep: (by) => {
      const items = notifications.data.notifications
      const next = items[items.indexOf(item) + by]
      if (next) navigate(`/?change=${next.id}`, { replace: true })
    },
    onMarkRead: () => {
      if (!item.read_at) notifications.markRead(id)
    },
  })

  useEffect(() => {
    if (enabled && !id && opened.current) focusLinkTo(`/?change=${opened.current}`)
    opened.current = id
  }, [enabled, id])
}

function Overview() {
  const dashboard = useApi(getDashboard)
  const { notifications, connection, repos, refresh } = useOutletContext()
  const fetching = useFirstFetch({ connection, dashboard, repos, notifications })
  const [searchParams, setSearchParams] = useSearchParams()
  const justConnected = searchParams.get('github') === 'connected'
  const onPhone = useMediaQuery('(width < 48rem)')
  const [expanded, setExpanded] = useState(false)
  const selected = Number(searchParams.get('change')) || null
  const item = notifications.data?.notifications.find((change) => change.id === selected)
  const { canShowMore, loadingMore, searchOlder } = notifications
  const searching = Boolean(selected && notifications.data && !item && canShowMore)
  const waiting = selected && !notifications.error && (!notifications.data || searching)
  const missing = selected && notifications.data && !item && !canShowMore
  const { data } = dashboard
  const visit = useVisitNumber()
  usePhoneChange({ item, notifications, enabled: onPhone })
  usePageTitle('Overview')
  useReloadOnReturn(dashboard.reload)

  useEffect(() => {
    if (!justConnected) return
    showToast('GitHub is connected')
    // A reload must not show it again.
    setSearchParams({}, { replace: true })
  }, [justConnected, setSearchParams])

  useEffect(() => {
    // An old link can point past the changes loaded so far.
    if (searching && !loadingMore) searchOlder()
  }, [searching, loadingMore, searchOlder])

  if (data && !data.connected) return <ConnectGithub />

  const notices = (
    <Notices
      stopped={data?.needs_reconnect}
      missing={missing}
      fetching={fetching}
      needsInstall={
        connection.data?.app_installed === false && !data?.needs_reconnect && !refresh.running
      }
    />
  )
  // A new key loads the charts again once the first data is there, and closes the selected day.
  const summary = <Summary key={`${fetching} ${visit}`} dashboard={dashboard} />

  const detail = item && (
    <ChangeDetail
      key={item.id}
      item={item}
      username={connection.data?.username}
      onRead={notifications.markRead}
      onPhone={onPhone}
    />
  )

  if (onPhone) {
    if (waiting) return <Loading what="this change" size="chart" />
    if (detail) return detail
    return (
      <>
        <Header data={data} notifications={notifications} />
        <div className="inbox__notices">{notices}</div>
        <ChangeList
          notifications={notifications}
          selected={null}
          onExpand={expanded ? undefined : () => setExpanded(true)}
        />
        {summary}
      </>
    )
  }
  return (
    <div className="inbox">
      <p className="visually-hidden" role="status">
        {item && (
          <>
            Showing: <ChangeText type={item.type} data={item.data} />
          </>
        )}
      </p>
      <section className="inbox__list" aria-label="Changes">
        <Header data={data} notifications={notifications} />
        <ChangeList notifications={notifications} selected={selected} withSummary />
      </section>
      <section className="inbox__detail" aria-label="Details" key={item?.id}>
        {notices}
        {waiting ? (
          <Loading what="this change" size="chart" />
        ) : (
          (detail ?? summary)
        )}
      </section>
    </div>
  )
}

export default Overview
