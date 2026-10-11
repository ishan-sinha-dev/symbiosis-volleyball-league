# 🏐 Symbiosis Volleyball League

The official **player auction and tournament manager** for the Symbiosis Volleyball League, designed and built by **Ishan Sinha (Batch 23-27)**.

The admin runs the auction and the tournament from one screen. The team captains and any spectators watch the same live view on their own devices: bids, purses, squads, standings, the schedule and the qualifier graph all update instantly.

**Stack:** Python (FastAPI) backend · React (Vite) frontend · live updates over Server-Sent Events · data in Supabase (or a local JSON file when running on your own computer).

## How it is hosted

```
Visitor's browser ──► Vercel   (the web page: always on, opens instantly)
                         (Cloudflare Pages or Netlify work the same way)
        │
        └──────────► Render    (the server: auction + tournament logic, live feed)
                         │
                         └───► Supabase  (the saved data)
```

- **Vercel** (the page host) only serves the page. While the free Render server wakes up, the page shows a bouncing volleyball instead of a blank screen. Any free static host works; the steps for Vercel, Cloudflare Pages and Netlify are under [Deploy](#3-the-web-page-optional-but-recommended).
- **Render** runs the server. It can also serve the page itself, so a separate page host is optional.
- **Supabase** keeps all data, so nothing is lost when Render sleeps or restarts.

---

## Events

The first screen lists the **events** (for example SVL 26 and SVL 27). Each event is a complete, separate league: its own players, bids, purses, teams, fixtures, results, schedule, Player of the Match and undo history. Pick one to continue to its login.

- **The newest event glows** with an "ONGOING" tag on the first screen so everybody knows where to click; it calms down when the mouse is over it. Older events are plain.
- **New event (admin):** on the first screen, enter a name (for example `SVL 27`) and the admin password. The new event starts empty: no players, bids, results or schedule, full purses. You can keep the same teams, captains and logos or start with no teams and add them under Admin → Teams.
- Everything already saved belongs to the first event, so nothing is lost; older logins and spectator links keep working.
- Spectator link: `https://<your-site>/#watch` for the first event, `https://<your-site>/#watch/svl27` for another (the id is the event name in lower case without spaces).
- Live updates, undo and saving never mix events. In Supabase the events use rows of the same table (no new SQL); on your computer each event has its own `state.<n>.json` and the list is in `events.json`.

## Logging in

After choosing the event, the login page shows the team logos as a **tapering triangle of rows** that adjusts to any number of teams (tap yours to enter), with **Spectator** and **Admin** cards underneath.

| Role | How they enter | What they can do |
|---|---|---|
| **Admin** | **Admin** card, then username + password | Everything: run the auction, import players, enter results, schedule, undo |
| **Team captain** | Tap their team (no password) | View only. Their own team is highlighted |
| **Spectator** | **Spectator** card, or open `https://<your-site>/#watch` | View only. Sees everything a captain sees |

Every action is checked on the server, so view-only roles cannot change anything even by sending requests by hand.

---

## Auction

- **Live stage:** the player on the block with photo, details, a large animated price and the leading team. Bids are called in the room and recorded by the admin.
- **Prices in words:** shown as "₹ 1 Lakh 35 Thousand", never raw digits.
- **Purses:** every team starts with ₹20 Lakh. A bid can never exceed a team's remaining purse. Optional maximum squad size.
- **Tiered bid steps:** starting price ₹20,000; +₹20,000 below ₹1 Lakh, +₹35,000 from ₹1 Lakh to ₹3 Lakh, +₹50,000 from ₹3 Lakh. Base price, steps and limits are editable.
- **Jump bid:** under the team buttons, pick a team and type an amount to take the bid straight there. The amount must be one the normal bid steps would reach (for example from ₹1 Lakh: 1.35, 1.70, 2.05 ... Lakh); otherwise the nearest valid step is shown. It counts as one bid in the history.
- **Compact team buttons:** the bid buttons on the stage show just the team logo and name (the purse left is in the tooltip and in the team boxes below).
- **Selling:** tap a team to bid, then **SOLD** or **UNSOLD**. Or **Sell directly** to give a player to a team for any agreed amount. Undo the last bid, or send the player back to the pool. Putting a player on the block from the Players tab jumps straight to the Auction tab.
- **Unsold list:** the admin can assign any unsold player to a team later, or return them all to the pool.
- **Highest bid, male and female:** two live cards show the most expensive male and female player so far. When the player on the block passes the record, the card switches to the live bid (with a LIVE tag) and changes with every bid. Gender comes from the sheet's Gender column.
- **Bid history:** the stage lists every bid on the player as it happens (team, amount, newest first). After the player is sold or goes unsold, their card in the Players tab has a **Bid history** button that opens the full list with the winning bid marked, for everyone. Up to 100 bids per player are kept; undo removes a bid from the list; reset or removing the player clears it.
- **Closing date:** the admin sets a date and time under Admin → Bid rules (empty = no closing date). Everyone sees "The auction closes on ..." until then. After it, the Auction page shows "The auction is closed" with a **Go to Tournament** button to view fixtures and results, and the server refuses bidding, drawing, selling, assigning and releasing (the purses, squads, highest bids and log stay visible). The admin can still manage players, teams and the tournament, and moving the date forward or clearing it reopens the auction. The time is the admin's own local time.
- **Celebration:** a full-screen SOLD / UNSOLD overlay with confetti on every connected device.
- **Team boxes:** each team's captain, purse left, amount spent and every player bought with the price paid.
- **Live log:** a running list of what happened (admin can clear it).

## Players

- **Import** from an Excel workbook, a CSV, or straight from a shared Google Sheet link (see [Adding the players](#adding-the-players)).
- **Players tab:** searchable cards filtered by pool / sold / unsold, with every sheet column shown (except private ones).
- **Photos** from the Drive links in the sheet, with initials as a fallback (see [Player photos](#player-photos)).
- **Admin tools:** delete any player (a sale is refunded), remove all players, add one player.

## Tournament

A **Tournament** tab, visible to everyone and editable only by the admin.

- **Standings:** live table with played, won, lost, sets won and lost, set difference and points. Default scoring: **2 points per match won, +1 per set won, −1 per set lost** (editable). Ties are broken by matches won, then set difference, then sets won.
- **Fixtures & results:** one click creates a single round robin (every team plays every other team once: 28 matches in 7 rounds for 8 teams). The admin enters each match as sets won. League matches are best of 3, sets to 15. Knockout matches that have a date also appear here under their day (for example 11 Oct).
- **Qualifier graph:** the top 4 qualify, IPL style: Qualifier 1 (1st v 2nd), Eliminator (3rd v 4th), Qualifier 2 (loser of Qualifier 1 v winner of the Eliminator), Final. Knockout sets are to 25: Qualifier 1, Qualifier 2 and the Final are best of 5, the Eliminator best of 3. The graph names the champion.
  - **Follows the points table live:** while the league is running, the slots show the current top teams (marked "current table") and change after every league match. They lock in when the last league match is entered, and knockout results can only be entered from then on.
  - **Playoff format is the admin's choice** (Tournament → Format): IPL style (top 4), two semi-finals and a Final (top 4), or a straight Final (top 2). With fewer than 4 teams it is always a straight Final. Changing the format clears playoff results already entered. Set lengths and scoring are editable too.
- **Live set scoring:** on any match card (Fixtures & results, including dated knockouts) the admin presses **Start live scoring**, then **+1** for each point and **End set** when a set is over. Everyone sees a pulsing **LIVE** tag, the points of the set in play, the finished sets and the sets won so far, updating at once. When a team has won enough sets the result is saved by itself with every set score kept on the card. **Reopen set** takes back a set closed by mistake and **Stop** discards the live scoring. Typing a result by hand still works and replaces live scoring. Point-by-point scores are kept in memory only (they are not written to the database or the undo list); the finished result is.
- **Pause:** a match being scored live has a **⏸ Pause** button (break, rain, injury). Everyone sees **⏸ PAUSED** instead of LIVE, and the scoring buttons are frozen until the admin presses **▶ Resume**. Stop still works while paused.
- **Typing the numbers directly:** during live scoring the points of the set in play are boxes the admin can type into (press Enter or tap away) as well as using +1 / −. For a match that was not scored live, or one that has ended and needs correcting, **Enter set scores** on the match card takes the points of every set (for example 15–12, 10–15, 15–9); sets won and the result are worked out, saved (replacing an earlier result) and shown on the card. The set scores must add up to a finished match.
- **Saved matches are locked:** once a match has its result saved, its card (in Fixtures & results and the Schedule, league and knockout) shows "🔒 Saved and locked". The admin presses **Unlock to edit** to reveal the result, set score, Player of the Match, swap and date controls, and the card locks again by itself after a change is saved or with **Lock again**. This protects finished matches from accidental changes on the screen; every change can still be undone with Undo.
- **Bye:** on a league match the admin presses the name of the team that gets a bye (inside the match's controls, behind the lock once saved). That team is given the win without playing: it earns the match-win points only (2 by default) and **no set points**; the other team gets a loss with no set penalty but **−2 points** (the setting "Losing to a bye" under Tournament → Format, editable). The card shows **W** and **–** with "Bye · won without playing". Entering a result by hand, clearing the result, or choosing the other team replaces it. Byes are not available for knockouts.
- **Player of the match:** the admin picks the player from a dropdown of the two teams in that match (captain plus every player bought), on any league or knockout match; it saves as soon as it is chosen. It shows for everyone on the match card, in the schedule and on the qualifier graph.
- **Player of the match leaderboard:** a **⭐ Player of the match** view in the Tournament tab ranks players by awards (🥇🥈🥉, ties share a place) with their team and the matches they won it in. It builds itself from the names the admin picks.
- **Format:** the rules above written out from the current settings.
- **Schedule:** date and time for every match, grouped by day for everyone.
  - **Auto-fill:** first match time, minutes per match and matches per day for the league, plus an optional separate day and gaps for the knockouts.
  - **Move matches:** nudge one match, delay or bring forward a match and all later ones, or swap two matches (from Fixtures or Schedule).
  - **Match numbers renumber automatically:** numbers follow the play order and are never stored, so a swap fixes them by itself.
  - **Push unplayed to next day:** each day heading has a button (admin) that moves that day's unplayed league matches to the next day, ahead of that day's own matches, which slide later to make room. Played matches and knockouts never move, and match numbers follow. If the next day is a knockout day it asks for another.
  - **Move to another day:** a second button on each day heading moves the first N matches of that day (played or not) to any other day, in the same order and spacing, in front of that day's own matches. The day they left starts at its usual time again. It also undoes an accidental push (move the same number of matches back to the original day). The push button now says how many matches move and to which day before asking to confirm.
  - **Pull matches forward:** if a day finishes early, the next unplayed league matches move into the spare time at the end of that day (up to a chosen end time), and the next day starts at its usual time again. Knockouts and played matches never move.
- If a result change alters who qualifies, the dependent knockout results are cleared so the graph never shows an impossible result.

## Admin extras

- **Undo / redo:** **↶ Undo** in the header (on every screen) takes back the last admin change and shows what it will undo; **↷ Redo** puts it back. Covers bids, sales, assigning or deleting players, imports, results, schedule moves, swaps, clearing the log and resets. The last 50 changes are kept while the server is running; the list is cleared if the server restarts or sleeps. Logins and the admin password are never rolled back.
- **Teams:** edit team names, captains and purses, **add a team with its captain or remove one** (its players return to the pool), and upload a team logo (default logos for four teams ship in `web/public/teams/`). Adding or removing a team needs the tournament to be reset first, because fixtures are built from the team list; the login page adapts by itself.
- **Rules:** edit bid steps, base price, squad limit, tournament scoring and set formats.
- **Clear log:** empties the live log only; sales, purses and results are untouched.
- **Reset:** reset the auction, or reset the tournament, each behind a confirmation.
- **Storage warning:** a red bar appears for the admin if saving to the database fails.

## Loading screens

A bouncing volleyball shows wherever the app waits: at start-up while a sleeping server wakes, while connecting after login, while the team list loads, while signing in, as a small "Working…" pill for any slow action, and as "Reconnecting…" if the live connection drops (it reconnects by itself).

---

## Run it on your computer

Requirements: Python 3.10+ and Node 18+.

```bash
pip install -r requirements.txt
cd web && npm install && npm run build && cd ..
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000. For other devices on the same Wi-Fi use `http://<your-pc-ip>:8000`.

- Without Supabase settings the app saves to `state.json` in the project folder. Delete it to start a completely fresh auction.
- While working on the frontend, run `npm run dev` inside `web` (it proxies `/api` to port 8000).

## Adding the players

Download the registration Google Sheet as Excel (`.xlsx`) or CSV, then use **Admin → Import players**:

1. **Google Sheet link:** paste the link (the sheet must be shared as "Anyone with the link") and press Import.
2. **Excel or CSV file:** upload it. For a workbook the raw form-responses sheet is picked automatically.
3. **Paste CSV text.**

The importer cleans the data as it goes: section headings and duplicates are skipped, batches and experience are tidied, and private columns (email, phone, PRN, photo link text) are never stored. Players already in the auction are never added twice, so import again any time to pick up late registrations. For a CSV, the first column with "name" in its header is the player name.

You can also save the sheet as `players.csv` in the project folder; it loads automatically on first start when there are no players. `players.csv` and `state.json` are git-ignored because they hold personal data.

### Player photos

Photos come from the Drive links in the registration sheet. Keep Google Drive sharing set to **Anyone with the link (Viewer)** on both the sheet and the form's photo upload folder (named like "... (File responses)"). Otherwise players show their initials.

---

## Deploy

### 1. Supabase (the data)

Create a project, open **SQL Editor**, run `supabase.sql`. From Project Settings → API copy the **Project URL** and the **service_role (secret)** key. Never use the anon/publishable key and never commit the secret key.

### 2. Render (the server)

New → Blueprint from this GitHub repo (it reads `render.yaml`), then set these environment variables:

| Variable | Value | Needed |
|---|---|---|
| `SUPABASE_URL` | project address, e.g. `https://abcdxyz.supabase.co` | always |
| `SUPABASE_SERVICE_KEY` | the service_role secret key | always |
| `ADMIN_PASSWORD` | your admin password | always |
| `CORS_ORIGINS` | the address of your page host, e.g. `https://symbiosis-volleyball-league.vercel.app` | only with a separate page host |

For `CORS_ORIGINS`, capitals, quotes, spaces and a trailing slash are ignored, a missing `https://` is added, several addresses can be separated by commas (list every page host you use), and `*` allows any page.

The built frontend (`web/dist`) is committed, so Render needs no Node build. After changing the frontend, run `npm run build` in `web` and commit `web/dist`.

Render's free service sleeps after about 15 minutes with no visitors, and the first request after that can take about a minute. To keep it awake during an event, a free uptime monitor can open `https://<render-site>/api/health` every 5 minutes.

### 3. The web page (optional but recommended)

Without a separate page host, a visitor to a sleeping Render server first sees Render's own loading screen. With one, the page opens instantly and shows the volleyball while the server wakes. All three options below are free, build the same `web` folder, and need the same environment variable, `VITE_API` = your Render address, e.g. `https://symbiosis-volleyball-league.onrender.com` (no trailing slash). It is built into the page, so after changing it, redeploy.

| Host | Settings |
|---|---|
| **Vercel** (the one in use; Hobby plan, personal use) | Add New → Project, Framework **Vite**, Root Directory `web` (build `npm run build`, output `dist`), variable `VITE_API`. |
| **Cloudflare Pages** (no usage credits to run out) | Workers & Pages → Create → Pages → Connect to Git. Build command `cd web && npm install && npm run build`, output directory `web/dist`, variable `VITE_API`. |
| **Netlify** | New site from Git; `netlify.toml` sets the build. Add `VITE_API` under Site configuration → Environment variables (leave "Contains secret values" unticked). Note: when a team runs out of Netlify credits, production deploys pause and the live page stays on its last build. |

Then in Render set `CORS_ORIGINS` to the page host's address (several addresses separated by commas) and save. Share the page host's address; the spectator link is `https://<page-host>/#watch`. Without `VITE_API` the page talks to the server it was loaded from, so opening the Render address itself always shows the newest version.

### If something looks wrong

- **Stuck on the volleyball:** open `https://<render-site>/api/health`. If it answers, the server is fine and the cause is `CORS_ORIGINS` (its `cors` list shows exactly which addresses the server accepts) or `VITE_API` (wrong or missing, or not redeployed).
- **Data disappears after the site sleeps:** `/api/health` shows `"storage": "supabase"` when saving works, and the last save error otherwise.
- **The app refuses to start** (the reason is in the Render logs) if it runs on Render without `SUPABASE_URL`, or if Supabase can be read but not written. The second case almost always means the anon/publishable key was used instead of the service_role key.

---

## Tests

All tests run without a server and use a temporary state, so they never touch real data.

```bash
python test_main.py        # smoke test of the auction flow
python test_edges.py       # permissions, purses, increments, imports, logos, spectator
python test_tournament.py  # fixtures, points, knockouts, schedule, moves, swaps, numbering
python test_undo.py        # undo / redo, clear log
python test_bids.py        # bid history
python test_teams.py       # add / remove teams
python test_formats.py     # playoff formats and the live table
python test_close.py       # auction closing date
python test_live.py        # live scoring, pause, typed set scores
python test_bye.py         # bye (win without set points)
python test_postpone.py    # push unplayed matches to the next day
python test_events.py      # separate events: data, logins, undo, live updates, saving
python test_storage.py     # Supabase storage with a fake backend, startup safety checks
python test_cors.py        # lets a page hosted elsewhere (Netlify, Cloudflare, Vercel) call the server
```

## Project layout

```
main.py            FastAPI app: logins, auction rules, import, live feed, undo, bid history, storage
tournament.py      Round-robin fixtures, standings, playoffs, schedule, swaps (pure functions)
requirements.txt   Python dependencies
render.yaml        Render service definition
netlify.toml       Netlify build for the web page (other hosts use the settings in the table above)
supabase.sql       One-time database table
web/src/App.jsx    React UI: login, auction, players, teams, tournament, admin
web/src/Boot.jsx   Start-up check and the bouncing-volleyball loaders
web/src/style.css  Styling
web/public/        League logo and default team logos
web/dist/          Built frontend (committed so Render needs no Node build)
test_*.py          Tests (see above)
CHANGELOG.md       What was built, in order
LICENSE            All rights reserved
```

## Credits & license

Designed and built by **Ishan Sinha** (Batch 23-27) for the Symbiosis Volleyball League.

Copyright © Ishan Sinha. All rights reserved. This project may not be copied, modified, redistributed or presented as someone else's work without written permission; see [LICENSE](LICENSE). A credit footer is shown on every page of the app and must not be removed.
