import PublicPage from '../components/PublicPage.jsx'
import { usePageTitle } from '../usePageTitle.js'

const RELEASES = [
  {
    version: '0.9.0',
    date: 'December 21, 2026',
    changes: [
      'Select a day in the overview chart to see which repos the traffic came from.',
      'Search, filter, and sort your repos. Each repo shows its views of the last 30 days.',
      'Refresh tells you what changed, and you can see when the next check is.',
      'Choose a light or dark theme and an accent color.',
      'Change your email and password in Settings.',
      'New passwords need 12 characters and can’t be in a known data breach.',
      'Logging out ends the session on the server.',
    ],
  },
]

function Changelog() {
  usePageTitle('Changelog')

  return (
    <PublicPage>
      <article className="legal">
        <h1 className="page__title">Changelog</h1>
        {RELEASES.map(({ version, date, changes }) => (
          <section key={version}>
            <h2 className="section__title">Version {version}</h2>
            <p className="note">{date}</p>
            <ul>
              {changes.map((change) => (
                <li key={change}>{change}</li>
              ))}
            </ul>
          </section>
        ))}
      </article>
    </PublicPage>
  )
}

export default Changelog
