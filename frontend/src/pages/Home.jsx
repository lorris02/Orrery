import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { getCurrentUser, logOut } from '../api.js'

const SERVER_ERROR = "Can't reach the server. Please try again."

function Home() {
  const [user, setUser] = useState(null)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    let active = true

    async function loadUser() {
      try {
        const response = await getCurrentUser()
        const body = response.ok ? await response.json() : null
        if (!active) return
        if (body) setUser(body)
        else if (response.status === 401) navigate('/login', { replace: true })
        else setError(SERVER_ERROR)
      } catch {
        if (active) setError(SERVER_ERROR)
      }
    }

    loadUser()
    return () => {
      active = false
    }
  }, [navigate])

  async function handleLogOut() {
    setError('')
    try {
      const response = await logOut()
      if (response.ok) navigate('/login', { replace: true })
      else setError(SERVER_ERROR)
    } catch {
      setError(SERVER_ERROR)
    }
  }

  return (
    <section className="card">
      <h2 className="card__title">Your account</h2>
      {error && (
        <p className="card__notice" role="alert">
          {error}
        </p>
      )}
      {!user && !error && <p className="card__notice">Loading…</p>}
      {user && (
        <>
          <p className="card__notice">Logged in as {user.email}</p>
          <button className="button button--secondary" type="button" onClick={handleLogOut}>
            Log out
          </button>
          <div className="card__footer">
            <p className="card__text">
              <Link to="/settings">Settings</Link>
            </p>
          </div>
        </>
      )}
    </section>
  )
}

export default Home
