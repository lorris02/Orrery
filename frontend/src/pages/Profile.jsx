import { Building2, GitBranch, Link as LinkIcon, MapPin, User } from 'lucide-react'
import { Link, useOutletContext } from 'react-router'
import { API_URL } from '../api.js'
import Avatar from '../components/Avatar.jsx'
import ExternalLink from '../components/ExternalLink.jsx'
import Figure from '../components/Figure.jsx'
import LoadError from '../components/LoadError.jsx'
import Loading from '../components/Loading.jsx'
import { formatAgo, formatDate } from '../format.js'
import { usePageTitle } from '../usePageTitle.js'

function Fact({ icon, label, children }) {
  if (!children) return null
  return (
    <div className="profile__fact">
      <dt className="profile__label">
        {icon} {label}
      </dt>
      <dd className="profile__value">{children}</dd>
    </div>
  )
}

function lastRead({ checked_at: checkedAt, needs_reconnect: stopped }) {
  if (stopped) return 'Tracking has stopped, so these details may be old.'
  return checkedAt
    ? `Read from GitHub ${formatAgo(checkedAt)}. Change them on GitHub and they are updated here.`
    : 'Your other details are read from GitHub at the next hourly check.'
}

function Details({ github, user }) {
  const { username, website } = github
  const title = github.name ?? username ?? user.email
  const profileUrl = username && `https://github.com/${encodeURIComponent(username)}`

  return (
    <>
      <header className="profile__header">
        <Avatar key={github.avatar_url} name={title} url={github.avatar_url} size="huge" />
        <div className="profile__intro">
          <h1 className="page__title">{title}</h1>
          {username && <p className="profile__username">@{username}</p>}
          {github.bio && <p className="profile__bio">{github.bio}</p>}
        </div>
      </header>
      {!username && (
        <p>
          Connect GitHub to show your avatar, bio, and other details here, and to start tracking.
        </p>
      )}
      <div className="actions">
        {username ? (
          <ExternalLink className="button button--secondary" href={profileUrl}>
            View on GitHub
          </ExternalLink>
        ) : (
          <a className="button" href={`${API_URL}/github/connect`}>
            Connect GitHub
          </a>
        )}
        <Link className="button button--secondary" to="/settings">
          Open settings
        </Link>
      </div>
      {username && (
        <dl className="figures card">
          <Figure label="Followers" value={github.followers} />
          <Figure label="Following" value={github.following} />
          <Figure label="Public repos" value={github.public_repos} />
          <Figure
            label="Joined GitHub"
            value={github.github_created_at && formatDate(github.github_created_at)}
          />
        </dl>
      )}
      <dl className="profile__facts card">
        <Fact icon={<MapPin size={16} />} label="Location">
          {github.location}
        </Fact>
        <Fact icon={<Building2 size={16} />} label="Company">
          {github.company}
        </Fact>
        <Fact icon={<LinkIcon size={16} />} label="Website">
          {website && (
            <ExternalLink href={website}>{website.replace(/^https?:\/\/|\/$/g, '')}</ExternalLink>
          )}
        </Fact>
        <Fact icon={<GitBranch size={16} />} label="Connected GitHub">
          {username ?? 'Not connected'}
        </Fact>
        <Fact icon={<User size={16} />} label="Account created">
          {formatDate(user.created_at)}
        </Fact>
      </dl>
      {username && <p className="note">{lastRead(github)}</p>}
    </>
  )
}

function Profile() {
  const { connection, user } = useOutletContext()
  const failed = [connection, user].filter((source) => source.error && !source.data)
  usePageTitle('Profile')

  if (connection.data && user.data) {
    return (
      <div className="page profile">
        <Details github={connection.data} user={user.data} />
      </div>
    )
  }
  return (
    <div className="page profile">
      <h1 className="page__title">Profile</h1>
      {failed.length > 0 ? (
        <LoadError
          what="Your profile"
          onRetry={() => failed.forEach((source) => source.reload())}
        />
      ) : (
        <Loading what="your profile" size="list" />
      )}
    </div>
  )
}

export default Profile
