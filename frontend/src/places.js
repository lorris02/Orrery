import { BookMarked, Inbox, Settings, User } from 'lucide-react'

export const PAGES = [
  { path: '/', label: 'Overview', Icon: Inbox },
  { path: '/repos', label: 'Repos', Icon: BookMarked },
  { path: '/profile', label: 'Profile', Icon: User },
  { path: '/settings', label: 'Settings', Icon: Settings },
]

export const SETTINGS = [
  ['account', 'Account'],
  ['appearance', 'Appearance'],
  ['alerts', 'Notifications'],
  ['github', 'Connected GitHub'],
  ['danger', 'Danger zone'],
]
