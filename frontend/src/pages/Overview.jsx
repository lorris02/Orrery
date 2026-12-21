import { useState } from 'react'
import { Link, useOutletContext, useSearchParams } from 'react-router'
import { API_URL, getDashboard } from '../api.js'
import ChangeDetail from '../components/ChangeDetail.jsx'
import ChangeList from '../components/ChangeList.jsx'
import Loading from '../components/Loading.jsx'
import Summary from '../components/Summary.jsx'
import { formatCount } from '../format.js'
import { useApi } from '../useApi.js'
import { useMediaQuery } from '../useMediaQuery.js'
import { usePageTitle } from '../usePageTitle.js'

function ConnectGithub() {
  return (
    <div className="page">
      <h1 className="page__title">Connect GitHub to start your history</h1>
      <p>
        GitHub deletes traffic after 14 days. Once it’s connected, every day is saved here, along
        with followers, stars, and forks. The app only asks for read-only access.
      </p>
      <a className="button" href={`${API_URL}/github/connect`}>
        Connect GitHub
      </a>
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
        GitHub Tracker no longer has access to your GitHub account. Reconnect it to continue. Your
        saved history is still here.
      </p>
      <Link className="button" to="/settings/github">
        Go to Settings
      </Link>
    </section>
  )
}

function Header({ data }) {
  return (
    <header className="inbox__header">
      <h1 className="page__title">Overview</h1>
      {data && (
        <p className="note">
          {data.followers !== null && `${formatCount(data.followers, 'follower')}, `}
          {formatCount(data.stars, 'star')}
        </p>
      )}
    </header>
  )
}

function Overview() {
  const dashboard = useApi(getDashboard)
  const { notifications, connection } = useOutletContext()
  const [searchParams] = useSearchParams()
  const onPhone = useMediaQuery('(width < 48rem)')
  const [expanded, setExpanded] = useState(false)
  const selected = Number(searchParams.get('change')) || null
  const item = notifications.data?.notifications.find((change) => change.id === selected)
  const waiting = selected && !notifications.data && !notifications.error
  const { data } = dashboard
  usePageTitle('Overview')

  if (data && !data.connected) return <ConnectGithub />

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
        <Header data={data} />
        {data?.needs_reconnect && <Reconnect />}
        <ChangeList
          notifications={notifications}
          selected={null}
          onExpand={expanded ? undefined : () => setExpanded(true)}
        />
        <Summary dashboard={dashboard} />
      </>
    )
  }
  return (
    <div className="inbox">
      <section className="inbox__list" aria-label="Changes">
        <Header data={data} />
        <ChangeList notifications={notifications} selected={selected} withSummary />
      </section>
      <section className="inbox__detail" aria-label="Details">
        {data?.needs_reconnect && <Reconnect />}
        {waiting ? (
          <Loading what="this change" size="chart" />
        ) : (
          (detail ?? <Summary dashboard={dashboard} />)
        )}
      </section>
    </div>
  )
}

export default Overview
