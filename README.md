<div align="center">

<img src="web/public/logo.webp" alt="Symbiosis Volleyball League logo" width="120" />

# Symbiosis Volleyball League

**A live player auction and tournament manager, run from one screen and watched by everyone in real time.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white)
![Live updates](https://img.shields.io/badge/Live_updates-Server--Sent_Events-FF6F00)
![Neon](https://img.shields.io/badge/Data-Neon_Postgres-00E599?logo=postgresql&logoColor=white)
![Frontend](https://img.shields.io/badge/Frontend-Vercel-000000?logo=vercel&logoColor=white)
![Backend](https://img.shields.io/badge/Backend-Render-46E3B7?logo=render&logoColor=black)

[LIVE](https://symbiosis-volleyball-league.vercel.app) · [Report Bug](https://github.com/ishan-sinha-dev/symbiosis-volleyball-league/issues)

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
| Live auction | Bids recorded by the admin and shown on every device at once, with a full-screen Sold / Unsold celebration |
| Tiered bid steps | +₹20,000 below ₹1 Lakh, +₹35,000 up to ₹3 Lakh, +₹50,000 above; all editable |
| Jump bids | Take the bid straight to any amount the normal steps would reach |
| Purses and squad limits | Every team starts with ₹20 Lakh; a bid can never exceed the purse left |
| Bid history | Every bid on every player, with the winning bid marked |
| End auction | The admin ends the auction from the Auction page; the date and time are shown and bidding and selling stop |
| Call a player | The auctioneer picks any player to put on the block, or draws one at random |
| Unsold twice | A player who goes unsold twice stays unsold and never returns to the block |
| Locked purses | Once the auction has ended, purses cannot be changed until it is reopened |
| Standings | Live points table with editable scoring and tie-breakers |
| Fixtures | One-click single round robin (28 matches in 7 rounds for 8 teams) |
| Playoffs | IPL style, two semi-finals and a Final, or a straight Final, drawn as a live qualifier graph |
| Live set scoring | Point-by-point scoring with pause, reopen set and typed set scores |
| Byes | A win without playing: match points only, no set points |
| Player of the Match | Picked per match, with an automatic leaderboard |
| Scheduling | Auto-fill dates and times; move, swap, push and pull matches between days |
| Locked results | Saved matches are locked until the admin unlocks them |
| End tournament | The admin ends the tournament from the Admin page; the date and time are shown and results, scores and the schedule become final |
| Undo / redo | The last 50 admin changes can be taken back or restored |
| Player import | Excel, CSV or a shared Google Sheet link; private columns are never stored |
| Roles | Admin (full control), team captain and spectator (view only) |
| Event management | Create, rename or delete an event; add, remove or clear teams |
| Phone friendly | Every screen fits a phone without sideways scrolling |
| Health endpoint | `GET /api/health` reports where data is saved (`neon` or a local file) and whether saving works |

Each feature is described in detail in the [User guide](#user-guide).

## Tech Stack

**Frontend**

- React 19, built with Vite 7
- Custom CSS (no UI framework), Geist Sans and Geist Mono, Lucide line icons
- Live view over Server-Sent Events, with automatic reconnect

**Backend**

- Python 3.12, FastAPI, Uvicorn
- Tournament logic as pure functions in `backend/tournament.py`
- `openpyxl` for Excel imports

**Data**

- Neon (serverless Postgres), reached with the `pg8000` driver

**Infrastructure**

- Frontend: Vercel
- Backend: Render

## Architecture

```
Visitor's browser ──► Vercel   (the web page: always on, opens instantly)
        │
        └──────────► Render    (the server: auction + tournament logic, live feed)
                         │
                         └───► Neon      (the saved data)
```

- **Vercel** serves only the web page. While the free Render server wakes up, the page shows a bouncing volleyball instead of a blank screen.
- **Render** runs the server. It can also serve the page itself, so a separate page host is optional.
- **Neon** keeps all data in one Postgres table, so nothing is lost when Render sleeps or restarts. The server creates the table by itself. `DATABASE_URL` holds the Neon connection string.
- **Speed.** After a bid or a sale, every screen is updated first and the save to the database follows in the background. Uploaded team logos are sent as addresses the browser caches, not inside every update.

## Project Structure

```
symbiosis-volleyball-league/
├── backend/
│   ├── main.py           # FastAPI app: logins, auction rules, import, live feed, undo, bid history, storage
│   └── tournament.py     # Round-robin fixtures, standings, playoffs, schedule, swaps (pure functions)
├── database/
│   └── neon.sql          # The table (the server makes it automatically; here for reference)
├── test/                 # Automated tests
├── web/
│   ├── public/           # League logo and default team logos
│   ├── dist/             # Built frontend (committed so Render needs no Node build)
│   └── src/
│       ├── App.jsx       # React UI: login, auction, players, teams, tournament, admin
│       ├── Boot.jsx      # Start-up check and the bouncing-volleyball loaders
│       ├── main.jsx      # Entry point
│       └── style.css     # Styling
├── .github/CODEOWNERS    # Who must approve changes to the license and this file
├── requirements.txt      # Python dependencies
├── render.yaml           # Render service definition
├── CHANGELOG.md          # What was built, in order
└── LICENSE               # All rights reserved
```

## API Reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/event-list` | None | List the events shown on the first screen |
| POST | `/api/event/new` | Admin user ID + password | Start a new, empty event |
| POST | `/api/event/delete` | Token + admin password | Delete an event for good |
| GET | `/api/teams` | None | List the teams for the login page |
| POST | `/api/login` | Username + password | Admin login; returns a token |
| POST | `/api/enter` | None | Captain or spectator entry; returns a view-only token |
| GET | `/api/events` | Token | Live feed of the event's state (Server-Sent Events) |
| POST | `/api/act` | Token | Every action (bid, sell, import, result, schedule, undo ...), chosen by its `type` |
| GET | `/api/bids/{pid}` | Token | Full bid history of one player |
| GET | `/api/logo/{event}/{team_id}` | None | An uploaded team logo as an image the browser can cache |
| GET | `/api/health` | None | Where data is saved, whether saving works, and the accepted `cors` list |

## Security

| Concern | Solution |
|---|---|
| Permissions | Every action is checked on the server, so view-only roles cannot change anything even by sending requests by hand |
| Sessions | Admin logins get a random 128-bit token issued by the server |
| Admin password | Set through the `ADMIN_PASSWORD` environment variable, never committed, never sent to any screen, and not changeable from the app |
| Database access | The Neon connection string stays on the server and never reaches the browser |
| Personal data | Email, phone, PRN and similar columns are dropped on import and never stored |
| Cross-origin requests | Only the page hosts listed in `CORS_ORIGINS` may call the server |
| Sheet import | Only the sheet id is taken from a Google Sheets link; arbitrary URLs are never fetched |
| Uploads | Team logos must be images within a size limit |
| Data safety | On Render the server refuses to start without a database it can write to, so data is never silently lost |
| Destructive actions | Deleting an event needs the admin password again, and the last event cannot be deleted |

## User guide

### Events

The first screen lists the events (for example SVL 26 and SVL 27). Each event is a complete, separate league: its own players, bids, purses, teams, fixtures, results, schedule, Player of the Match and undo history. Pick one to continue to its login.

- **Ongoing and ended events.** The newest event whose tournament has not ended has a gold border and an "Ongoing" tag with a live dot, so everybody knows where to click. An event whose tournament has ended shows "Ended" with the date. If every event has ended, none is marked Ongoing.
- **New event (admin).** On the first screen, fill in three boxes: the event name (for example `SVL 27`), the admin user ID and the admin password. The user ID and password are the same admin login used everywhere else. The new event starts empty: no players, bids, results or schedule, and full purses. You can keep the same teams, captains and logos, or start with no teams and add them under Admin → Teams.
- **Existing data.** Everything already saved belongs to the first event, so nothing is lost; older logins and spectator links keep working.
- **Spectator links.** `https://<your-site>/#watch` opens the first event and `https://<your-site>/#watch/svl27` opens another (the id is the event name in lower case without spaces).
- **Isolation.** Live updates, undo and saving never mix events.
- **Rename or delete.** The admin can rename an event or delete it for good from the Admin tab (see [Admin tools](#admin-tools)).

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
- **Selling.** Tap a team to bid, then **Sold** or **Unsold**. Alternatively, **Sell directly** gives a player to a team for any agreed amount. The admin can undo the last bid or send the player back to the pool. Putting a player on the block from the Players tab jumps straight to the Auction tab.
- **Calling a player.** While nobody is on the block, the auctioneer can **Draw random player** or use **Call player**: type part of a name, position or other detail, choose the player and call them straight to the block. Players already sold or unsold twice are not offered.
- **Unsold list.** The admin can assign any unsold player to a team later, or send them back to the pool.
- **Unsold twice.** A player who goes unsold a second time is marked "Unsold twice" and stays in the unsold list for good: they are skipped by the random draw, cannot be called or put on the block, and are left out when unsold players are sent back to the pool. The admin can still assign them directly to a team. Returning a player to the pool without a decision does not count.
- **Highest bid, male and female.** Two live cards show the most expensive male and female player so far. When the player on the block passes the record, the card switches to the live bid (with a Live tag) and changes with every bid. Gender comes from the sheet's Gender column.
- **Bid history.** The stage lists every bid on the player as it happens (team, amount, newest first). After the player is sold or goes unsold, their card in the Players tab has a **Bid history** button that opens the full list for everyone, with the winning bid marked. Up to 100 bids per player are kept; undo removes a bid from the list; a reset or removing the player clears it.
- **Ending the auction.** While nobody is on the block, the admin presses **End auction** on the Auction page and confirms.
  - Everyone then sees "The auction has ended" with the date and time it was closed, and a **Go to Tournament** button.
  - The server refuses bidding, drawing, calling, selling, assigning and releasing. Purses, squads, highest bids and the log stay visible.
  - **Purses are locked, for the admin too.** A purse cannot be edited, and a sold player cannot be deleted (that would refund the price), until the auction is reopened.
  - The admin can still manage players, teams and the tournament, and can press **Reopen auction** on the same page. Ending the auction can also be undone.
- **Celebration.** A full-screen Sold / Unsold overlay with confetti on every connected device.
- **Team boxes.** Each team's captain, purse left, amount spent and every player bought with the price paid.
- **Live log.** A running list of what happened. The admin can clear it.

### Players

- **Import** from an Excel workbook, a CSV, or a shared Google Sheet link (see [Importing players](#importing-players)).
- **Players tab.** Searchable cards filtered by pool / sold / unsold, with every sheet column shown except private ones.
- **Photos** from the Drive links in the sheet, with initials as a fallback (see [Player photos](#player-photos)).
- **Admin tools.** Delete any player (a sale is refunded), remove all players, or add one player. After the auction has ended, sold players cannot be deleted until it is reopened.

### Importing players

Download the registration Google Sheet as Excel (`.xlsx`) or CSV, then use **Admin → Import players**. Three sources are supported:

1. **Google Sheet link.** Paste the link and press Import. The sheet must be shared as "Anyone with the link".
2. **Excel or CSV file.** Upload it. For a workbook, the raw form-responses sheet is picked automatically.
3. **CSV text.** Paste it directly.

The importer cleans the data as it goes:

- Section headings and duplicates are skipped, and batches and experience are tidied.
- Private columns (email, phone, PRN, photo link text) are never stored.
- Players already in the auction are never added twice, so you can import again at any time to pick up late registrations.
- For a CSV, the first column with "name" in its header is used as the player name.

#### Player photos

Photos come from the Drive links in the registration sheet. Keep Google Drive sharing set to **Anyone with the link (Viewer)** on both the sheet and the form's photo upload folder (named like "... (File responses)"). Otherwise players show their initials.

### Tournament

The **Tournament** tab is visible to everyone and editable only by the admin.

#### Standings and fixtures

- **Standings.** A live table with played, won, lost, sets won and lost, set difference and points. Default scoring is **2 points per match won, +1 per set won, −1 per set lost** (editable). Ties are broken by matches won, then set difference, then sets won. On a phone the sets won and sets lost columns are hidden so the difference and points stay on screen.
- **Fixtures and results.** One click creates a single round robin, in which every team plays every other team once (28 matches in 7 rounds for 8 teams). The admin enters each match as sets won. League matches are best of 3, sets to 15. Knockout matches that have a date also appear here under their day (for example 11 Oct).
- **Format view.** The current rules written out from the settings.

#### Playoffs

- **Qualifier graph.** The top 4 qualify, IPL style: Qualifier 1 (1st v 2nd), Eliminator (3rd v 4th), Qualifier 2 (loser of Qualifier 1 v winner of the Eliminator), then the Final. Knockout sets are to 25: Qualifier 1, Qualifier 2 and the Final are best of 5, and the Eliminator is best of 3. The graph names the champion.
- **Follows the points table live.** While the league is running, the slots show the current top teams (marked "current table") and change after every league match. They lock in when the last league match is entered, and knockout results can only be entered from then on.
- **Playoff format is the admin's choice** (Tournament → Format): IPL style (top 4), two semi-finals and a Final (top 4), or a straight Final (top 2). With fewer than 4 teams it is always a straight Final. Changing the format clears playoff results already entered. Set lengths and scoring are editable too.
- **Consistency.** If a result change alters who qualifies, the dependent knockout results are cleared, so the graph never shows an impossible result.

#### Scoring a match

- **Live set scoring.** On any match card (Fixtures & results, including dated knockouts) the admin presses **Start live scoring**, then **+1** for each point and **End set** when a set is over. Everyone sees a **Live** tag with a pulsing dot, the points of the set in play, the finished sets and the sets won so far, updating at once. When a team has won enough sets, the result is saved automatically with every set score kept on the card.
  - **Reopen set** takes back a set closed by mistake, and **Stop** discards the live scoring.
  - Typing a result by hand still works and replaces live scoring.
  - Point-by-point scores are kept in memory only. They are not written to the database or the undo list; the finished result is.
- **Pause.** A match being scored live has a **Pause** button (break, rain, injury). Everyone sees **Paused** instead of Live, and the scoring buttons are frozen until the admin presses **Resume**. Stop still works while paused.
- **Typed scores.** During live scoring, the points of the set in play are boxes the admin can type into (press Enter or tap away) as well as using +1 / −. For a match that was not scored live, or one that has ended and needs correcting, **Enter set scores** on the match card takes the points of every set (for example 15–12, 10–15, 15–9). Sets won and the result are worked out, saved (replacing an earlier result) and shown on the card. The set scores must add up to a finished match.
- **Saved matches are locked.** Once a match has its result saved, its card (in Fixtures & results and the Schedule, league and knockout) shows "Saved and locked". The admin presses **Unlock to edit** to reveal the result, set score, Player of the Match, swap and date controls. The card locks again after a change is saved, or with **Lock again**. This protects finished matches from accidental changes; every change can still be undone with Undo.
- **Bye.** On a league match, the admin presses the name of the team that gets a bye (inside the match's controls, behind the lock once saved).
  - That team is given the win without playing. It earns the match-win points only (2 by default) and **no set points**.
  - The other team gets a loss with no set penalty but **−5 points** (the "Losing to a bye" setting under Tournament → Format, editable).
  - The card shows **W** and **–** with "Bye · won without playing".
  - Entering a result by hand, clearing the result, or choosing the other team replaces it. Byes are not available for knockouts.

#### Player of the Match

- **Award.** The admin picks the player from a dropdown of the two teams in that match (captain plus every player bought), on any league or knockout match. It saves as soon as it is chosen and shows for everyone on the match card, in the schedule and on the qualifier graph.
- **Leaderboard.** A **Player of the match** view in the Tournament tab ranks players by awards (ties share a place) with their team and the matches they won it in. It builds itself from the names the admin picks. On a phone it shows the rank, player and number of awards.

#### Schedule

Every match has a date and time, grouped by day for everyone.

- **Auto-fill.** First match time, minutes per match and matches per day for the league, plus an optional separate day and gaps for the knockouts.
- **Move matches.** Nudge one match, delay or bring forward a match and all later ones, or swap two matches (from Fixtures or Schedule).
- **Automatic match numbers.** Numbers follow the play order and are never stored, so a swap corrects them automatically.
- **Push unplayed to next day.** Each day heading has an admin button that moves that day's unplayed league matches to the next day, ahead of that day's own matches, which slide later to make room. Played matches and knockouts never move, and match numbers follow. If the next day is a knockout day, it asks for another. The button says how many matches move and to which day before asking to confirm.
- **Move to another day.** A second button on each day heading moves the first N matches of that day (played or not) to any other day, in the same order and spacing, in front of that day's own matches. The day they left starts at its usual time again. This also undoes an accidental push: move the same number of matches back to the original day.
- **Pull matches forward.** If a day finishes early, the next unplayed league matches move into the spare time at the end of that day (up to a chosen end time), and the next day starts at its usual time again. Knockouts and played matches never move.

### Admin tools

- **Undo / redo.** **Undo** in the header (on every screen) takes back the last admin change and shows what it will undo; **Redo** puts it back. It covers bids, sales, assigning or deleting players, imports, results, schedule moves, swaps, clearing the log, resets, ending or reopening the auction or the tournament, and removing all teams. Renaming and deleting an event are not undoable. The last 50 changes are kept while the server is running; the list is cleared if the server restarts or sleeps. Logins and the admin password are never rolled back.
- **Admin password.** It cannot be changed from the app by anyone, the admin included, and it is never shown on any screen.
- **Teams.** Each team is one row with its name, captain and purse, each with its own edit button, plus a logo button (**Upload logo**, or **Change logo** when the team already has one), **Remove logo** for a logo you uploaded, and **Remove team**; on a phone the row stacks. Add a team with its captain, or remove one (its players return to the pool). Purses cannot be edited once the auction has ended. Default logos for four teams ship in `web/public/teams/`. Adding or removing a team needs the tournament to be reset first, because fixtures are built from the team list. The login page adapts automatically.
- **Rules.** Edit bid steps, base price, squad limit, tournament scoring and set formats.
- **Clear log.** Empties the live log only; sales, purses and results are untouched.
- **Reset.** Reset the auction or reset the tournament, each behind a confirmation. Resetting the auction returns every player to the pool, restores the purses, reopens an ended auction and clears the unsold-twice marks.
- **End tournament.** In the Admin tab, **End tournament** closes the tournament after a confirmation that says how many league matches are unplayed and whether a champion has been decided. The confirmation has a date and time box, set to now; change it to the day the tournament really finished if you are closing it afterwards. A future date is refused. Everyone then sees "The tournament has ended" with the date and time on the Tournament tab. Results, set scores, Player of the Match, the schedule, the format and the fixtures can no longer be changed, and a match being scored live must be finished or stopped first. **Reopen tournament** in the same place makes it editable again, and ending it can be undone.
- **Import and Players panels.** Import players offers the three sources side by side on a laptop and stacked on a phone. Adding a single player and moving unsold players back to the pool are in the Players panel beneath it.
- **Remove all teams.** Clears the team list in one step: every bought player returns to the pool and the captains' logins stop working. It needs the tournament to be reset first and no player on the block, and it can be undone.
- **Rename event.** Changes only the name shown; logins and spectator links keep working.
- **Delete event.** Removes the event for good (players, bids, purses, results and schedule) after the admin password is entered again. Everybody watching it returns to the first screen. The last remaining event cannot be deleted, and this cannot be undone.
- **Storage warning.** A red bar appears for the admin if saving to the database fails.

### Loading screens

A bouncing volleyball shows wherever the app waits: at start-up while a sleeping server wakes, while connecting after login, while the team list loads, while signing in, as a small "Working…" pill for any slow action, and as "Reconnecting…" if the live connection drops (it reconnects automatically).

## License

All rights reserved. Built by **Ishan Sinha** (Batch 23-27) for the Symbiosis Volleyball League.

This project may not be copied, modified, redistributed or presented as someone else's work without written permission; see [LICENSE](LICENSE). A credit footer is shown on every page of the app and must not be removed.
