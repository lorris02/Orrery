import { useState } from 'react'

function Avatar({ name, url, size = 'medium' }) {
  const [broken, setBroken] = useState(false)

  return (
    <span className={`avatar avatar--${size}`} aria-hidden="true">
      {url && !broken ? (
        <img className="avatar__image" src={url} alt="" onError={() => setBroken(true)} />
      ) : (
        name.slice(0, 1).toUpperCase()
      )}
    </span>
  )
}

export default Avatar
