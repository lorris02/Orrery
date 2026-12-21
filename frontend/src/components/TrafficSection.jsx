import { useState } from 'react'
import ChartSection from './ChartSection.jsx'
import Segmented from './Segmented.jsx'

const KINDS = [
  ['views', 'Views'],
  ['clones', 'Clones'],
]

function TrafficSection({ days, controls, ...rest }) {
  const [kind, setKind] = useState('views')

  return (
    <ChartSection
      {...rest}
      kind="traffic"
      name={kind === 'views' ? 'Views' : 'Clones'}
      days={days?.map((day) => ({ date: day.date, value: day[kind] }))}
      controls={
        <>
          {controls}
          <Segmented legend="Show" options={KINDS} value={kind} onChange={setKind} />
        </>
      }
    />
  )
}

export default TrafficSection
