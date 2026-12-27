import { useEffect } from 'react'
import { Link } from 'react-router'
import { getCurrentUser } from '../api.js'
import ChangeMark from '../components/ChangeMark.jsx'
import ChangeText from '../components/ChangeText.jsx'
import ExamplePreview from '../components/ExamplePreview.jsx'
import ExampleWall from '../components/ExampleWall.jsx'
import ExternalLink from '../components/ExternalLink.jsx'
import Footer from '../components/Footer.jsx'
import PublicHeader from '../components/PublicHeader.jsx'
import { setSession, useSession } from '../session.js'
import { SOURCE_URL } from '../site.js'
import { useMediaQuery } from '../useMediaQuery.js'
import { usePageTitle } from '../usePageTitle.js'
import { useVisitCount } from '../useVisitCount.js'

const EXAMPLES = [
  { type: 'fork', data: { repo: 'tiny-router', logins: [], amount: 1 } },
  { type: 'follow', data: { logins: ['mara-k'], amount: 1 } },
  { type: 'star', data: { repo: 'pocket-ledger', logins: [], amount: 5 } },
  { type: 'unfollow', data: { logins: ['jonasdev'], amount: 1 } },
]

const READS = [
  'Your public profile: name, avatar, bio, location, company, and website',
  'The public usernames of your followers',
  'Your public repos: name, description, language, stars, forks, and README',
  'Views, clones, and referring sites of the repos you choose',
]

const DOES_NOT_READ = ['Private repos', 'Your code', 'Issues, pull requests, or messages']

const QUESTIONS = [
  [
    'Can I see traffic from before I signed up?',
    'Only the last 14 days. GitHub has already deleted anything older.',
  ],
  [
    'Can I see who starred my repo?',
    'No. GitHub doesn’t give this app the names, so you see how many stars were added or lost.',
  ],
  [
    'What if I lose access to my Orrery account?',
    'If you still have your email, reset your password. If you don’t, make a new account and connect the same GitHub. After you sign in to GitHub, you can move your history over.',
  ],
  [
    'What happens to my history if I disconnect GitHub?',
    'It’s deleted. If you only need to renew access, select “Reconnect GitHub” in Settings. That keeps your history.',
  ],
  ['Does it cost anything?', 'No. Orrery is free.'],
]

function Start({ hasSession }) {
  if (hasSession) {
    return (
      <Link className="button" to="/">
        Go to Overview
      </Link>
    )
  }
  return (
    <div className="actions">
      <Link className="button" to="/signup">
        Sign up
      </Link>
      <Link className="button button--secondary" to="/login">
        Log in
      </Link>
    </div>
  )
}

function Hero({ hasSession }) {
  return (
    <div className="landing__hero">
      <div className="landing__wrap landing__split">
        <div className="landing__intro">
          <h1 className="landing__title">GitHub forgets your traffic after 14 days. Keep it.</h1>
          <p className="landing__lead">
            Orrery saves the views and clones of your repos every day. It also tells you
            when your followers, stars, or forks change.
          </p>
          <Start hasSession={hasSession} />
          <p className="note">
            Free and <ExternalLink href={SOURCE_URL}>open source</ExternalLink>. It can only read
            your GitHub, not change it.
          </p>
        </div>
        <ExamplePreview />
      </div>
    </div>
  )
}

function Features() {
  const isWide = useMediaQuery('(width >= 60rem)')

  return (
    <section className="landing__section" id="features">
      <div className="landing__wrap">
        <h2 className="landing__heading">GitHub shows you the green days. Orrery keeps the rest.</h2>
        <p>
          Your views and clones are copied once a day, for every repo you pick. You start with the
          last 14 days, because that’s all GitHub still has.
        </p>
        <ExampleWall columns={isWide ? 26 : 13} />
        <div className="landing__pair">
          <div>
            <h3 className="landing__subheading">See who followed you, and who left</h3>
            <p>
              GitHub never tells you. Orrery checks every hour. For stars and forks you see how
              many, because GitHub doesn’t give out the names.
            </p>
            <ul className="feature__alerts" aria-label="Example alerts">
              {EXAMPLES.map(({ type, data }) => (
                <li className="feature__alert" key={type}>
                  <ChangeMark type={type} logins={data.logins} avatars={{}} />
                  <span>
                    <ChangeText type={type} data={data} />
                  </span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3 className="landing__subheading">One email a day, or none if nothing happened</h3>
            <p>On Mondays you get your week instead. You can turn emails off in Settings.</p>
            <div className="feature__mail" role="group" aria-label="Example email">
              <p className="feature__subject">Your daily GitHub summary</p>
              <ul className="feature__lines">
                <li>mara-k followed you</li>
                <li>jonasdev unfollowed you</li>
                <li>pocket-ledger got 5 new stars</li>
                <li>tiny-router got 1 new fork</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

function Lines({ title, items }) {
  return (
    <div>
      <h3 className="landing__subheading">{title}</h3>
      <ul className="landing__lines">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  )
}

function PrivacySummary() {
  return (
    <section className="landing__section landing__section--tinted" id="privacy">
      <div className="landing__wrap">
        <h2 className="landing__heading">What Orrery can read</h2>
        <p>
          GitHub will ask you to approve “Administration: read-only”. That sounds like a lot, but
          it’s the permission GitHub keeps traffic behind. Orrery can’t change your repos or your
          settings.
        </p>
        <div className="landing__reads">
          <Lines title="It reads" items={READS} />
          <Lines title="It doesn’t read" items={DOES_NOT_READ} />
        </div>
        <p>
          You can delete your account at any time. Your data is deleted right away, and encrypted
          backups are gone after 14 days. Read the <Link to="/privacy">privacy policy</Link>.
        </p>
      </div>
    </section>
  )
}

function Questions() {
  return (
    <section className="landing__section">
      <div className="landing__wrap">
        <h2 className="landing__heading">Good to know</h2>
        <dl className="answers">
          {QUESTIONS.map(([question, answer]) => (
            <div className="answers__item" key={question}>
              <dt className="answers__question">{question}</dt>
              <dd className="answers__text">{answer}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  )
}

function Landing() {
  useVisitCount()
  const hasSession = useSession()
  usePageTitle()

  useEffect(() => {
    // Finds a login this browser has no note of.
    getCurrentUser()
      .then((response) => {
        if (response.ok) setSession(true)
      })
      .catch(() => {})
  }, [])

  return (
    <div className="landing">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <PublicHeader>
        <a className="public-header__link public-header__link--wide" href="#features">
          What it saves
        </a>
        <a className="public-header__link public-header__link--wide" href="#privacy">
          Privacy
        </a>
        {SOURCE_URL && (
          <ExternalLink
            className="public-header__link public-header__link--wide"
            href={SOURCE_URL}
          >
            Source code
          </ExternalLink>
        )}
      </PublicHeader>
      <main id="main" tabIndex={-1}>
        <Hero hasSession={hasSession} />
        <Features />
        <PrivacySummary />
        <Questions />
        <section className="landing__section landing__section--tinted">
          <div className="landing__wrap">
            <h2 className="landing__heading">Every day you wait, GitHub deletes another one</h2>
            <p>Sign up with your email, connect GitHub, and install Orrery on your repos.</p>
            <Start hasSession={hasSession} />
          </div>
        </section>
      </main>
      <Footer />
    </div>
  )
}

export default Landing
