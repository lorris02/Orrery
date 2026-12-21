import { useEffect, useState } from 'react'
import { getHealth, getJobsHealth } from '../api.js'
import PublicPage from '../components/PublicPage.jsx'
import SlowNotice from '../components/SlowNotice.jsx'
import { usePageTitle } from '../usePageTitle.js'

const PARTS = [
  { key: 'server', name: 'Server', use: 'Logging in and showing your data', load: getHealth },
  { key: 'checks', name: 'Hourly checks', use: 'Reading GitHub and sending alerts', load: getJobsHealth },
]

const TEXT = { checking: 'Checking…', working: 'Working', failing: 'Not working' }

function Status() {
  const [states, setStates] = useState({})
  const [round, setRound] = useState(0)
  usePageTitle('Status')

  useEffect(() => {
    let active = true
    PARTS.forEach(async ({ key, load }) => {
      const ok = await load().then(
        (response) => response.ok,
        () => false,
      )
      if (active) setStates((all) => ({ ...all, [key]: ok ? 'working' : 'failing' }))
    })
    return () => {
      active = false
    }
  }, [round])

  function checkAgain() {
    setStates({})
    setRound(round + 1)
  }

  return (
    <PublicPage>
      <div className="legal">
        <h1 className="page__title">Status</h1>
        <SlowNotice waiting={!states.server} />
        <div role="status">
          <dl className="legal__list">
            {PARTS.map(({ key, name, use }) => {
              const state = states[key] ?? 'checking'
              return (
                <div className="legal__row" key={key}>
                  <dt>
                    {name}
                    <span className="note status__use">{use}</span>
                  </dt>
                  <dd className={`status__state status__state--${state}`}>{TEXT[state]}</dd>
                </div>
              )
            })}
          </dl>
        </div>
        <button className="button button--secondary" type="button" onClick={checkAgain}>
          Check again
        </button>
      </div>
    </PublicPage>
  )
}

export default Status
