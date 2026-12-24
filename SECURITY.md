# Security

## Report a problem

Please don't open a public issue for a security problem. Email **orrery@jonathanilori.com** instead, with:

- what you found, and where
- the steps to see it happen
- what someone could do with it

Test only with your own account, and don't read, change, or delete anyone else's data. Orrery is a one-person project, so there is no paid reward, but every report is read.

## What is covered

The code in this repo, https://orrery.jonathanilori.com, and its API. Only the latest version gets fixes.

## How Orrery protects data

- Passwords are hashed with Argon2, and new ones are checked against known data breaches.
- GitHub tokens are encrypted, and the GitHub App can only read.
- Backups are encrypted before they leave the runner and are deleted after 14 days.
- Every change is scanned for secrets, risky code, and packages with known problems.
