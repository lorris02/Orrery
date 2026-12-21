import colors from '../languageColors.json'

function Language({ name }) {
  return (
    <>
      <span className="language-dot" style={{ background: colors[name] }} /> {name}
    </>
  )
}

export default Language
