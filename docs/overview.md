# Overview

**What:** A mini app that tracks GitHub followers, stars and traffic and feeds it back to the user.

**Problem:** GitHub doesn't send notifications for new followers or stars, or when someone unfollows or unstars. It also deletes repo traffic data after 14 days and doesn't keep any follower history.

**Who:** Developers, or anyone with a GitHub account.

**Value:** A full GitHub summary by email or as in-app notifications, with history GitHub doesn't keep.

**Long-term plan:** This is "Option B" (a tracker). It is designed so "Option A" (a social network for developers: posts called "gits", "regits", quotes, repo posts, app followers, comments) can be added later without a rewrite. GitHub data lives in its own tables, and notifications are one general table with a `type` field.

**Open source**, no paid features.
