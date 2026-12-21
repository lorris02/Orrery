# GitHub Tracker UI review (Dec 21, 2026)

Tested in Chrome at localhost:5173, logged in and logged out, light + dark, accents violet/apricot/graphite, desktop (1536px) and phone (390px).
No console errors. Theme set back to Light + Violet after testing.

Already built (so not listed as new): toasts, repo search/sort/filter/sparklines, "Tracking started" empty charts, landing + Privacy + Terms + Changelog + Status, the day-details panel on the overview traffic chart (prev/next/close).

## Top 4

Note: the 14 new stars on the first sync are real (a friend starred the repos), so that is not a bug.

1. Account menu (avatar) is see-through: Views/Clones buttons show through it. Toasts sit right on top of the footer theme switch. Solid surface + shadow, and move toasts clear of the footer.
2. Settings > Account: Chrome pre-fills "New email" with your current email and "Your password" with your saved password on page load. Easy to submit by accident.
3. Repo page day wall: columns are 7-day chunks ending today, so rows aren't weekdays (first square is a Tuesday); today and missing days both show "Not saved"; in dark mode the saved-but-0 squares are almost invisible.
4. Layout width: Repos and repo pages stop at ~880-1140px on the left with an empty right third, while Overview fills the screen. The scrollbar also makes the layout jump ~15px between short and long pages.

## Real problems, by page

Overview
- Phone: the change list comes after the chart; the list is the main thing.

Repos
- Rows with no language (lorris02) shift the stars/forks columns left. Use fixed grid columns.
- "N views" sits lower than the sparkline; 0-view sparklines draw a flat line mid-height instead of at the baseline.

Repo page
- README's own h1 becomes a second h1 on the page and its h2s mix into the page outline. Demote README headings by 2 levels.
- Day wall: calendar weeks (Mon-Sun) with row labels; today = "not read yet", future days empty. aria-labels say "1 views" and "still on github".
- Dark: lowest wall step and the "Only here" lightest squares need more contrast (3:1 against the surface for non-text).
- Phone: "Only here" label disappears from charts, so purple bars aren't explained.
- "Last 90 days" select but the axis shows Dec 6-20 only. Either span the range or say "since Dec 6".

Profile / menu
- Display name missing, so menu shows "lorris02 @lorris02" and the profile says details come "at the next hourly check" a day after sign-up. Check the profile sync fills name/bio/location.

Settings
- Account form autofill (above). New email: autocomplete="off" + a hidden readonly username field with the current email (autocomplete="username") so password managers attach to the right thing.

404
- Logged-in 404 drops the sidebar/app shell and has two "Go to Overview" links.

Landing / auth
- Hero mockup bars are hard-coded apricot while the rest of the page (and the site) uses violet. Use the accent token.
- Typo: "For stars, and forks you see the numbers" -> "For stars and forks, you see the numbers".
- Sign up page has no "By signing up you agree to the Terms and Privacy" line, but Terms says creating an account means agreeing.
- Page ends at the FAQ with no final Sign up call to action; top nav has Log in but no Sign up.

## Polish (your call)
- Shared: `scrollbar-gutter: stable` on html.
- Chart tooltip is the default "Views : 5"; a custom one like "5 views · Thu, Dec 17".
- Focus ring on repo rows hugs the text; add padding/outline-offset.
- README code blocks: copy button (small JS).
- Login/sign up: show-password toggle (small JS). Forgot password: one line saying a 6-digit code gets emailed.
- FAQ: custom chevron + smooth open instead of default triangles.
- Auth pages scroll a little just to show the footer; fit one screen.
- Graphite accent is almost the same as the black selected segmented control in light mode.
- Profile page is thin: followers/following/public repos/joined date would fill it.
- Theme switch is in both the footer and Settings > Appearance; fine, just make sure both stay in sync (they did in testing).

## Added after review (Dec 21)

Theme switcher
- Replace the light/dark text with one icon button (sun/moon/monitor for the current mode).
- Click opens a small popover above it with Light, Dark, System, each with its icon, current one ticked.
- Closes on Escape or outside click, keyboard friendly.

Footer
- Its own background: one step off the page surface (slightly darker in light, slightly lighter in dark), thin top border, theme aware.
- Full width, inner content on the same max width as the pages (not pushed to the right).
- Grouped columns (Product, Open source, Legal, Made by) on a grid; bottom row with version, theme switcher and copyright.
- Small logo + one line about the app on the left. Links get a subtle hover colour and underline.
- Stacks neatly on phone; groups can collapse into accordions.

Surfaces
- Clear layers: page background, sidebar, cards and panels, popovers, each its own token in light and dark.
- Sidebar gets its own surface + border, active item with an accent pill.
- Cards and panels: subtle border + soft shadow in light, lighter surface in dark instead of shadow.
- Section headers inside pages with a thin divider so long pages don't blend together.

Sticky header
- Sticky top bar, transparent at the top, then a blurred background + thin border once you scroll.
- Hides on scroll down, shows on scroll up on phone.

Motion and feedback (small JS, respect prefers-reduced-motion)
- Buttons: pressed state, spinner inside while loading, tick when done.
- Toasts: slide in, stack, auto hide with a progress bar, undo where it makes sense.
- Skeletons with a soft shimmer. Lists stagger in, rows lift slightly on hover.
- Stat numbers count up on load. Charts draw in on first view.
- Soft fade between pages (View Transitions API). Popovers and menus scale and fade in from where they open.
- "Last checked" time updates live. Small burst when a repo hits 10/50/100 stars.
- Keep it subtle and fast, nothing over ~250ms except the chart draw.

Extras
- Ctrl+K command palette to jump to repos, pages and settings.
- Press ? to show keyboard shortcuts. Tooltips on icon buttons.

Rules for all of the above
- Semantic HTML, BEM CSS, lint rules over comments, CLAUDE.md as before.
- New colours, shadows, blur and motion only as design tokens (CSS custom properties), no hard-coded values.
- JS: small modules, progressive enhancement (pages still work without it), no new frameworks or heavy libraries without asking.
- Every popover, menu and palette: aria roles, focus trap, Escape to close, visible focus.
- Lint, tests and accessibility scan pass after each change.
