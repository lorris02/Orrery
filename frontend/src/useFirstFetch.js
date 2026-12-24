import { useEffect } from 'react'

const POLL_MS = 5000

export function useFirstFetch({ connection, dashboard, repos, notifications }) {
  const running = connection.data?.first_fetch === true
  const reloadConnection = connection.reload
  const reloadDashboard = dashboard.reload
  const reloadRepos = repos.reload
  const reloadNotifications = notifications.reload

  useEffect(() => {
    if (!running) return undefined
    const timer = setInterval(() => {
      reloadConnection()
      reloadDashboard()
    }, POLL_MS)
    return () => {
      clearInterval(timer)
      // The last answer can be older than the data that ended the wait.
      reloadDashboard()
      reloadRepos()
      reloadNotifications()
    }
  }, [running, reloadConnection, reloadDashboard, reloadRepos, reloadNotifications])

  return running
}
