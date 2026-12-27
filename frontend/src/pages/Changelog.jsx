import PublicPage from '../components/PublicPage.jsx'
import { usePageTitle } from '../usePageTitle.js'

const RELEASES = [
  {
    version: '0.11.1',
    date: 'December 27, 2026',
    changes: [
      'J, K, and E also work on small windows while a change is open.',
      'After going back, the keyboard continues where you left off.',
      'Screen readers say which change, day, or page you opened, and how many results a search has.',
      'The Repos page stays quick with hundreds of repos.',
      'Referring sites are kept daily for 90 days, then one day in every 14. Views and clones stay daily for good.',
      'Large browser text, 400% zoom, and high contrast mode work better.',
      'Codes arrive sooner after an email outage, and Alerts tells you if your address was refused.',
    ],
  },
  {
    version: '0.11.0',
    date: 'December 27, 2026',
    changes: [
      'Lost your old Orrery account? Sign in to GitHub from a new one and move your history there.',
      'Before you disconnect GitHub, you see what’s saved and what GitHub no longer has.',
      'A repo that moves to another owner starts with an empty history there. Yours stays with you.',
    ],
  },
  {
    version: '0.10.0',
    date: 'December 27, 2026',
    changes: [
      'Your traffic is saved as soon as you connect GitHub, instead of after the next check.',
      'Overview shows how many views are saved only here, and compares your last 14 days with the 14 before.',
      'One very busy day no longer makes every other day look flat.',
      'Follower and star charts show how much you’ve grown.',
      'Open a star change to see your stars, your views, and where visitors came from.',
      'The small charts on Repos show which days GitHub still has.',
      'Mark every change as read at once.',
      'A message tells you when GitHub is connected.',
      'Fixed problems with logging in, undo, filters, dates, and small screens.',
    ],
  },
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
