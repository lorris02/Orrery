import { Link, Navigate, Outlet, Route, Routes, useMatch } from 'react-router'
import Notifications from './components/Notifications.jsx'
import ForgotPassword from './pages/ForgotPassword.jsx'
import Home from './pages/Home.jsx'
import Login from './pages/Login.jsx'
import Repo from './pages/Repo.jsx'
import Repos from './pages/Repos.jsx'
import ResetPassword from './pages/ResetPassword.jsx'
import Settings from './pages/Settings.jsx'
import Signup from './pages/Signup.jsx'
import Verify from './pages/Verify.jsx'

function SignedInLayout() {
  return (
    <div className="layout">
      <Outlet />
      <Notifications />
    </div>
  )
}

function App() {
  const matches = [useMatch('/'), useMatch('/repos/*'), useMatch('/settings')]
  const wide = matches.some(Boolean)

  return (
    <main className={wide ? 'page page--wide' : 'page'}>
      <h1 className="page__title">
        <Link className="page__home" to="/">
          GitHub Tracker
        </Link>
      </h1>
      <Routes>
        <Route path="/signup" element={<Signup />} />
        <Route path="/verify" element={<Verify />} />
        <Route path="/login" element={<Login />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route element={<SignedInLayout />}>
          <Route path="/" element={<Home />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/repos" element={<Repos />} />
          <Route path="/repos/:id" element={<Repo />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </main>
  )
}

export default App
