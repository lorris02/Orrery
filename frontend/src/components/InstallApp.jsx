import { API_URL } from '../api.js'

function InstallApp() {
  return (
    <section className="notice notice--action" aria-labelledby="install-title">
      <h2 className="notice__title" id="install-title">
        One more step to see your traffic
      </h2>
      <p>
        GitHub only shares views and clones with apps you install on your repos, and Orrery isn’t
        installed on any yet. Followers, stars, and forks already work.
      </p>
      <a className="button" href={`${API_URL}/github/install`}>
        Install on GitHub
      </a>
    </section>
  )
}

export default InstallApp
