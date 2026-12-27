# Requirements

Not built yet, planned for v1.1: FR2 (Google login), FR4 (login codes), FR5 (two-factor) and FR11 (webhooks). Until FR11, star and fork alerts come with the hourly check.

## Functional

**Account**
- FR1: The user can sign up with email and password.
- FR2: The user can sign up and log in with Google.
- FR3: The system shall send a confirmation email before the account is active.
- FR4: The user can log in with a code sent to their email.
- FR5: The user can turn on two-factor authentication.
- FR6: The user can reset a forgotten password and log out.
- FR20: The user can change their email. The new address must be confirmed with a code first.
- FR23: The user can change their password while logged in.
- FR24: The user can choose a light, dark or system theme and one of four accent colours, saved per user.

**GitHub connection**
- FR7: The user can connect their GitHub account in settings.
- FR8: The user can disconnect GitHub, which deletes their GitHub data.
- FR21: The user can view their GitHub avatar, name, bio, location, company, website, followers, following, public repos and joined date, refreshed at every check.
- FR22: Followers are shown with their avatar.

**Repos**
- FR9: The system shall import the user's public repos after GitHub is connected.
- FR10: The user can view each repo's stars, forks, language and README.

**Tracking and alerts**
- FR11: The system shall send star, unstar and fork alerts instantly using GitHub webhooks.
- FR11a: The system shall check followers every hour and traffic once a day.
- FR12: The system shall alert the user on a new follower or unfollower, a new star or unstar, and a new fork.
- FR13: The user shall receive alerts in the app and by email.
- FR14: The user can choose which alerts they get and turn email off.
- FR18: The system shall email the user a weekly summary of new and lost followers and stars, and traffic.
- FR19: The user can choose in-app alerts as instant or as one daily summary.

**Charts and history**
- FR15: The user can view a star history chart for each repo.
- FR16: The user can view a follower growth chart.
- FR17: The user can view repo traffic history (views, clones, referrers) beyond GitHub's 14 days.

**Public pages**
- FR25: Logged-out visitors see a landing page with the features, privacy facts and common questions.
- FR26: Every page has a footer with its links, the version and the theme switch. Unknown addresses show a 404 page.
- FR27: After a refresh the user sees what changed, when the last check ran and when the next one is.

## Non-functional

- NFR1 (Security): Passwords shall be stored hashed, never in plain text.
- NFR11 (Security): New passwords shall have at least 12 characters and not appear in known data breaches.
- NFR12 (Security): Logging out shall end the session on the server. Changing the password or email shall end all others.
- NFR13 (Security): Requests that change data shall be refused when they come from another site.
- NFR2 (Security): GitHub access tokens shall be stored encrypted.
- NFR9 (Security): Login shall be blocked for 15 minutes after 5 failed attempts from one visitor, or 50 for one account from all visitors together.
- NFR3 (Performance): Dashboard and repo pages shall load in under 1 second.
- NFR4 (Reliability): If a GitHub check fails, the system shall retry it up to 3 times before marking it failed.
- NFR5 (Reliability): If GitHub data can't load, the user shall see a clear error message and when the data was last updated.
- NFR6 (Limits): The system shall stay under GitHub's 5,000 requests/hr limit per user, and pause checks when close to it.
- NFR7 (Privacy): The system shall only request the GitHub permissions it needs.
- NFR10 (Accessibility): Text shall have a contrast of at least 4.5:1 in every theme and accent.
- NFR8 (Privacy): Users can delete their account, which deletes all their data.

## User stories

- US1: As a developer, I want one dashboard showing my followers, stars and traffic so that I don't have to check each repo on GitHub.
- US2: As a user, I want to log in with Google so that I don't need another password.
- US3: As a developer, I want an alert when someone stars my repo so that I can check out their profile and follow back.
- US4: As a job seeker, I want to see my repo traffic from past months so that I can tell which LinkedIn posts or resume links brought people to my projects.
- US5: As a busy developer, I want a weekly email summary so that I can keep track of my GitHub growth without opening the app every day.
- US6: As a new CS graduate, I want to see a summary of my repo stars so that I can tell if people are interested in my projects.
