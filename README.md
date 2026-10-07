# 🏐 Symbiosis Volleyball League

The official player-auction web app for the **Symbiosis Volleyball League**, designed and built by **Ishan Sinha (Batch 23-27)**. The admin runs the auction from one screen; all 8 team captains watch the same live view on their own devices and see purses, bids and squads update instantly.

**Stack:** Python (FastAPI) backend · React (Vite) frontend · live updates over Server-Sent Events · state saved to a local JSON file (no database needed).

## Features

- **Admin login + one-tap team entry.** One password-protected admin account, and a one-tap entry for each team (Black Huskers, SETPOINT, Sets on the Beach, Spike Syndicates, Symbi Spikers, V Pookie, Volley Rogers, Aces). Captains are **view-only**; only the admin can bid, sell or edit anything.
- **Live auction stage.** The current player appears on every screen with their details, a large animated price and the leading team. Bidding is done in the room and recorded by the admin.
- **Highest bid, male and female.** Two live cards on the Auction screen show the most expensive male and female player so far; when the player on the block passes the record, the card switches to that live bid (with a LIVE tag) and updates with every bid. Gender comes from the sheet's Gender column.
- **Purses.** Each team starts with ₹20 Lakh (editable). A bid can never exceed a team's remaining purse.
- **Tiered bid increments.** Starting price ₹20,000. Each bid raises by ₹20,000 below ₹1 Lakh, ₹35,000 from ₹1 Lakh to ₹3 Lakh, and ₹50,000 from ₹3 Lakh onwards. All tiers, the base price and an optional max squad size are editable.
- **Sell options.** Admin taps a team to bid, then SOLD, or UNSOLD. Or use "Sell directly" to assign a player to a team for any agreed amount. Undo last bid and put-back-to-pool are available.
- **Unsold list.** Unsold players are listed, and the admin can assign any of them to a team later with a price, or send them all back to the pool.
- **Amounts in words.** Prices and purses show as e.g. "₹ 1 Lakh 35 Thousand", not raw digits.
- **Celebration screens.** A full-screen SOLD / UNSOLD overlay with confetti on every connected device.
- **Players tab.** Searchable, filterable cards (all / pool / sold / unsold) with every column from the registration sheet.
- **Main screen team boxes.** Each team's box shows its captain, purse left, total spent and every player bought with the amount paid.
- **Teams tab.** Each team's captain, purse left, amount spent and squad with the price paid for each player. Admin can release a player (price is refunded).
- **Admin tab.** Import players from CSV, add or delete players, edit team names, captains, passwords and purses, edit bid rules, reset the auction.

## Spectator page

Anyone can watch without a password: tap **Spectator** on the login page, or share `https://<your-site>/#watch`, which opens it straight away. It shows everything a captain sees (auction, players, teams, standings, schedule, qualifier graph) and nothing can be changed.

## Undo / redo (admin)

Every admin change (bids, sales, assigning or deleting players, imports, results, schedule moves, swaps, resets) can be taken back with **↶ Undo** in the header, which is on every screen and shows what it will undo; **↷ Redo** puts it back. The last 50 changes are kept while the server is running (the list is cleared if the server restarts or sleeps). Logins and the admin password are never rolled back.

## Tournament

A **Tournament** tab (visible to everyone, editable only by the admin) covers the whole league:
- **Standings:** live table with played, won, lost, sets won/lost, set difference and points. Scoring: 2 points per match won, +1 per set won, -1 per set lost (editable). Ties: matches won, set difference, sets won.
- **Fixtures & results:** one-click single round robin (28 matches, 7 rounds for 8 teams); the admin enters each match as sets won (first to 2 by default).
- **Qualifier graph:** top 4 qualify, IPL style: Qualifier 1 (1st v 2nd), Eliminator (3rd v 4th), Qualifier 2 (loser of Q1 v winner of Eliminator), Final. Drawn as a graph that fills in as results are entered; the champion is shown when the Final is done.
- **Schedule:** the admin sets a date, time and court for any match (league or playoff), or auto-fills the whole league (first match time, minutes between matches, matches per day), optionally continuing into the four playoff matches. The admin can also move matches: nudge one by 30 minutes or a day, delay (or bring forward) a match and everything after it, or swap two matches (in Fixtures or Schedule): they trade their time slots and **match numbers renumber automatically** (numbers follow the play order, nothing is stored). If a day finishes early, **Pull matches forward** moves the next unplayed league matches into the spare time at the end of that day (up to a chosen end time) and starts the next day at its usual time again. Everyone sees the schedule grouped by day, plus a "to be scheduled" list.
- **Format:** the rules above, written out from the current settings. Logic lives in `tournament.py`, tests in `test_tournament.py`.

## Run it

Requirements: Python 3.10+, Node 18+.

```bash
pip install fastapi uvicorn openpyxl
cd web && npm install && npm run build && cd ..
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000. For other devices on the same Wi-Fi, use `http://<your-pc-ip>:8000`.

During frontend development, run `npm run dev` inside `web` (it proxies `/api` to port 8000).

## Adding the players

Download the registration Google Sheet as Excel (.xlsx) or CSV, then either upload it in **Admin → Import players** (Excel works directly: the raw form-responses sheet is picked automatically, headings, duplicates and private columns are skipped, batches are tidied, and re-uploading later only adds new players), or:

- save it as `players.csv` in the project root before the first start (loaded automatically when there are no players), or
- upload it in **Admin → Import players**.

The first column with "name" in its header becomes the player name. Email, phone, timestamp and similar columns are hidden; everything else is shown on the player card. `players.csv` and `state.json` are git-ignored because they hold personal data and passwords.

## Logins

The login page lists all 8 teams: a captain taps their team and goes straight to their view-only team screen (no password). The admin signs in with a username and password, and can change the admin password from the Admin tab.

## Project layout

```
main.py          FastAPI app: auth, auction rules, live event stream, JSON persistence
test_main.py     Smoke test of the auction flow (python test_main.py)
test_edges.py    Edge-case tests: permissions, purses, increments, imports (python test_edges.py)
LICENSE          All rights reserved - Ishan Sinha
web/src/App.jsx  React UI (login, auction stage, players, teams, admin)
web/src/style.css
```

State lives in `state.json`; delete it to start a completely fresh auction.

## Deploy (Render + Supabase, free)

1. **Supabase:** create a project, open SQL Editor, run `supabase.sql`. Copy the project URL and the **service_role** secret key (Project Settings -> API). Keep the secret key private; never commit it.
2. **Render:** New -> Blueprint (or Web Service) from this GitHub repo. It uses `render.yaml` (`pip install -r requirements.txt`, then `uvicorn`). Set the environment variables `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` and `ADMIN_PASSWORD` (the admin password; do not leave the default).
3. The built frontend (`web/dist`) is committed, so Render needs no Node build. After changing the frontend, run `npm run build` in `web` and commit `web/dist`.

With `SUPABASE_URL` set, the auction state is saved in Supabase and survives restarts; without it the app uses the local `state.json`. Render's free service sleeps after ~15 minutes idle (first load can take about a minute), so open it a few minutes before the auction.

### If data disappears after the site sleeps
Open `https://<your-site>/api/health`. It shows where data is saved (`supabase` or `file`) and the last save error. The app now refuses to start if Supabase can be read but not written (almost always the **anon/publishable** key was used instead of the **service_role/secret** key in `SUPABASE_SERVICE_KEY`), or if it runs on Render without Supabase configured. The admin also sees a red bar whenever saving fails.

## Credits & license

Designed and built by **Ishan Sinha** (Batch 23-27) for the Symbiosis Volleyball League.

Copyright (c) Ishan Sinha. All rights reserved. This project may not be copied, modified, redistributed or presented as someone else's work without written permission - see [LICENSE](LICENSE). A credit footer is shown on every page of the app and must not be removed.

## Player photos

Photos come from the Drive links in the registration sheet. For them to show, keep Google Drive sharing set to **Anyone with the link (Viewer)** on both the sheet and the form's photo upload folder (named like "... (File responses)"). Otherwise players show their initials.
