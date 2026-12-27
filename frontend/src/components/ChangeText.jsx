import { formatCount, formatNumber } from '../format.js'

const NAMES_SHOWN = 2

function People({ logins, amount }) {
  if (logins.length === 0) return amount === 1 ? '1 person' : `${formatNumber(amount)} people`
  const [first, second] = logins
  if (amount === 1) return <strong>{first}</strong>
  if (amount === NAMES_SHOWN && second) {
    return (
      <>
        <strong>{first}</strong> and <strong>{second}</strong>
      </>
    )
  }
  return (
    <>
      <strong>{first}</strong>
      {second && (
        <>
          , <strong>{second}</strong>
        </>
      )}{' '}
      and {formatNumber(amount - Math.min(logins.length, NAMES_SHOWN))} more
    </>
  )
}

function ChangeText({ type, data }) {
  if (type === 'summary') return 'Your daily summary'
  if (type === 'more') return `${formatCount(data.amount, 'more change')} in your repos`
  if (type === 'follow' || type === 'unfollow') {
    return (
      <>
        <People logins={data.logins} amount={data.amount} /> {type}ed you
      </>
    )
  }
  const thing = type === 'fork' ? 'fork' : 'star'
  return (
    <>
      <strong>{data.repo}</strong>{' '}
      {type === 'unstar'
        ? `lost ${formatCount(data.amount, thing)}`
        : `got ${formatCount(data.amount, `new ${thing}`)}`}
    </>
  )
}

export default ChangeText
