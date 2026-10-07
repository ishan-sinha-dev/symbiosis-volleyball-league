# 🏐 Symbiosis Volleyball League

The official **player auction and tournament manager** for the Symbiosis Volleyball League, designed and built by **Ishan Sinha (Batch 23-27)**.

The admin runs the auction and the tournament from one screen. The 8 team captains and any spectators watch the same live view on their own devices: bids, purses, squads, standings, schedule and the qualifier graph all update instantly.

**Stack:** Python (FastAPI) backend · React (Vite) frontend · live updates over Server-Sent Events · data in Supabase (or a local JSON file when running on your own computer).

---

The login page shows the team logos as a downward triangle (tap yours to enter), with **Spectator** and **Admin** cards underneath.

## Who can do what

| Role | How they enter | What they can do |
|---|---|---|
| **Admin** | **Admin** card, then username + password | Everything: run the auction, import players, enter results, schedule, undo |
| **Team captain** | Tap their team on the login page (no password) | View only. Their own team is highlighted |
| **Spectator** | **Spectator** card, or open `https://<your-site>/#watch` | View only. Sees everything a captain sees |

Every action is checked on the server, so view-only roles cannot change anything even by sending requests by hand.

---

## Auction

- **Live stage:** the player on the block with photo, details, a large animated price and the leading team. Bids are called in the room and recorded by the admin.
- **Prices in words:** shown as "₹ 1 Lakh 35 Thousand", never raw digits.
- **Purses:** every team starts with ₹20 Lakh. A bid can never exceed a team's remaining purse. Optional maximum squad size.
- **Tiered bid steps:** starting price ₹20,000; +₹20,000 below ₹1 Lakh, +₹35,000 from ₹1 Lakh to ₹3 Lakh, +₹50,000 from ₹3 Lakh. Base price, steps and limits are editable.
- **Selling:** tap a team to bid, then **SOLD** or **UNSOLD**. Or **Sell directly** to give a player to a team for any agreed amount. Undo the last bid, or send the player back to the pool.
- **Unsold list:** the admin can assign any unsold player to a team later, or return them all to the pool.
- **Highest bid, male and female:** two live cards show the most expensive male and female player so far. When the player on the block passes the record, the card switches to the live bid (with a LIVE tag) and changes with every bid. Gender comes from the sheet's Gender column.
- **Bid history:** the stage lists every bid on the player as it happens (team, amount, newest first). After the player is sold or goes unsold, their card in the Players tab has a **Bid history** button that opens the full list with the winning bid marked, for everyone. Up to 100 bids per player are kept; undo removes a bid from the list; it is cleared by reset or removing the player.
- **Celebration:** a full-screen SOLD / UNSOLD overlay with confetti on every connected device.
- **Team boxes:** each team's captain, purse left, amount spent and every player bought with the price paid.

## Players

- **Import** from an Excel workbook, a CSV, or straight from a shared Google Sheet link (see [Adding the players](#adding-the-players)).
- **Players tab:** searchable cards filtered by pool / sold / unsold, with every sheet column shown (except private ones).
- **Photos** from the Drive links in the sheet, with initials as a fallback (see [Player photos](#player-photos)).
- **Admin tools:** delete any player (a sale is refunded), remove all players, add one player.

## Tournament

A **Tournament** tab, visible to everyone and editable only by the admin.

- **Standings:** live table with played, won, lost, sets won and lost, set difference and points. Default scoring: **2 points per match won, +1 per set won, −1 per set lost** (editable). Ties are broken by matches won, then set difference, then sets won.
- **Fixtures & results:** one click creates a single round robin (every team plays every other team once: 28 matches in 7 rounds for 8 teams). The admin enters each match as sets won. League matches are best of 3, sets to 15.
- **Qualifier graph:** the top 4 qualify, IPL style: Qualifier 1 (1st v 2nd), Eliminator (3rd v 4th), Qualifier 2 (loser of Qualifier 1 v winner of the Eliminator), Final. Knockout sets are to 25: Qualifier 1, Qualifier 2 and the Final are best of 5, the Eliminator best of 3. The graph fills in as results are entered and names the champion. All formats are editable.
- **Format:** the rules above written out from the current settings.
- **Schedule:** date, time and court for every match, grouped by day for everyone.
  - **Auto-fill:** first match time, minutes per match and matches per day for the league, plus an optional separate day and gaps for the knockouts.
  - **Move matches:** nudge one match, delay or bring forward a match and all later ones, or swap two matches (from Fixtures or Schedule).
  - **Match numbers renumber automatically:** numbers follow the play order and are never stored, so a swap fixes them by itself.
  - **Pull matches forward:** if a day finishes early, the next unplayed league matches move into the spare time at the end of that day (up to a chosen end time), and the next day starts at its usual time again. Knockouts and played matches never move.
- If a result change alters who qualifies, the dependent knockout results are cleared so the graph never shows an impossible result.

## Admin extras

- **Undo / redo:** **↶ Undo** in the header (on every screen) takes back the last admin change and shows what it will undo; **↷ Redo** puts it back. Covers bids, sales, assigning or deleting players, imports, results, schedule moves, swaps and resets. The last 50 changes are kept while the server is running; the list is cleared if the server restarts or sleeps. Logins and the admin password are never rolled back.
- **Teams:** edit team names, captains and purses; upload a team logo (default logos for four teams ship in `web/public/teams/`).
- **Rules:** edit bid steps, base price, squad limit, tournament scoring and set formats.
- **Live log:** the activity log on the Auction page has a **Clear log** button (admin). It only empties the log; sales, purses and results are untouched, and it can be undone.
- **Loading screens:** a bouncing volleyball shows wherever the app waits: at start-up while a sleeping server wakes, while connecting after login, while the team list loads, while signing in, as a small "Working…" pill for any slow action, and as "Reconnecting…" if the live connection drops (it reconnects by itself).
- **Reset:** reset the auction, or reset the tournament, each behind a confirmation.
- **Storage warning:** a red bar appears for the admin if saving to the database fails.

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
- The admin password is set with the `ADMIN_PASSWORD` environment variable the first time the app starts with no saved data (default `admin123`; change it in Admin, or set the variable, before sharing the link).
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

## Deploy (Render + Supabase, free)

1. **Supabase:** create a project, open **SQL Editor**, run `supabase.sql`. From Project Settings → API copy the **Project URL** and the **service_role (secret)** key. Never use the anon/publishable key and never commit the secret key.
2. **Render:** New → Blueprint from this GitHub repo (it reads `render.yaml`). Set three environment variables:
   - `SUPABASE_URL`: the project address, e.g. `https://abcdxyz.supabase.co`
   - `SUPABASE_SERVICE_KEY`: the service_role secret key
   - `ADMIN_PASSWORD`: your admin password
3. The built frontend (`web/dist`) is committed, so Render needs no Node build. After changing the frontend, run `npm run build` in `web` and commit `web/dist`.

Render's free service sleeps after about 15 minutes with no visitors (the first load can then take about a minute), so open the site a few minutes before each session.

### Optional: Netlify for the web page (no waiting screen)

Render's free server sleeps, and while it wakes the visitor would otherwise see Render's own loading screen. To avoid that, host only the web page on Netlify (always on) and keep the server on Render:

1. **Netlify:** New site from Git, pick this repo (`netlify.toml` sets the build). Under Site settings → Environment variables add `VITE_API` = your Render address, e.g. `https://symbiosis-volleyball-league.onrender.com` (no trailing slash), then deploy.
2. **Render:** add the environment variable `CORS_ORIGINS` = your Netlify address, e.g. `https://symbiosis-volleyball-league.netlify.app`, then redeploy.
   Capitals, quotes, spaces and a trailing slash are ignored. Use `*` to allow any page. Open `https://<render-site>/api/health`: its `cors` list shows exactly which addresses the server accepts.
3. Share the Netlify address. The page opens instantly; if the server is asleep a bouncing volleyball shows "Warming up the court…" and the login appears on its own as soon as the server answers. To keep the server awake during an event you can also ping `https://<render-site>/api/health` every 5 minutes with a free uptime monitor.

Without `VITE_API` the page talks to the server it was loaded from, exactly as before.

### If something looks wrong

Open `https://<your-site>/api/health`. It shows where data is saved (`supabase` or `file`) and the last save error.

The app refuses to start, with a clear message in the logs, if:
- it runs on Render without `SUPABASE_URL`, or
- Supabase can be read but not written. This almost always means the anon/publishable key was used instead of the service_role key.

---

## Tests

All tests run without a server and use a temporary state, so they never touch real data.

```bash
python test_main.py        # smoke test of the auction flow
python test_edges.py       # permissions, purses, increments, imports, logos, spectator
python test_tournament.py  # fixtures, points, knockouts, schedule, moves, swaps, numbering
python test_undo.py        # undo / redo
python test_storage.py     # Supabase storage with a fake backend, startup safety checks
python test_cors.py        # lets a page hosted on Netlify call the server
python test_bids.py        # bid history
python test_cors.py        # allows the Netlify page to call the server
```

## Project layout

```
main.py            FastAPI app: logins, auction rules, import, live feed, undo, storage
tournament.py      Round-robin fixtures, standings, playoffs, schedule, swaps (pure functions)
requirements.txt   Python dependencies
render.yaml        Render service definition
supabase.sql       One-time database table
web/src/App.jsx    React UI: login, auction, players, teams, tournament, admin
web/src/Boot.jsx   Start-up check: shows the bouncing volleyball while the server wakes
netlify.toml       Optional Netlify build for the web page
web/src/style.css  Styling
web/public/        League logo and default team logos
web/dist/          Built frontend (committed so Render needs no Node)
test_*.py          Tests (see above)
CHANGELOG.md       What was built, in order
LICENSE            All rights reserved
```

## Credits & license

Designed and built by **Ishan Sinha** (Batch 23-27) for the Symbiosis Volleyball League.

Copyright © Ishan Sinha. All rights reserved. This project may not be copied, modified, redistributed or presented as someone else's work without written permission; see [LICENSE](LICENSE). A credit footer is shown on every page of the app and must not be removed.
