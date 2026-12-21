import { useEffect } from 'react'
import { Link } from 'react-router'
import { getCurrentUser } from '../api.js'
import dashboardDark from '../assets/dashboard-dark.webp'
import dashboardLight from '../assets/dashboard-light.webp'
import dashboardPhoneDark from '../assets/dashboard-phone-dark.webp'
import dashboardPhoneLight from '../assets/dashboard-phone-light.webp'
import ChangeMark from '../components/ChangeMark.jsx'
import ChangeText from '../components/ChangeText.jsx'
import ExampleWall from '../components/ExampleWall.jsx'
import ExternalLink from '../components/ExternalLink.jsx'
import Footer from '../components/Footer.jsx'
import PublicHeader from '../components/PublicHeader.jsx'
import { setSession, useSession } from '../session.js'
import { SOURCE_URL } from '../site.js'
import { usePageTitle } from '../usePageTitle.js'

const EXAMPLES = [
  { type: 'fork', data: { repo: 'Cinemax', logins: [], amount: 12 } },
  { type: 'follow', data: { logins: ['ann'], amount: 1 } },
  { type: 'star', data: { repo: 'Wordloom', logins: [], amount: 3 } },
  { type: 'unfollow', data: { logins: ['dan'], amount: 1 } },
]

const STEPS = [
  ['Connect GitHub', 'Choose the repos to track, and approve read-only access on GitHub.'],
  [
    'Hourly checks',
    'Your followers, stars, and forks are checked every hour, and your traffic once a day.',
  ],
  ['One email a day', 'The email lists what changed. You can turn it off in Settings.'],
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
    'What happens to my history if I disconnect GitHub?',
    'It’s deleted. If you only need to renew access, select “Reconnect GitHub” in Settings. That keeps your history.',
  ],
  ['Does it cost anything?', 'No. GitHub Tracker is free.'],
]

function Screenshot({ theme, wide, phone }) {
  return (
    <picture className={`landing-shot__picture landing-shot__picture--${theme}`}>
      <source media="(width < 40rem)" srcSet={phone} width={780} height={1300} />
      <img
        className="landing-shot__image"
        src={wide}
        width={2000}
        height={1560}
        alt="The overview with example data: a chart of 90 days of views, most of them saved only here, next to a list of new followers, stars, and forks."
      />
    </picture>
  )
}

function Hero({ hasSession }) {
  return (
    <div className="landing__hero">
      <div className="landing__wrap landing__split">
        <div className="landing__intro">
          <h1 className="landing__title">GitHub forgets your traffic after 14 days. Keep it.</h1>
          <p className="landing__lead">
            GitHub Tracker saves the views and clones of your repos every day. It also tells you
            when your followers, stars, or forks change.
          </p>
          <div className="actions">
            {hasSession ? (
              <Link className="button" to="/">
                Go to Overview
              </Link>
            ) : (
              <>
                <Link className="button" to="/signup">
                  Sign up
                </Link>
                <Link className="button button--secondary" to="/login">
                  Log in
                </Link>
              </>
            )}
          </div>
          <p className="note">The picture shows example data.</p>
        </div>
        <div className="landing-shot">
          <Screenshot theme="dark" wide={dashboardDark} phone={dashboardPhoneDark} />
          <Screenshot theme="light" wide={dashboardLight} phone={dashboardPhoneLight} />
        </div>
      </div>
    </div>
  )
}

function Features() {
  return (
    <section className="landing__section" id="features">
      <div className="landing__wrap">
        <h2 className="landing__heading">What you get</h2>
        <div className="feature">
          <div>
            <h3 className="landing__subheading">Traffic history</h3>
            <p>
              GitHub shows views and clones for the last 14 days. GitHub Tracker reads them once a
              day and keeps every day. The first reading includes the 14 days GitHub still has.
            </p>
          </div>
          <div className="feature__example">
            <ExampleWall />
          </div>
        </div>
        <div className="feature">
          <div>
            <h3 className="landing__subheading">Follower, star, and fork alerts</h3>
            <p>
              You see the names of people who follow or unfollow you. For stars, and forks you see
              the numbers, because GitHub doesn’t give this app the names.
            </p>
          </div>
          <ul className="feature__example feature__alerts" aria-label="Example alerts">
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
        <div className="feature">
          <div>
            <h3 className="landing__subheading">Daily digest</h3>
            <p>
              One email lists what changed since the last one. If nothing changed, no email is sent.
              On Mondays you get a weekly summary instead.
            </p>
          </div>
          <div className="feature__example feature__mail" role="group" aria-label="Example email">
            <p className="feature__subject">Your daily GitHub summary</p>
            <ul className="feature__lines">
              <li>ann followed you</li>
              <li>Cinemax got 12 new forks</li>
              <li>Wordloom got 3 new stars</li>
            </ul>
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
    <section className="landing__section" id="privacy">
      <div className="landing__wrap">
        <h2 className="landing__heading">What GitHub Tracker can read</h2>
        <div className="landing__reads">
          <Lines title="It reads" items={READS} />
          <Lines title="It doesn’t read" items={DOES_NOT_READ} />
        </div>
        <p>
          GitHub asks you to approve “Administration: read-only”, because it keeps traffic data
          behind that permission. GitHub Tracker can’t change anything in your account.
        </p>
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
    <section className="landing__section landing__section--tinted">
      <div className="landing__wrap">
        <h2 className="landing__heading">Common questions</h2>
        {QUESTIONS.map(([question, answer]) => (
          <details className="question" key={question}>
            <summary className="question__title">{question}</summary>
            <p>{answer}</p>
          </details>
        ))}
        {SOURCE_URL && (
          <details className="question">
            <summary className="question__title">Can I read the source code?</summary>
            <p>
              Yes. The code is <ExternalLink href={SOURCE_URL}>on GitHub</ExternalLink>.
            </p>
          </details>
        )}
      </div>
    </section>
  )
}

function Landing() {
  const hasSession = useSession()
  usePageTitle()

  useEffect(() => {
    // Finds a login this browser has no note of, and wakes the server for the next page.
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
        <a className="public-header__link public-header__link--wide" href="#how-it-works">
          How it works
        </a>
        <a className="public-header__link public-header__link--wide" href="#privacy">
          Privacy
        </a>
        {SOURCE_URL && (
          <ExternalLink className="public-header__link" href={SOURCE_URL}>
            Source code
          </ExternalLink>
        )}
      </PublicHeader>
      <main id="main" tabIndex={-1}>
        <Hero hasSession={hasSession} />
        <Features />
        <section className="landing__section landing__section--tinted" id="how-it-works">
          <div className="landing__wrap">
            <h2 className="landing__heading">How it works</h2>
            <ol className="steps">
              {STEPS.map(([title, text]) => (
                <li className="steps__item" key={title}>
                  <h3 className="landing__subheading steps__title">{title}</h3>
                  <p>{text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>
        <PrivacySummary />
        <Questions />
      </main>
      <Footer />
    </div>
  )
}

export default Landing
