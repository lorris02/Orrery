import Avatar from './Avatar.jsx'
import ChangeMark from './ChangeMark.jsx'
import ChangeText from './ChangeText.jsx'

const DAYS = 60
const GITHUB_DAYS = 14
const LABEL =
  'The overview with example data: a chart of 60 days of views, most of them saved only here, next to a list of new followers, stars, and forks.'

const BARS = Array.from({ length: DAYS }, (_, index) => ({
  index,
  height: 38 + Math.round(20 * Math.sin(index * 0.9) + 12 * Math.sin(index * 1.7) + index * 0.2),
  group: index < DAYS - GITHUB_DAYS ? 'kept' : 'github',
}))

const CHANGES = [
  { type: 'fork', data: { repo: 'Cinemax', logins: [], amount: 12 }, time: '10:15 AM' },
  { type: 'follow', data: { logins: ['ann', 'bob'], amount: 13 }, time: '8:15 AM' },
  { type: 'star', data: { repo: 'Wordloom', logins: [], amount: 3 }, time: '9:15 AM' },
  { type: 'unfollow', data: { logins: ['dan'], amount: 1 }, time: '3:15 AM' },
]

const FIGURES = [
  ['Followers', '1,284'],
  ['Stars', '3,071'],
  ['Views', '2,190'],
  ['Clones', '364'],
]

function ExamplePreview() {
  return (
    <div className="preview" role="img" aria-label={LABEL}>
      <div className="preview__page" aria-hidden="true">
        <div className="preview__topbar">
          <strong>GitHub Tracker</strong>
          <Avatar name="Mara" />
        </div>
        <div className="preview__changes">
          <p className="preview__title">Overview</p>
          {CHANGES.map(({ type, data, time }) => (
            <div className="preview__change" key={type}>
              <ChangeMark type={type} logins={data.logins} avatars={{}} />
              <span className="preview__text">
                <ChangeText type={type} data={data} />
              </span>
              <span className="preview__time">{time}</span>
            </div>
          ))}
        </div>
        <div className="preview__detail">
          <p className="preview__title">Traffic of all repos</p>
          <p className="wall__sides">
            <span className="wall__side--kept">Only here</span>
            <span className="wall__side--github">Still on GitHub</span>
          </p>
          <div className="preview__bars">
            {BARS.map(({ index, height, group }) => (
              <span
                className={`preview__bar preview__bar--${group}`}
                key={index}
                style={{ height: `${height}%` }}
              />
            ))}
          </div>
          <div className="preview__figures">
            {FIGURES.map(([label, value]) => (
              <span key={label}>
                {label}
                <strong className="preview__value">{value}</strong>
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

export default ExamplePreview
