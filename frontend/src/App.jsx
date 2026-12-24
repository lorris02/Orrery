import { Navigate, Route, Routes, useLocation } from 'react-router'
import AccountSettings from './components/AccountSettings.jsx'
import AlertSettings from './components/AlertSettings.jsx'
import AppLayout from './components/AppLayout.jsx'
import AppearanceSettings from './components/AppearanceSettings.jsx'
import AuthLayout from './components/AuthLayout.jsx'
import DangerZone from './components/DangerZone.jsx'
import GithubSettings from './components/GithubSettings.jsx'
import Changelog from './pages/Changelog.jsx'
import Contact from './pages/Contact.jsx'
import ForgotPassword from './pages/ForgotPassword.jsx'
import Landing from './pages/Landing.jsx'
import Login from './pages/Login.jsx'
import NotFound from './pages/NotFound.jsx'
import Overview from './pages/Overview.jsx'
import Privacy from './pages/Privacy.jsx'
import Profile from './pages/Profile.jsx'
import Repo from './pages/Repo.jsx'
import Repos from './pages/Repos.jsx'
import ResetPassword from './pages/ResetPassword.jsx'
import Settings from './pages/Settings.jsx'
import Signup from './pages/Signup.jsx'
import Status from './pages/Status.jsx'
import Terms from './pages/Terms.jsx'
import Verify from './pages/Verify.jsx'
import { useSession } from './session.js'
import { useFadedLocation } from './useFadedLocation.js'

function SettingsStart() {
  const { search } = useLocation()
  const tab = search.includes('github=') ? 'github' : 'account'
  return <Navigate to={`/settings/${tab}${search}`} replace />
}

function App() {
  const hasSession = useSession()
  const location = useFadedLocation()

  return (
    <Routes location={location}>
      <Route element={<AuthLayout />}>
        <Route path="/signup" element={<Signup />} />
        <Route path="/verify" element={<Verify />} />
        <Route path="/login" element={<Login />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
      </Route>
      <Route element={<AppLayout />}>
        {hasSession && <Route path="/" element={<Overview />} />}
        <Route path="/repos" element={<Repos />} />
        <Route path="/repos/:id" element={<Repo />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/settings" element={<Settings />}>
          <Route index element={<SettingsStart />} />
          <Route path="account" element={<AccountSettings />} />
          <Route path="appearance" element={<AppearanceSettings />} />
          <Route path="alerts" element={<AlertSettings />} />
          <Route path="github" element={<GithubSettings />} />
          <Route path="danger" element={<DangerZone />} />
        </Route>
        {hasSession && <Route path="*" element={<NotFound inApp />} />}
      </Route>
      {!hasSession && <Route path="/" element={<Landing />} />}
      <Route path="/features" element={<Landing />} />
      <Route path="/changelog" element={<Changelog />} />
      <Route path="/status" element={<Status />} />
      <Route path="/privacy" element={<Privacy />} />
      <Route path="/contact" element={<Contact />} />
      <Route path="/terms" element={<Terms />} />
      {!hasSession && <Route path="*" element={<NotFound />} />}
    </Routes>
  )
}

export default App
