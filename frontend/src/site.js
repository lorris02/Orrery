// Hidden while null, until the repo is public.
export const SOURCE_URL = 'https://github.com/lorriscdz/orrery'
export const BUG_URL = SOURCE_URL && `${SOURCE_URL}/issues/new`
export const CONTACT_EMAIL = 'orrery@jonathanilori.com'
export const GITHUB_URL = 'https://github.com/lorriscdz'
export const LINKEDIN_URL = 'https://www.linkedin.com/in/jonathanilori'

// A link without an address is hidden, and so is a group without links.
export const FOOTER_GROUPS = [
  {
    title: 'Product',
    links: [
      { label: 'Features', to: '/features' },
      { label: 'Changelog', to: '/changelog' },
      { label: 'Status', to: '/status' },
    ],
  },
  {
    title: 'Open source',
    links: [
      { label: 'GitHub repo', href: SOURCE_URL },
      { label: 'MIT license', href: SOURCE_URL && `${SOURCE_URL}/blob/main/LICENSE` },
      { label: 'Report a bug', href: BUG_URL },
    ],
  },
  {
    title: 'Legal',
    links: [
      { label: 'Privacy', to: '/privacy' },
      { label: 'Terms', to: '/terms' },
      { label: 'Contact', to: '/contact' },
    ],
  },
  {
    title: 'Made by Jonathan Ilori',
    links: [
      { label: 'GitHub', href: GITHUB_URL },
      { label: 'LinkedIn', href: LINKEDIN_URL },
    ],
  },
]
