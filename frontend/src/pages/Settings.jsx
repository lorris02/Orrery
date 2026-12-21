import { NavLink, Outlet, useOutletContext } from 'react-router'
import { usePageTitle } from '../usePageTitle.js'

const TABS = [
  ['account', 'Account'],
  ['appearance', 'Appearance'],
  ['alerts', 'Notifications'],
  ['github', 'Connected GitHub'],
  ['danger', 'Danger zone'],
]

function Settings() {
  const context = useOutletContext()
  usePageTitle('Settings')

  return (
    <div className="page">
      <h1 className="page__title">Settings</h1>
      <div className="settings">
        <nav className="settings__nav" aria-label="Settings">
          {TABS.map(([path, label]) => (
            <NavLink className="settings__tab" key={path} to={`/settings/${path}`} replace>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="settings__main">
          <Outlet context={context} />
        </div>
      </div>
    </div>
  )
}

export default Settings
