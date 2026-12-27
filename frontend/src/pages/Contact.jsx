import { useEffect, useState } from 'react'
import ExternalLink from '../components/ExternalLink.jsx'
import PublicPage from '../components/PublicPage.jsx'
import { BUG_URL, CONTACT_EMAIL, GITHUB_URL, LINKEDIN_URL } from '../site.js'
import { usePageTitle } from '../usePageTitle.js'

const SHOWN_MS = 4000

function CopyButton({ text }) {
  const [result, setResult] = useState('')

  useEffect(() => {
    if (!result) return undefined
    const timer = setTimeout(() => setResult(''), SHOWN_MS)
    return () => clearTimeout(timer)
  }, [result])

  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setResult('Copied')
    } catch {
      setResult('Select the address to copy it')
    }
  }

  return (
    <>
      <button className="button button--secondary" type="button" onClick={copy}>
        {result || 'Copy address'}
      </button>
      <span className="visually-hidden" role="status">
        {result}
      </span>
    </>
  )
}

function Way({ title, text, children }) {
  return (
    <li className="contact__way">
      <div className="contact__about">
        <h2 className="contact__title">{title}</h2>
        <p className="contact__text">{text}</p>
      </div>
      <div className="contact__actions">{children}</div>
    </li>
  )
}

function Contact() {
  usePageTitle('Contact')

  return (
    <PublicPage>
      <div className="legal">
        <h1 className="page__title">Contact</h1>
        <p>Questions, problems, ideas, or a request about your data: pick what suits you.</p>
        <ul className="contact">
          <Way title="Email" text={CONTACT_EMAIL}>
            <CopyButton text={CONTACT_EMAIL} />
            <a className="button" href={`mailto:${CONTACT_EMAIL}`}>
              Write an email
            </a>
          </Way>
          {BUG_URL && (
            <Way
              title="Report a bug"
              text="Open an issue on GitHub. Everyone can read it, so leave out personal data."
            >
              <ExternalLink className="button button--secondary" href={BUG_URL}>
                Report a bug
              </ExternalLink>
            </Way>
          )}
          <Way title="LinkedIn" text="Send Jonathan Ilori, who makes Orrery, a message.">
            <ExternalLink className="button button--secondary" href={LINKEDIN_URL}>
              Open LinkedIn
            </ExternalLink>
          </Way>
          <Way title="GitHub" text="See the profile and other projects.">
            <ExternalLink className="button button--secondary" href={GITHUB_URL}>
              Open GitHub
            </ExternalLink>
          </Way>
        </ul>
        <p className="note">
          For a request about your data, write from the email address of your account. Never send
          your password.
        </p>
      </div>
    </PublicPage>
  )
}

export default Contact
