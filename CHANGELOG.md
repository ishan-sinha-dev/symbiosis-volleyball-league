# Changelog

## v1.0 - Symbiosis Volleyball League player auction
Designed and built by Ishan Sinha (Batch 23-27).

**Auction**
- Live auction stage for every screen (server-sent events): player on the block, price in words (lakhs/thousands), leading team, SOLD/UNSOLD celebration with confetti.
- Admin runs everything: bids per team, SOLD / UNSOLD, undo bid, back to pool, direct "sell for any amount", assign unsold players to a team, release a sold player (refund).
- Tiered bid increments (20k / 35k / 50k), base price, purses (Rs 20 Lakh) and optional squad limit, all editable. Purse limits enforced on the server.
- Captains are view-only: one-tap team entry from the login page (no password); admin has a password login.

**Players**
- Import from Excel (.xlsx), CSV, or straight from a shared Google Sheet link. Picks the raw form-responses sheet, skips section headings and duplicates, tidies batch/experience, never stores email/phone/PRN.
- Re-importing only adds new registrations. Delete any player, or remove all players (sales undone, purses refunded).
- Player photos from the Drive links (needs Drive sharing "Anyone with the link"; falls back to initials).

**Look and feel**
- Dark theme, Geist Mono font, league logo, team logos (admin upload + shipped defaults), team colours, per-team squads and spend on the main screen.
- Mobile menu, no horizontal scroll, success/error toasts, empty states, 404 page, favicon, page titles, meta description.
- In-app confirm/prompt dialogs (native ones can be blocked).

**Quality and ownership**
- Edge-case test suite (`python test_edges.py`, ~100 checks) plus smoke test.
- Input validation (bad numbers, corrupt uploads), captains rejected on every admin action.
- Credit footer, LICENSE (all rights reserved), CODEOWNERS, signed commits and signed tag.

## Tournament module
- Standings table, round-robin fixtures and results, IPL-style qualifier graph (top 4) and a format page. Points: 2 per match win, +1 per set won, -1 per set lost (editable).

## Since v1.0
- Tournament: standings, round-robin fixtures, IPL-style qualifier graph, format page, schedule with auto-fill, moves, swaps (match numbers renumber themselves) and pull-forward.
- Admin: undo / redo for every change, delete or remove all players, clear the live log, team logos, scoring and set-format rules.
- Access: one-tap team entry, spectator page (`/#watch`), teams shown as a downward triangle on the login page.
- Auction page: live highest bid for male and female players.
- Players: import from Excel, CSV or a shared Google Sheet link with automatic clean-up; Drive photos.
- Deployment: Render + Supabase with startup checks, `/api/health`, and a storage warning for the admin.
