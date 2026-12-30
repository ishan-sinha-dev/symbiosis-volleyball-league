<div align="center">

<img src="web/public/logo.webp" alt="Symbiosis Volleyball League logo" width="120" />

# Symbiosis Volleyball League

**A live player auction and tournament manager, run from one screen and watched by everyone in real time.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white)
![Live updates](https://img.shields.io/badge/Live_updates-Server--Sent_Events-FF6F00)
![Supabase](https://img.shields.io/badge/Data-Supabase-3ECF8E?logo=supabase&logoColor=white)
![Frontend](https://img.shields.io/badge/Frontend-Vercel-000000?logo=vercel&logoColor=white)
![Backend](https://img.shields.io/badge/Backend-Render-46E3B7?logo=render&logoColor=black)

[Live Demo](https://symbiosis-volleyball-league.vercel.app) · [Report Bug](https://github.com/ishan-sinha-dev/symbiosis-volleyball-league/issues)

</div>

---

## What is it?

Most league auctions run on a spreadsheet and a projector. This one runs on every phone in the room.

The admin runs the player auction and the whole tournament from one screen. Team captains and spectators follow the same live view on their own devices: bids, purses, squads, standings, the schedule and the qualifier graph all update instantly, with no refresh.

Each season is a separate **event** (for example SVL 26 and SVL 27) with its own players, teams, results and history.

> **Note:** The server is hosted on Render's free tier. The first request after about 15 minutes of inactivity can take about a minute while it wakes up; the page shows a bouncing volleyball in the meantime.

## Features

| Feature | Details |
|---|---|
| Multiple events | Each event is a complete, separate league: players, bids, purses, teams, fixtures, results and undo history |
| Live auction | Bids recorded by the admin and shown on every device, with a full-screen SOLD / UNSOLD celebration |
| Tiered bid steps | +₹20,000 below ₹1 Lakh, +₹35,000 up to ₹3 Lakh, +₹50,000 above; all editable |
| Jump bids | Take the bid straight to any amount the normal steps would reach |
| Purses and squad limits | Every team starts with ₹20 Lakh; a bid can never exceed the purse left |
| Bid history | Every bid on every player, with the winning bid marked |
| Closing date | The server refuses bidding and selling after the date the admin sets |
| Standings | Live points table with editable scoring and tie-breakers |
| Fixtures | One-click single round robin (28 matches in 7 rounds for 8 teams) |
| Playoffs | IPL style, two semi-finals and a Final, or a straight Final, drawn as a live qualifier graph |
| Live set scoring | Point-by-point scoring with pause, reopen set and typed set scores |
| Byes | A win without playing: match points only, no set points |
| Player of the Match | Picked per match, with an automatic leaderboard |
| Scheduling | Auto-fill dates and times; move, swap, push and pull matches between days |
| Locked results | Saved matches are locked until the admin unlocks them |
| Undo / redo | The last 50 admin changes can be taken back or restored |
| Player import | Excel, CSV or a shared Google Sheet link; private columns are never stored |
| Roles | Admin (full control), team captain and spectator (view only) |
| Health endpoint | `GET /api/health` reports where data is saved and whether saving works |

Each feature is described in detail in the [User guide](#user-guide).

## Tech Stack

**Frontend**

- React 19, built with Vite 7
- Custom CSS (no UI framework)
- Live view over Server-Sent Events, with automatic reconnect

**Backend**

- Python 3.12, FastAPI, Uvicorn
- Tournament logic as pure functions in `tournament.py`
- `openpyxl` for Excel imports

**Data**

- Supabase in production
- A local JSON file (`state.json`) in development

**Infrastructure**

- Frontend: Vercel
- Backend: Render (`render.yaml` blueprint)

## Architecture

```
Visitor's browser ──► Vercel   (the web page: always on, opens instantly)
        │
        └──────────► Render    (the server: auction + tournament logic, live feed)
                         │
                         └───► Supabase  (the saved data)
```

- **Vercel** serves only the web page. While the free Render server wakes up, the page shows a bouncing volleyball instead of a blank screen.
- **Render** runs the server. It can also serve the page itself, so a separate page host is optional.
- **Supabase** keeps all data, so nothing is lost when Render sleeps or restarts.

## Project Structure

```
symbiosis-volleyball-league/
├── main.py               # FastAPI app: logins, auction rules, import, live feed, undo, bid history, storage
├── tournament.py         # Round-robin fixtures, standings, playoffs, schedule, swaps (pure functions)
├── requirements.txt      # Python dependencies
├── render.yaml           # Render service definition
├── supabase.sql          # One-time database table
├── CHANGELOG.md          # What was built, in order
├── LICENSE               # All rights reserved
├── test/                 # Tests (see Testing)
└── web/
    ├── public/           # League logo and default team logos
    ├── dist/             # Built frontend (committed so Render needs no Node build)
    └── src/
        ├── App.jsx       # React UI: login, auction, players, teams, tournament, admin
        ├── Boot.jsx      # Start-up check and the bouncing-volleyball loaders
        ├── main.jsx      # Entry point
        └── style.css     # Styling
```

## Getting Started

### Prerequisites

- Python 3.10+ and Node.js 18+

### Setup

```bash
# 1. Clone
git clone https://github.com/ishan-sinha-dev/symbiosis-volleyball-league.git
cd symbiosis-volleyball-league

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Build the web page
cd web && npm install && npm run build && cd ..

# 4. Start the server
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000. Other devices on the same Wi-Fi can use `http://<your-pc-ip>:8000`.

### Local development notes

- Without Supabase settings, the app saves to `state.json` in the project folder. Delete it to start a completely fresh auction.
- While working on the frontend, run `npm run dev` inside `web`. It proxies `/api` to port 8000.
- `players.csv` and `state.json` are git-ignored because they hold personal data.

## Importing players

Download the registration Google Sheet as Excel (`.xlsx`) or CSV, then use **Admin → Import players**. Three sources are supported:

1. **Google Sheet link.** Paste the link and press Import. The sheet must be shared as "Anyone with the link".
2. **Excel or CSV file.** Upload it. For a workbook, the raw form-responses sheet is picked automatically.
3. **CSV text.** Paste it directly.

The importer cleans the data as it goes:

- Section headings and duplicates are skipped, and batches and experience are tidied.
- Private columns (email, phone, PRN, photo link text) are never stored.
- Players already in the auction are never added twice, so you can import again at any time to pick up late registrations.
- For a CSV, the first column with "name" in its header is used as the player name.

You can also save the sheet as `players.csv` in the project folder. It loads automatically on first start when there are no players.

### Player photos

Photos come from the Drive links in the registration sheet. Keep Google Drive sharing set to **Anyone with the link (Viewer)** on both the sheet and the form's photo upload folder (named like "... (File responses)"). Otherwise players show their initials.

## Deployment

### 1. Supabase (data)

1. Create a project.
2. Open **SQL Editor** and run `supabase.sql`.
3. From **Project Settings → API**, copy the **Project URL** and the **service_role (secret)** key.

Never use the anon/publishable key, and never commit the secret key.

### 2. Render (server)

Choose **New → Blueprint** from this GitHub repository (it reads `render.yaml`), then set these environment variables:

| Variable | Value | Required |
|---|---|---|
| `SUPABASE_URL` | Project address, e.g. `https://abcdxyz.supabase.co` | Always |
| `SUPABASE_SERVICE_KEY` | The service_role secret key | Always |
| `ADMIN_PASSWORD` | Your admin password | Always |
| `CORS_ORIGINS` | Address of the page host, e.g. `https://symbiosis-volleyball-league.vercel.app` | Only with a separate page host |

Notes:

- **`CORS_ORIGINS` format.** Capitals, quotes, spaces and a trailing slash are ignored, and a missing `https://` is added. Separate several addresses with commas (list every page host you use). `*` allows any page.
- **Built frontend.** `web/dist` is committed, so Render needs no Node build. After changing the frontend, run `npm run build` in `web` and commit `web/dist`.
- **Sleeping.** Render's free service sleeps after about 15 minutes with no visitors, and the first request after that can take about a minute. To keep it awake during an event, a free uptime monitor can open `https://<render-site>/api/health` every 5 minutes.

### 3. Vercel (web page, optional but recommended)

Without a separate page host, a visitor to a sleeping Render server first sees Render's own loading screen. With one, the page opens instantly and shows the volleyball while the server wakes.

1. In Vercel, choose **Add New → Project**.
2. Set Framework to **Vite** and Root Directory to `web` (build command `npm run build`, output directory `dist`).
3. Add the environment variable `VITE_API` with your Render address, e.g. `https://symbiosis-volleyball-league.onrender.com` (no trailing slash).
4. In Render, set `CORS_ORIGINS` to the Vercel address and save.

`VITE_API` is built into the page, so redeploy after changing it. Without `VITE_API`, the page talks to the server it was loaded from, so opening the Render address itself always shows the newest version.

Share the Vercel address with users. The spectator link is `https://<page-host>/#watch`.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Stuck on the volleyball | Open `https://<render-site>/api/health`. If it answers, the server is fine and the cause is `CORS_ORIGINS` (the `cors` list shows exactly which addresses the server accepts) or `VITE_API` (wrong, missing, or not redeployed). |
| Data disappears after the site sleeps | `/api/health` shows `"storage": "supabase"` when saving works, and the last save error otherwise. |
| The app refuses to start | The reason is in the Render logs. It happens when the app runs on Render without `SUPABASE_URL`, or when Supabase can be read but not written. The second case almost always means the anon/publishable key was used instead of the service_role key. |

## API Reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/event-list` | None | List the events shown on the first screen |
| POST | `/api/event/new` | Admin password | Start a new, empty event |
| GET | `/api/teams` | None | List the teams for the login page |
| POST | `/api/login` | Username + password | Admin login; returns a token |
| POST | `/api/enter` | None | Captain or spectator entry; returns a view-only token |
| GET | `/api/events` | Token | Live feed of the event's state (Server-Sent Events) |
| POST | `/api/act` | Token | Every action (bid, sell, import, result, schedule, undo ...), chosen by its `type` |
| GET | `/api/bids/{pid}` | Token | Full bid history of one player |
| GET | `/api/health` | None | Where data is saved, whether saving works, and the accepted `cors` list |

## Security

| Concern | Solution |
|---|---|
| Permissions | Every action is checked on the server, so view-only roles cannot change anything even by sending requests by hand |
| Sessions | Admin logins get a random 128-bit token issued by the server |
| Admin password | Set through the `ADMIN_PASSWORD` environment variable, never committed |
| Database key | The Supabase service_role key stays on the server and never reaches the browser |
| Personal data | Email, phone, PRN and similar columns are dropped on import; `players.csv` and `state.json` are git-ignored |
| Cross-origin requests | Only the page hosts listed in `CORS_ORIGINS` may call the server |
| Sheet import | Only the sheet id is taken from a Google Sheets link; arbitrary URLs are never fetched |
| Uploads | Team logos must be images within a size limit |
| Data safety | On Render the server refuses to start without working Supabase storage, so data is never silently lost |

## Testing

All tests run without a server and use temporary state, so they never touch real data. Run them from the project root:

```bash
python test/test_main.py
```

| Test file | Covers |
|---|---|
| `test/test_main.py` | Smoke test of the auction flow |
| `test/test_edges.py` | Permissions, purses, increments, imports, logos, spectator |
| `test/test_tournament.py` | Fixtures, points, knockouts, schedule, moves, swaps, numbering |
| `test/test_undo.py` | Undo / redo, clear log |
| `test/test_bids.py` | Bid history |
| `test/test_jump.py` | Jump bids |
| `test/test_teams.py` | Add / remove teams |
| `test/test_formats.py` | Playoff formats and the live table |
| `test/test_close.py` | Auction closing date |
| `test/test_live.py` | Live scoring, pause, typed set scores |
| `test/test_bye.py` | Bye (win without set points) |
| `test/test_postpone.py` | Push unplayed matches to the next day |
| `test/test_events.py` | Separate events: data, logins, undo, live updates, saving |
| `test/test_storage.py` | Supabase storage with a fake backend, startup safety checks |
| `test/test_cors.py` | Lets a page hosted elsewhere (Vercel) call the server |

## User guide

### Events

The first screen lists the events (for example SVL 26 and SVL 27). Each event is a complete, separate league: its own players, bids, purses, teams, fixtures, results, schedule, Player of the Match and undo history. Pick one to continue to its login.

- **Ongoing event.** The newest event glows with an "ONGOING" tag so everybody knows where to click; it calms down when the mouse is over it. Older events are plain.
- **New event (admin).** On the first screen, enter a name (for example `SVL 27`) and the admin password. The new event starts empty: no players, bids, results or schedule, and full purses. You can keep the same teams, captains and logos, or start with no teams and add them under Admin → Teams.
- **Existing data.** Everything already saved belongs to the first event, so nothing is lost; older logins and spectator links keep working.
- **Spectator links.** `https://<your-site>/#watch` opens the first event and `https://<your-site>/#watch/svl27` opens another (the id is the event name in lower case without spaces).
- **Isolation.** Live updates, undo and saving never mix events. In Supabase the events use rows of the same table (no new SQL); on your computer each event has its own `state.<n>.json` and the list is in `events.json`.

### Roles and login

After choosing the event, the login page shows the team logos as a tapering triangle of rows that adjusts to any number of teams, with **Spectator** and **Admin** cards underneath.

| Role | How they enter | What they can do |
|---|---|---|
| **Admin** | **Admin** card, then username and password | Everything: run the auction, import players, enter results, schedule, undo |
| **Team captain** | Tap their team (no password) | View only. Their own team is highlighted |
| **Spectator** | **Spectator** card, or open `https://<your-site>/#watch` | View only. Sees everything a captain sees |

Every action is checked on the server, so view-only roles cannot change anything, even by sending requests by hand.

### Auction

- **Live stage.** The player on the block with photo, details, a large animated price and the leading team. Bids are called in the room and recorded by the admin.
- **Prices in words.** Shown as "₹ 1 Lakh 35 Thousand", never raw digits.
- **Purses.** Every team starts with ₹20 Lakh. A bid can never exceed a team's remaining purse. A maximum squad size is optional.
- **Tiered bid steps.** Starting price ₹20,000; +₹20,000 below ₹1 Lakh, +₹35,000 from ₹1 Lakh to ₹3 Lakh, +₹50,000 from ₹3 Lakh. Base price, steps and limits are editable.
- **Jump bid.** Under the team buttons, pick a team and type an amount to take the bid straight there. The amount must be one the normal bid steps would reach (for example from ₹1 Lakh: 1.35, 1.70, 2.05 ... Lakh); otherwise the nearest valid step is shown. It counts as one bid in the history.
- **Compact team buttons.** The bid buttons on the stage show just the team logo and name. The purse left is in the tooltip and in the team boxes below.
- **Selling.** Tap a team to bid, then **SOLD** or **UNSOLD**. Alternatively, **Sell directly** gives a player to a team for any agreed amount. The admin can undo the last bid or send the player back to the pool. Putting a player on the block from the Players tab jumps straight to the Auction tab.
- **Unsold list.** The admin can assign any unsold player to a team later, or return them all to the pool.
- **Highest bid, male and female.** Two live cards show the most expensive male and female player so far. When the player on the block passes the record, the card switches to the live bid (with a LIVE tag) and changes with every bid. Gender comes from the sheet's Gender column.
- **Bid history.** The stage lists every bid on the player as it happens (team, amount, newest first). After the player is sold or goes unsold, their card in the Players tab has a **Bid history** button that opens the full list for everyone, with the winning bid marked. Up to 100 bids per player are kept; undo removes a bid from the list; a reset or removing the player clears it.
- **Closing date.** The admin sets a date and time under Admin → Bid rules (empty means no closing date), in the admin's own local time. Everyone sees "The auction closes on ..." until then. Afterwards:
  - The Auction page shows "The auction is closed" with a **Go to Tournament** button.
  - The server refuses bidding, drawing, selling, assigning and releasing. Purses, squads, highest bids and the log stay visible.
  - The admin can still manage players, teams and the tournament. Moving the date forward or clearing it reopens the auction.
- **Celebration.** A full-screen SOLD / UNSOLD overlay with confetti on every connected device.
- **Team boxes.** Each team's captain, purse left, amount spent and every player bought with the price paid.
- **Live log.** A running list of what happened. The admin can clear it.

### Players

- **Import** from an Excel workbook, a CSV, or a shared Google Sheet link (see [Importing players](#importing-players)).
- **Players tab.** Searchable cards filtered by pool / sold / unsold, with every sheet column shown except private ones.
- **Photos** from the Drive links in the sheet, with initials as a fallback (see [Player photos](#player-photos)).
- **Admin tools.** Delete any player (a sale is refunded), remove all players, or add one player.

### Tournament

The **Tournament** tab is visible to everyone and editable only by the admin.

#### Standings and fixtures

- **Standings.** A live table with played, won, lost, sets won and lost, set difference and points. Default scoring is **2 points per match won, +1 per set won, −1 per set lost** (editable). Ties are broken by matches won, then set difference, then sets won.
- **Fixtures and results.** One click creates a single round robin, in which every team plays every other team once (28 matches in 7 rounds for 8 teams). The admin enters each match as sets won. League matches are best of 3, sets to 15. Knockout matches that have a date also appear here under their day (for example 11 Oct).
- **Format view.** The current rules written out from the settings.

#### Playoffs

- **Qualifier graph.** The top 4 qualify, IPL style: Qualifier 1 (1st v 2nd), Eliminator (3rd v 4th), Qualifier 2 (loser of Qualifier 1 v winner of the Eliminator), then the Final. Knockout sets are to 25: Qualifier 1, Qualifier 2 and the Final are best of 5, and the Eliminator is best of 3. The graph names the champion.
- **Follows the points table live.** While the league is running, the slots show the current top teams (marked "current table") and change after every league match. They lock in when the last league match is entered, and knockout results can only be entered from then on.
- **Playoff format is the admin's choice** (Tournament → Format): IPL style (top 4), two semi-finals and a Final (top 4), or a straight Final (top 2). With fewer than 4 teams it is always a straight Final. Changing the format clears playoff results already entered. Set lengths and scoring are editable too.
- **Consistency.** If a result change alters who qualifies, the dependent knockout results are cleared, so the graph never shows an impossible result.

#### Scoring a match

- **Live set scoring.** On any match card (Fixtures & results, including dated knockouts) the admin presses **Start live scoring**, then **+1** for each point and **End set** when a set is over. Everyone sees a pulsing **LIVE** tag, the points of the set in play, the finished sets and the sets won so far, updating at once. When a team has won enough sets, the result is saved automatically with every set score kept on the card.
  - **Reopen set** takes back a set closed by mistake, and **Stop** discards the live scoring.
  - Typing a result by hand still works and replaces live scoring.
  - Point-by-point scores are kept in memory only. They are not written to the database or the undo list; the finished result is.
- **Pause.** A match being scored live has a **⏸ Pause** button (break, rain, injury). Everyone sees **⏸ PAUSED** instead of LIVE, and the scoring buttons are frozen until the admin presses **▶ Resume**. Stop still works while paused.
- **Typed scores.** During live scoring, the points of the set in play are boxes the admin can type into (press Enter or tap away) as well as using +1 / −. For a match that was not scored live, or one that has ended and needs correcting, **Enter set scores** on the match card takes the points of every set (for example 15–12, 10–15, 15–9). Sets won and the result are worked out, saved (replacing an earlier result) and shown on the card. The set scores must add up to a finished match.
- **Saved matches are locked.** Once a match has its result saved, its card (in Fixtures & results and the Schedule, league and knockout) shows "🔒 Saved and locked". The admin presses **Unlock to edit** to reveal the result, set score, Player of the Match, swap and date controls. The card locks again after a change is saved, or with **Lock again**. This protects finished matches from accidental changes; every change can still be undone with Undo.
- **Bye.** On a league match, the admin presses the name of the team that gets a bye (inside the match's controls, behind the lock once saved).
  - That team is given the win without playing. It earns the match-win points only (2 by default) and **no set points**.
  - The other team gets a loss with no set penalty but **−5 points** (the "Losing to a bye" setting under Tournament → Format, editable).
  - The card shows **W** and **–** with "Bye · won without playing".
  - Entering a result by hand, clearing the result, or choosing the other team replaces it. Byes are not available for knockouts.

#### Player of the Match

- **Award.** The admin picks the player from a dropdown of the two teams in that match (captain plus every player bought), on any league or knockout match. It saves as soon as it is chosen and shows for everyone on the match card, in the schedule and on the qualifier graph.
- **Leaderboard.** A **⭐ Player of the match** view in the Tournament tab ranks players by awards (🥇🥈🥉, ties share a place) with their team and the matches they won it in. It builds itself from the names the admin picks.

#### Schedule

Every match has a date and time, grouped by day for everyone.

- **Auto-fill.** First match time, minutes per match and matches per day for the league, plus an optional separate day and gaps for the knockouts.
- **Move matches.** Nudge one match, delay or bring forward a match and all later ones, or swap two matches (from Fixtures or Schedule).
- **Automatic match numbers.** Numbers follow the play order and are never stored, so a swap corrects them automatically.
- **Push unplayed to next day.** Each day heading has an admin button that moves that day's unplayed league matches to the next day, ahead of that day's own matches, which slide later to make room. Played matches and knockouts never move, and match numbers follow. If the next day is a knockout day, it asks for another. The button says how many matches move and to which day before asking to confirm.
- **Move to another day.** A second button on each day heading moves the first N matches of that day (played or not) to any other day, in the same order and spacing, in front of that day's own matches. The day they left starts at its usual time again. This also undoes an accidental push: move the same number of matches back to the original day.
- **Pull matches forward.** If a day finishes early, the next unplayed league matches move into the spare time at the end of that day (up to a chosen end time), and the next day starts at its usual time again. Knockouts and played matches never move.

### Admin tools

- **Undo / redo.** **↶ Undo** in the header (on every screen) takes back the last admin change and shows what it will undo; **↷ Redo** puts it back. It covers bids, sales, assigning or deleting players, imports, results, schedule moves, swaps, clearing the log and resets. The last 50 changes are kept while the server is running; the list is cleared if the server restarts or sleeps. Logins and the admin password are never rolled back.
- **Teams.** Edit team names, captains and purses; add a team with its captain or remove one (its players return to the pool); and upload a team logo. Default logos for four teams ship in `web/public/teams/`. Adding or removing a team needs the tournament to be reset first, because fixtures are built from the team list. The login page adapts automatically.
- **Rules.** Edit bid steps, base price, squad limit, tournament scoring and set formats.
- **Clear log.** Empties the live log only; sales, purses and results are untouched.
- **Reset.** Reset the auction or reset the tournament, each behind a confirmation.
- **Storage warning.** A red bar appears for the admin if saving to the database fails.

### Loading screens

A bouncing volleyball shows wherever the app waits: at start-up while a sleeping server wakes, while connecting after login, while the team list loads, while signing in, as a small "Working…" pill for any slow action, and as "Reconnecting…" if the live connection drops (it reconnects automatically).

## License

All rights reserved. Built by **Ishan Sinha** (Batch 23-27) for the Symbiosis Volleyball League.

This project may not be copied, modified, redistributed or presented as someone else's work without written permission; see [LICENSE](LICENSE). A credit footer is shown on every page of the app and must not be removed.
