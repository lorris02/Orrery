import { Link } from 'react-router'
import ExternalLink from '../components/ExternalLink.jsx'
import PublicPage from '../components/PublicPage.jsx'
import { usePageTitle } from '../usePageTitle.js'

const COMPANIES = [
  ['Render', 'Runs the website and the server, and keeps technical logs for 7 days'],
  ['Neon', 'Stores the database'],
  ['Upstash', 'Stores short-lived counters, such as failed logins'],
  ['Resend', 'Sends the emails'],
  [
    'Cloudflare',
    'Counts visits to the public pages, stores the encrypted backups, and forwards emails sent to the contact address',
  ],
  ['GitHub', 'Provides your GitHub data and shows the avatars'],
]

const KEPT = [
  ['Your account and your GitHub history', 'Until you delete them'],
  ['Referring sites', 'Every day for 90 days, then one day in every 14'],
  ['Notifications', '90 days'],
  ['A record of each email sent to you, without its text', '30 days'],
  ['Used and expired codes', '7 days'],
  ['Encrypted backups', '14 days'],
]

function Table({ rows }) {
  return (
    <dl className="legal__list">
      {rows.map(([name, text]) => (
        <div className="legal__row" key={name}>
          <dt>{name}</dt>
          <dd>{text}</dd>
        </div>
      ))}
    </dl>
  )
}

function Privacy() {
  usePageTitle('Privacy')

  return (
    <PublicPage>
      <article className="legal">
        <h1 className="page__title">Privacy</h1>
        <p className="note">Last changed December 27, 2026</p>
        <p>
          Orrery is run by Jonathan Ilori. This page says what is stored about you, why, and
          how to delete it. Your data isn’t sold or used for ads.
        </p>

        <h2 className="section__title">What is stored</h2>
        <ul>
          <li>
            <strong>Your account:</strong> your email address, a hash of your password, and your
            settings. The password itself is never stored.
          </li>
          <li>
            <strong>Your GitHub profile:</strong> username, name, avatar, bio, location, company,
            and website.
          </li>
          <li>
            <strong>Your GitHub history:</strong> your public repos and their READMEs, stars, forks,
            views, clones, and referring sites, and the public usernames of your followers.
          </li>
          <li>
            <strong>Your GitHub access:</strong> an encrypted key that lets the app read this data.
            It can’t change anything in your account.
          </li>
        </ul>
        <p>This data is used to show you your history and to send you the alerts you choose.</p>

        <h2 className="section__title">Passwords and IP addresses</h2>
        <p>
          A new password is compared with a list of leaked passwords from Have I Been Pwned. Only the
          first 5 characters of its hash are sent, which match hundreds of passwords.
        </p>
        <p>
          Your IP address is used to stop too many attempts. It’s deleted within an hour of your last
          attempt. Technical logs can also contain your IP address.
        </p>

        <h2 className="section__title">Cookies</h2>
        <p>
          There is one cookie. It keeps you logged in for 7 days. Your browser also remembers your
          theme, whether you were logged in, and which star milestones you’ve seen. There are no
          tracking or advertising cookies.
        </p>

        <h2 className="section__title">Visitor counts</h2>
        <p>
          Cloudflare Web Analytics counts visits to the public pages, such as the home page and this
          one. It records the page, the site you came from, your country, your browser and device
          type, and how fast the page loaded. It doesn’t use cookies, and it isn’t connected to your
          account. The pages you see after logging in aren’t counted.
        </p>

        <h2 className="section__title">Companies that process the data</h2>
        <Table rows={COMPANIES} />
        <p>The server is in the United States.</p>

        <h2 className="section__title">How long it’s kept</h2>
        <Table rows={KEPT} />

        <h2 className="section__title">Your choices</h2>
        <ul>
          <li>
            To delete your GitHub history, disconnect GitHub in the{' '}
            <Link to="/settings/danger">danger zone</Link> in Settings.
          </li>
          <li>
            To delete everything, delete your account there. Your data is deleted right away, and
            it’s gone from the backups after 14 days.
          </li>
          <li>
            To remove the app’s access, go to your{' '}
            <ExternalLink href="https://github.com/settings/installations">
              GitHub settings
            </ExternalLink>
            .
          </li>
          <li>
            To get a copy of your data or ask a question, <Link to="/contact">contact Orrery</Link>.
          </li>
        </ul>
        <p>If this page changes in a way that matters to you, you get an email first.</p>
      </article>
    </PublicPage>
  )
}

export default Privacy
