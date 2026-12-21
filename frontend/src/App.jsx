import { useEffect, useState } from 'react'
import { API_URL } from './api.js'

const STATUS_TEXT = {
  checking: 'Checking…',
  ok: 'Online',
  down: 'Unreachable',
}

function App() {
  const [status, setStatus] = useState('checking')

  useEffect(() => {
    const controller = new AbortController()
    fetch(`${API_URL}/health`, { signal: controller.signal })
      .then((response) => setStatus(response.ok ? 'ok' : 'down'))
      .catch((error) => {
        if (error.name !== 'AbortError') setStatus('down')
      })
    return () => controller.abort()
  }, [])

  return (
    <main className="hello">
      <h1 className="hello__title">GitHub Tracker</h1>
      <p className="hello__status">
        Backend:{' '}
        <output className={`hello__badge hello__badge--${status}`}>
          {STATUS_TEXT[status]}
        </output>
      </p>
    </main>
  )
}

export default App
