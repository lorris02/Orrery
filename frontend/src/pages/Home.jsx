import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { getCurrentUser, logOut } from '../api.js'
import Dashboard from '../components/Dashboard.jsx'
import { SERVER_ERROR, useApi } from '../useApi.js'

function Home() {
  const { data: user, error } = useApi(getCurrentUser)
  const [logOutError, setLogOutError] = useState('')
  const navigate = useNavigate()

  async function handleLogOut() {
    setLogOutError('')
    try {
      const response = await logOut()
      if (response.ok) navigate('/login', { replace: true })
      else setLogOutError(SERVER_ERROR)
    } catch {
      setLogOutError(SERVER_ERROR)
    }
  }

  return (
    <div>
      <Dashboard />
      <section className="card card--spaced">
        <h2 className="card__title">Your account</h2>
        {(error || logOutError) && (
          <p className="card__notice" role="alert">
            {error || logOutError}
          </p>
        )}
        {!user && !error && <p className="card__notice">Loading…</p>}
        {user && (
          <>
            <p className="card__notice">Logged in as {user.email}</p>
            <Link className="button" to="/repos">
              Your repos
            </Link>
            <div className="card__footer">
              <button className="button button--secondary" type="button" onClick={handleLogOut}>
                Log out
              </button>
              <p className="card__text">
                <Link to="/settings">Settings</Link>
              </p>
            </div>
          </>
        )}
      </section>
    </div>
  )
}

export default Home
