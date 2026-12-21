// Hidden while null, until the repo is public and the address exists.
export const SOURCE_URL = null
export const CONTACT_EMAIL = null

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
      { label: 'MIT license', href: null },
      { label: 'Report a bug', href: null },
    ],
  },
  {
    title: 'Legal',
    links: [
      { label: 'Privacy', to: '/privacy' },
      { label: 'Terms', to: '/terms' },
      { label: 'Contact', href: CONTACT_EMAIL && `mailto:${CONTACT_EMAIL}` },
    ],
  },
  {
    title: 'Made by Lorris',
    links: [
      { label: 'GitHub', href: 'https://github.com/lorris02' },
      { label: 'LinkedIn', href: 'https://www.linkedin.com/in/jonathanilori' },
      { label: 'X', href: null },
    ],
  },
]
