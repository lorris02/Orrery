import { Link } from 'react-router'
import PublicPage from '../components/PublicPage.jsx'
import { usePageTitle } from '../usePageTitle.js'

function Terms() {
  usePageTitle('Terms')

  return (
    <PublicPage>
      <article className="legal">
        <h1 className="page__title">Terms</h1>
        <p className="note">Last changed December 21, 2026</p>
        <p>
          GitHub Tracker is a free service run by Jonathan Ilori. By creating an account, you agree
          to these terms.
        </p>

        <h2 className="section__title">Your account</h2>
        <ul>
          <li>Connect only a GitHub account that is yours.</li>
          <li>Keep your password to yourself.</li>
          <li>You can delete your account at any time in Settings.</li>
        </ul>

        <h2 className="section__title">What isn’t allowed</h2>
        <ul>
          <li>Trying to reach other people’s data</li>
          <li>Overloading the service or getting around its limits</li>
          <li>Using the service to harass the people who follow you</li>
        </ul>
        <p>An account that does this can be closed.</p>

        <h2 className="section__title">What you can expect</h2>
        <p>
          The service is provided as it is, without a guarantee. It can be slow or unavailable, and
          days of traffic can be missing. Don’t use it as the only copy of data you can’t lose.
        </p>
        <p>
          As far as the law allows, Jonathan Ilori isn’t liable for losses caused by using the
          service.
        </p>

        <h2 className="section__title">Your data</h2>
        <p>
          Your data stays yours. The <Link to="/privacy">privacy policy</Link> says what is stored
          and for how long.
        </p>

        <h2 className="section__title">Changes</h2>
        <p>
          The service and these terms can change. If a change matters to you, or if the service
          ends, you get an email first.
        </p>
        <p>GitHub Tracker isn’t made or endorsed by GitHub.</p>
      </article>
    </PublicPage>
  )
}

export default Terms
