import Avatar from './Avatar.jsx'
import ChangeMark from './ChangeMark.jsx'
import ChangeText from './ChangeText.jsx'
import Mark from './Mark.jsx'

const GITHUB_DAYS = 14
const LABEL =
  'The overview with example data: a chart of 60 days of views, most of them saved only here, next to a list of new followers, stars, and forks.'

const VIEWS = [
  9, 12, 7, 5, 14, 11, 8, 6, 4, 13, 10, 16, 12, 7, 5, 9, 15, 18, 13, 9, 6, 11, 14, 10, 8, 19, 42,
  100, 71, 38, 27, 21, 17, 12, 15, 19, 14, 10, 8, 13, 17, 12, 9, 7, 14, 16, 11, 8, 12, 20, 17, 13, 9,
  7, 15, 23, 18, 14, 11, 16,
]
const BARS = VIEWS.map((height, index) => ({
  index,
  height,
  group: index < VIEWS.length - GITHUB_DAYS ? 'kept' : 'github',
}))

const CHANGES = [
  { type: 'star', data: { repo: 'pocket-ledger', logins: [], amount: 5 }, time: '7:51 PM' },
  { type: 'follow', data: { logins: ['mara-k', 'tobias_w'], amount: 3 }, time: '5:51 PM' },
  { type: 'unfollow', data: { logins: ['jonasdev'], amount: 1 }, time: '2:51 PM' },
  { type: 'fork', data: { repo: 'tiny-router', logins: [], amount: 1 }, time: '11:51 AM' },
  { type: 'star', data: { repo: 'weather-cli', logins: [], amount: 2 }, time: '8:51 AM' },
]

function ExamplePreview() {
  return (
    <div className="preview" role="img" aria-label={LABEL}>
      <div className="preview__page" aria-hidden="true">
        <div className="preview__topbar">
          <strong className="preview__brand">
            <Mark /> Orrery
          </strong>
          <Avatar name="You" />
        </div>
        <div className="preview__changes">
          <p className="preview__title">Overview</p>
          {CHANGES.map(({ type, data, time }) => (
            <div className="preview__change" key={time}>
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
          <p className="preview__note">
            <strong className="kept">46 days</strong> of this chart are gone from GitHub and saved
            only here.
          </p>
        </div>
      </div>
    </div>
  )
}

export default ExamplePreview
