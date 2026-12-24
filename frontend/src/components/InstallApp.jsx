import { API_URL } from '../api.js'

function InstallApp() {
  return (
    <section className="notice notice--action" aria-labelledby="install-title">
      <h2 className="notice__title" id="install-title">
        Install the GitHub App to see your traffic
      </h2>
      <p>
        It isn’t installed on any of your repos yet, and GitHub only shares views and clones with
        installed apps. Followers, stars, and forks work without it.
      </p>
      <a className="button" href={`${API_URL}/github/install`}>
        Install on GitHub
      </a>
    </section>
  )
}

export default InstallApp
