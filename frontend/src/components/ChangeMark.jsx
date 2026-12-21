import { GitFork, Layers, ListPlus, Star, StarOff, UserMinus, UserPlus } from 'lucide-react'
import Avatar from './Avatar.jsx'

const ICONS = {
  star: Star,
  unstar: StarOff,
  fork: GitFork,
  summary: Layers,
  more: ListPlus,
  follow: UserPlus,
  unfollow: UserMinus,
}

function ChangeMark({ type, logins = [], avatars, size = 'medium' }) {
  if (logins.length > 0) {
    return (
      <span className="avatar-stack">
        {logins.map((login) => (
          <Avatar key={login} name={login} url={avatars[login]} size={size} />
        ))}
      </span>
    )
  }
  const Icon = ICONS[type]
  return (
    <span className={`glyph glyph--${size} glyph--${type}`}>
      <Icon size={size === 'large' ? 26 : 17} />
    </span>
  )
}

export default ChangeMark
