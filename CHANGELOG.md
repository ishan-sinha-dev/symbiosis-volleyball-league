# Changelog

Designed and built by Ishan Sinha (Batch 23-27).

## Latest
- **Ended events on the first screen:** an event whose tournament has ended shows "Ended" with the date, and only an event still running is tagged Ongoing.
- **Choose the tournament's end date:** the End tournament confirmation has a date and time box, so a tournament closed after the event shows the day it really finished.
- **End tournament:** a button in the Admin tab closes the tournament; everyone sees the date and time, and results, scores and the schedule are final until the admin reopens it.
- **Import players panel:** the three import sources sit side by side on a laptop and stack on a phone, with matching input and button widths; adding one player and moving unsold players back are in their own Players panel.
- **Change logo:** the logo button says Change logo when a team already has one.
- **Admin password is locked:** nobody, the admin included, can change it from the app, and it is no longer shown on the Admin page or sent to any screen.
- **Admin page layout:** bid rules, teams, the danger zone and the event tools are aligned panels on a laptop and stack cleanly on a phone; team rows replace the cramped table, button labels no longer break mid-word, and Undo and Redo are icons on a phone.
- **New event asks for the user ID too:** the form has three boxes (event name, user ID, password), and the server checks the admin user ID as well as the password.
- **Neon is the only database:** with the data moved, Supabase support, its settings and its set-up script are removed from the code.
- **Neon storage:** the saved data can live in Neon (Postgres): set `DATABASE_URL` and the server creates its table, copies everything across from Supabase once if that is still configured, and from then on uses only Neon. Logins and the admin password move with the data. Supabase remains supported.
- **Phone layout:** the logo and league name share one header row; team cards show Left, Spent and Players as rows so long amounts no longer break mid-word; the standings keep Diff and Pts on screen and Player of the match shows rank, player and awards, with no sideways scrolling.
- **Purses lock when the auction ends:** after End auction nobody, the admin included, can edit a purse, delete a sold player or remove all players while any is sold, until the auction is reopened.
- **End auction button:** replaces the closing date. The admin ends the auction from the Auction page; everyone sees the date and time it was closed, and the admin can reopen it there. An old closing date that had already passed is carried over as the closing time.
- **Call a chosen player:** next to the random draw, the auctioneer can search by name, position or other details and call any eligible player straight to the block.
- **Unsold twice stays unsold:** a player who goes unsold a second time is marked "Unsold twice" and never returns to the block or the pool; the admin can still assign them directly to a team.
- **Delete event:** the admin can remove an event for good from Admin, after entering the password again; everyone watching it returns to the first screen, and the last event cannot be deleted.
- **Rename event:** changes only the name shown, so logins and spectator links keep working.
- **Remove all teams:** one button clears the team list and returns every bought player to the pool (undoable).
- **Redesign:** quiet ink-grey surfaces with the logo's gold as the single accent, line icons in place of emoji, sentence-case labels, Geist Sans for text with Geist Mono for prices and scores, spacing on a 4px grid, and a thin line in each team's colour wherever a team appears. The ongoing event has a gold border and a live dot in place of the glow.
- **Faster bids and sales:** every screen updates before the save, which now runs in the background; uploaded team logos are sent as cached addresses, so a live update is about a quarter of its earlier size.
- **Reload keeps you signed in:** reloading the page is no longer treated as a logout.
- **Vercel is the only page host:** the Netlify build file and the Netlify and Cloudflare instructions are gone.
- **Repository layout:** the server lives in `backend/`, the database script in `database/` and the tests in `test/`; the README now describes what the app offers.
- **Losing to a bye costs 5 points:** the team the bye was given against gets −5 (editable under Tournament → Format).
- **Bye:** a button on each league match gives one team the win without playing: match-win points only, no set points for either team.
- **Move to another day:** move the first N matches of a day to any other day, which also undoes an accidental push to the next day; the push confirmation now names the count and the day.
- **Glowing ongoing event:** the newest event is a bright glowing box on the first screen; hover makes it normal. (Later replaced by a gold border and a live dot.)
- **Locked results:** a saved match is read-only until the admin unlocks it, and locks again after a change.
- **Pause:** a live-scored match can be paused and resumed; everyone sees PAUSED and scoring is frozen meanwhile.
- **Direct score entry:** type the points of the set in play during live scoring, and enter every set's points for a match that has ended (or needs correcting); the result and set scores are saved together.
- **No court field:** the schedule is just date and time (one court).
- **Auction closing date:** the admin sets when the auction ends; afterwards the Auction page says it is closed and points to the Tournament page, and auction actions are refused. (Later replaced by the End auction button.)
- **Live set scoring:** the admin scores a match point by point; everyone sees the set in play, finished sets and sets won live, and the result saves itself when the match is won.
- **Push unplayed matches to the next day:** a button on each day in Fixtures and Schedule moves that day's unplayed league matches to the next day; played matches and knockouts stay.
- **Compact bid buttons:** the team buttons on the Auction stage show just the logo and name (purse left is in the tooltip and in the team boxes below).
- **Jump bid:** a team can go straight to a chosen amount, validated against the same bid steps; one entry in the bid history.
- **Events:** the first screen now lists events (SVL 26, SVL 27 ...). The admin can create a new, empty event; each has its own players, bids, teams, tournament and undo history. Existing data stays in the first event.
- **Playoff slots follow the points table live:** while the league is running, the qualifier graph and knockout cards show the current top teams (marked "current table") and update after every league match; they lock in when the league ends.
- **Knockouts in Fixtures:** knockout matches with a date (for example 11 Oct) now also appear under that day in Fixtures & results, with score and player-of-the-match entry for the admin.
- **Playoff format follows the teams:** the admin picks IPL style (top 4), two semi-finals and a Final (top 4) or a straight Final (top 2) under Tournament → Format; with fewer than 4 teams it is always a straight Final. The table highlight, qualifier graph, schedule and rules page all follow. Also restored the missing "Save rules" button on the scoring settings.
- **Login screen adapts to the team count:** teams are arranged in tapering rows of up to 4 for any number of teams.
- **Add / remove teams:** the admin can add a team with its captain or remove one from Admin → Teams. A removed team's players go back to the pool. Locked while fixtures exist (reset the tournament first).
- **Player of the match:** the admin picks one per match from a dropdown of the two squads, shown to everyone, with a leaderboard of awards.
- **Bid history:** every bid is kept with its team, amount and time. The stage lists the live bids; after a sale or UNSOLD a **Bid history** button on the player card shows the full list with the winning bid marked.
- **Hosting:** the web page can live on Netlify (opens instantly) while the server stays on Render and the data in Supabase. Start-up volleyball loader while a sleeping server wakes. `VITE_API` and `CORS_ORIGINS` connect the two; the server accepts messy `CORS_ORIGINS` values and `/api/health` lists what it accepts. (The page host later moved to Vercel.)
- **Login page:** team logos in a downward triangle, with Spectator and Admin cards underneath.
- **Loading screens everywhere:** connecting, loading teams, signing in, a "Working…" pill for slow actions, "Reconnecting…" when the live connection drops.

## Tournament and admin tools
- Tournament tab: standings, round-robin fixtures, IPL-style qualifier graph (top 4), format page. Points: 2 per match win, +1 per set won, -1 per set lost (editable). League best of 3 to 15; knockouts to 25 (Qualifier 1, Qualifier 2 and the Final best of 5, Eliminator best of 3).
- Schedule: date, time and court per match, auto-fill (with the knockouts on their own day), move, swap (match numbers renumber themselves) and pull matches forward when a day finishes early.
- Admin: undo / redo for every change, delete or remove all players, clear the live log, team logos, scoring and set-format rules, storage warning.
- Auction page: live highest bid for male and female players.
- Access: one-tap team entry, spectator page (`/#watch`).
- Players: import from Excel, CSV or a shared Google Sheet link with automatic clean-up; Drive photos.
- Deployment: Render + Supabase with start-up checks and `/api/health`.

## v1.0 - Symbiosis Volleyball League player auction
- Live auction stage for every screen (server-sent events): player on the block, price in words (lakhs/thousands), leading team, SOLD/UNSOLD celebration with confetti.
- Admin runs everything: bids per team, SOLD / UNSOLD, undo bid, back to pool, direct "sell for any amount", assign unsold players to a team, release a sold player (refund).
- Tiered bid increments (20k / 35k / 50k), base price, purses (Rs 20 Lakh) and optional squad limit, all editable. Purse limits enforced on the server.
- Captains are view-only; the admin has a password login.
- Dark theme, Geist Mono font, league and team logos, mobile menu, toasts, empty states, 404 page, in-app dialogs.
- Edge-case test suite, input validation, credit footer, LICENSE (all rights reserved), CODEOWNERS, signed commits and signed tag.
