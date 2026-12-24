# Found a security problem?

Please don't open an issue for it, because everyone can read those. Email me at **orrery@jonathanilori.com** and tell me:

- what you found and where
- how to make it happen again
- what someone could do with it

Only test with your own account. If you run into someone else's data, stop there and tell me. Don't copy it, change it or delete it.

I can't pay for reports, it's a small project. But I read every one.

This covers the code in this repo, https://orrery.jonathanilori.com and its API. Fixes go into the latest version only.

## What Orrery does with your data

Your password is hashed with Argon2, so nobody can read it, and that includes me. When you pick a new one, Orrery checks that it hasn't leaked somewhere before.

Your GitHub token is encrypted, and it only lets Orrery read. It can't change anything on your GitHub.

The database is backed up every night. Each backup is encrypted before it's uploaded and gets deleted after 14 days.

Every push is scanned for leaked secrets, risky code and packages with known problems.
