import { useEffect, useState } from 'react'
import { getRefresh, startRefresh } from './api.js'
import { formatCount, formatNextCheck } from './format.js'
import { showToast } from './toast.js'

const POLL_MS = 2000

const START_ERROR = {
  409: 'Connect GitHub in Settings first.',
  429: 'Too many refreshes. Try again in 15 minutes.',
}

const CHANGES = [
  ['star', 'new star'],
  ['unstar', 'lost star'],
  ['fork', 'new fork'],
  ['follow', 'new follower'],
  ['unfollow', 'lost follower'],
]

function describeResult(changes, nextCheck) {
  const found = CHANGES.filter(([type]) => changes?.[type]).map(([type, word]) =>
    formatCount(changes[type], word),
  )
  if (found.length > 0) return `Refreshed. ${found.join(', ')}.`
  return ['Refreshed. No changes.', formatNextCheck(nextCheck)].filter(Boolean).join(' ')
}

export function useRefresh({ connection, repos, notifications }) {
  const [started, setStarted] = useState(false)
  const [failed, setFailed] = useState(false)
  const importing = repos.data?.import_status === 'running'
  const running = started || importing
  const nextCheck = connection.data?.next_check_at
  const reloads = [connection.reload, repos.reload, notifications.reload]

  async function start() {
    setStarted(true)
    setFailed(false)
    try {
      const response = await startRefresh()
      if (response.ok) return
      const text = START_ERROR[response.status]
      showToast(text ?? 'Not refreshed. The server had a problem.', text ? null : start)
    } catch {
      showToast('Not refreshed. The server didn’t respond.', start)
    }
    setFailed(true)
    setStarted(false)
  }

  async function poll() {
    try {
      const response = await getRefresh()
      const result = response.ok ? await response.json() : null
      if (!result || result.status === 'running') return
      reloads.forEach((reload) => reload())
      setFailed(result.status === 'failed')
      if (!started) return
      setStarted(false)
      if (result.status === 'failed') showToast('Not refreshed. GitHub couldn’t be read.', start)
      else showToast(describeResult(result.changes, nextCheck))
    } catch {
      // The next poll tries again.
    }
  }

  useEffect(() => {
    if (!running) return undefined
    const timer = setInterval(poll, POLL_MS)
    return () => clearInterval(timer)
  })

  return { running, failed, start }
}
