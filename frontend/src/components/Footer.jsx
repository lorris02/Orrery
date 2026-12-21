import { Link } from 'react-router'
import { THEMES, setAppearance, useAppearance } from '../appearance.js'
import { FOOTER_GROUPS } from '../site.js'
import ExternalLink from './ExternalLink.jsx'
import Segmented from './Segmented.jsx'

const GROUPS = FOOTER_GROUPS.map(({ title, links }) => ({
  title,
  links: links.filter((link) => link.to || link.href),
})).filter((group) => group.links.length > 0)

function Footer({ onAppearance = setAppearance }) {
  const { theme } = useAppearance()

  return (
    <footer className="footer">
      <div className="footer__groups">
        {GROUPS.map(({ title, links }) => (
          <section key={title}>
            <h2 className="footer__title">{title}</h2>
            <ul className="footer__list">
              {links.map(({ label, to, href }) => (
                <li key={label}>
                  {to ? (
                    <Link className="footer__link" to={to}>
                      {label}
                    </Link>
                  ) : (
                    <ExternalLink className="footer__link" href={href}>
                      {label}
                    </ExternalLink>
                  )}
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <div className="footer__end">
        <Segmented
          legend="Theme"
          options={THEMES}
          value={theme}
          onChange={(value) => onAppearance({ theme: value })}
        />
        <p className="footer__version">Version {__APP_VERSION__}</p>
      </div>
    </footer>
  )
}

export default Footer
