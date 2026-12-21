import { Star } from 'lucide-react'

const RAYS = [0, 45, 90, 135, 180, 225, 270, 315]

function StarBurst() {
  return (
    <span className="burst" aria-hidden="true">
      <Star className="burst__star" size={18} />
      {RAYS.map((angle) => (
        <span className="burst__ray" key={angle} style={{ rotate: `${angle}deg` }} />
      ))}
    </span>
  )
}

export default StarBurst
