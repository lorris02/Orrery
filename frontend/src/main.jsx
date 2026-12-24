import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import '@fontsource-variable/onest'
import './appearance.js'
import './tokens.css'
import './index.css'
import './layout.css'
import './overview.css'
import './repo.css'
import './account.css'
import './landing.css'
import './auth.css'
import './footer.css'
import './popover.css'
import './dialog.css'
import './motion.css'
import { warmUp } from './api.js'
import App from './App.jsx'
import ErrorBoundary from './components/ErrorBoundary.jsx'
import Toast from './components/Toast.jsx'

warmUp()

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ErrorBoundary>
      <BrowserRouter>
        <App />
      </BrowserRouter>
      <Toast />
    </ErrorBoundary>
  </StrictMode>,
)
