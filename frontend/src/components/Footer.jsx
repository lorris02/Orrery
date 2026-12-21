import { ChevronDown } from 'lucide-react'
import { Link } from 'react-router'
import { setAppearance } from '../appearance.js'
import { FOOTER_GROUPS } from '../site.js'
import { useMediaQuery } from '../useMediaQuery.js'
import ExternalLink from './ExternalLink.jsx'
import Mark from './Mark.jsx'
import ThemeMenu from './ThemeMenu.jsx'

const GROUPS = FOOTER_GROUPS.map(({ title, links }) => ({
  title,
  links: links.filter((link) => link.to || link.href),
})).filter((group) => group.links.length > 0)
const LEGAL_LINKS = GROUPS.find((group) => group.title === 'Legal').links

function FooterLink({ label, to, href }) {
  if (to) {
    return (
      <Link className="footer__link" to={to}>
        {label}
      </Link>
    )
  }
  return (
    <ExternalLink className="footer__link" href={href}>
      {label}
    </ExternalLink>
  )
}

function LinkList({ links }) {
  return (
    <ul className="footer__list">
      {links.map((link) => (
        <li key={link.label}>
          <FooterLink {...link} />
        </li>
      ))}
    </ul>
  )
}

function Group({ title, links, folded }) {
  const heading = <h2 className="footer__title">{title}</h2>

  if (folded) {
    return (
      <details className="footer__group fold">
        <summary className="footer__summary">
          {heading}
          <ChevronDown className="fold__arrow" size={16} />
        </summary>
        <LinkList links={links} />
      </details>
    )
  }
  return (
    <section>
      {heading}
      <LinkList links={links} />
    </section>
  )
}

function Footer({ onAppearance = setAppearance, compact = false }) {
  const onPhone = useMediaQuery('(width < 40rem)')

  return (
    <footer className="footer">
      <div className="footer__inner">
        {!compact && (
          <div className="footer__top">
            <div className="footer__about">
              <Link className="footer__brand" to="/">
                <Mark /> GitHub Tracker
              </Link>
              <p className="footer__line">Keeps the traffic that GitHub deletes after 14 days.</p>
            </div>
            <div className="footer__groups">
              {GROUPS.map((group) => (
                <Group key={group.title} folded={onPhone} {...group} />
              ))}
            </div>
          </div>
        )}
        <div className="footer__end">
          <p className="footer__small">© {new Date().getFullYear()} Lorris</p>
          {!compact && <p className="footer__small">Version {__APP_VERSION__}</p>}
          {compact && LEGAL_LINKS.map((link) => <FooterLink key={link.label} {...link} />)}
          <ThemeMenu onChange={onAppearance} />
        </div>
      </div>
    </footer>
  )
}

export default Footer
