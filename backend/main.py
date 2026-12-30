"""Symbiosis Volleyball League auction. (c) Ishan Sinha, Batch 23-27. All rights reserved."""
import asyncio, base64, collections.abc, contextvars, copy, csv, hashlib, io, json, os, re, secrets, threading, time
import tournament as tn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # project root: saved data and web/ live there, this file is in backend/
FILE = os.path.join(ROOT, "state.json")
SB_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")  # set SUPABASE_URL + SUPABASE_SERVICE_KEY to keep the auction in Supabase instead of state.json
SB_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
DB_URL = os.environ.get("DATABASE_URL", "").strip()  # a Postgres connection string (Neon): when set, the auction is kept there and Supabase is not used
TEAMS = [("Black Huskers", "Jesline Pinto"), ("SETPOINT", "Karmanya Singh"), ("Sets on the Beach", "Harshit Gajjar"),
         ("Spike Syndicates", "Sanika Tambe"), ("Symbi Spikers", "Sai Tawade"), ("V Pookie", "Naveen Ladha"),
         ("Volley Rogers", "Vishakha"), ("Aces", "Ishan Sinha")]
slug = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
PURSE = 2_000_000
HIDDEN = re.compile(r"email|phone|mobile|contact|timestamp|whatsapp|consent", re.I)


def fresh():
    return {"admin": os.environ.get("ADMIN_PASSWORD", "admin123"), "tournament": tn.new(), "bids": {}, "tokens": {}, "players": [], "current": None, "log": [],
            # tiers: [bid below this, increment]; None = no limit
            "settings": {"base": 20000, "maxSquad": 0, "tiers": [[100000, 20000], [300000, 35000], [None, 50000]]},
            "teams": [{"id": slug(n), "name": n, "captain": c, "purse": PURSE} for n, c in TEAMS]}


def _remote(): return bool(DB_URL or SB_URL)       # saved in a database (Neon or Supabase) rather than a local file
def _kind(): return "neon" if DB_URL else "supabase" if SB_URL else "file"


_PG, _PG_LOCK = None, threading.Lock()
_PG_TABLE = "create table if not exists auction_state (id int primary key, data jsonb not null, updated_at timestamptz not null default now())"


def _pg_connect():
    """Open the Postgres connection from DATABASE_URL (postgresql://user:password@host/dbname?sslmode=require)."""
    import ssl, urllib.parse, pg8000.native
    u = urllib.parse.urlsplit(DB_URL)
    opts = dict(urllib.parse.parse_qsl(u.query))
    return pg8000.native.Connection(user=urllib.parse.unquote(u.username or ""), password=urllib.parse.unquote(u.password or ""), host=u.hostname, port=u.port or 5432,
                                    database=urllib.parse.unquote(u.path.lstrip("/")) or "postgres", timeout=15,
                                    ssl_context=None if opts.get("sslmode") == "disable" else ssl.create_default_context())


_pg_connect_real = _pg_connect  # kept so a test can check the address parsing after replacing _pg_connect


def _pg(sql, **params):
    """Run one statement on Neon. The connection is kept open and reopened once if it has gone away (Neon closes idle ones)."""
    global _PG
    with _PG_LOCK:
        for attempt in (1, 2):
            try:
                if _PG is None:
                    _PG = _pg_connect()
                    _PG.run(_PG_TABLE)  # the table makes itself, so there is no SQL to run by hand
                return _PG.run(sql, **params)
            except Exception:
                try:
                    if _PG is not None:
                        _PG.close()
                except Exception:
                    pass
                _PG = None
                if attempt == 2:
                    raise


def _db_get(row):  # -> the saved data of one row, or None
    if DB_URL:
        rows = _pg("select data from auction_state where id = :id", id=row)
        return rows[0][0] if rows else None
    rows = _sb("GET", f"?id=eq.{row}&select=data")
    return rows[0]["data"] if rows else None


def _db_put(row, data):
    if DB_URL:
        _pg("insert into auction_state (id, data, updated_at) values (:id, cast(:data as jsonb), now()) "
            "on conflict (id) do update set data = excluded.data, updated_at = now()", id=row, data=json.dumps(data))
    else:
        _sb("POST", "?on_conflict=id", [{"id": row, "data": data}], prefer="resolution=merge-duplicates")


def _db_del(row):
    if DB_URL:
        _pg("delete from auction_state where id = :id", id=row)
    else:
        _sb("DELETE", f"?id=eq.{row}")


def _adopt_supabase():
    """Moving from Supabase to Neon: on the first start with both configured and Neon still empty, every saved row is copied across once."""
    if not (DB_URL and SB_URL) or _pg("select 1 from auction_state limit 1"):
        return 0
    rows = _sb("GET", "?select=id,data&order=id")
    for r in rows:
        _db_put(r["id"], r["data"])
    print(f"Copied {len(rows)} saved rows from Supabase to Neon")
    return len(rows)


def _sb(method, query="", body=None, prefer=None):
    import urllib.request
    req = urllib.request.Request(f"{SB_URL}/rest/v1/auction_state{query}", method=method, data=body and json.dumps(body).encode(),
                                 headers={"apikey": SB_KEY, "Authorization": f"Bearer {SB_KEY}", "Content-Type": "application/json", **({"Prefer": prefer} if prefer else {})})
    import urllib.error
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:  # show Supabase's own explanation (missing table, wrong key, ...)
        raise RuntimeError(f"Supabase HTTP {e.code} for {req.full_url}: {e.read().decode(errors='replace')[:300]}") from None
    return json.loads(raw) if raw else None


# ---- events (SVL 26, SVL 27, ...): each one is a complete, separate auction + tournament saved in its own row (Supabase) or file ----
CTX = contextvars.ContextVar("event", default=None)  # the event the current request is about (tokens carry it)
META = []    # [{"id", "name", "row"}] in creation order; row 1 is the original single-event state, so nothing saved earlier is lost
EVENTS = {}  # event id -> state


def _cur_id(): return CTX.get() or META[0]["id"]


def _file(row):  # row 1 -> state.json, others -> state.<row>.json
    root, ext = os.path.splitext(FILE)
    return FILE if row == 1 else f"{root}.{row}{ext}"


def load(row=1):
    if _remote():  # a failure here must stop startup: starting from a blank state would overwrite the real auction on the next save
        return _db_get(row)
    return json.load(open(_file(row))) if os.path.exists(_file(row)) else None


def _meta_file(): return os.path.join(os.path.dirname(FILE), "events.json")


def load_meta():  # the event list lives in row 0 / events.json
    if _remote():
        d = _db_get(0)
        return d["events"] if d else None
    return json.load(open(_meta_file())) if os.path.exists(_meta_file()) else None


SAVE_ERROR = ""  # last database save problem; shown to the admin and at /api/health so data loss is never silent


def _real():  # the plain state dict (S itself is a view onto the current event)
    return S.real() if isinstance(S, _Cur) else S


def _row():
    return next((m["row"] for m in META if m["id"] == _cur_id()), 1) if isinstance(S, _Cur) else 1


# Supabase writes go through one background writer, so a bid or a sale never waits for the database:
# the screens update first and the save follows a moment later. Only the newest state of each row is written.
_PENDING = {}                      # row -> copy of the newest state still to be written
_SAVING = threading.Condition()
_BUSY = False
_WRITER = None


def _writer():
    global SAVE_ERROR, _BUSY
    while True:
        with _SAVING:
            while not _PENDING:
                _SAVING.wait()
            row = next(iter(_PENDING))
            data = _PENDING.pop(row)
            _BUSY = True
        try:
            _db_put(row, data)
            err = ""
        except Exception as e:  # keep the live auction running from memory; the next action retries the save
            err = str(e)[:300]
            print("Save failed:", e)
        with _SAVING:
            changed, SAVE_ERROR, _BUSY = err != SAVE_ERROR, err, False
            _SAVING.notify_all()
        if changed:
            _storage_changed()


def _storage_changed():  # replaced further down, once the live feed exists: tells the admins that saving broke or works again
    pass


def flush(timeout=20):
    """Wait until everything queued has been written (or has failed)."""
    with _SAVING:
        _SAVING.wait_for(lambda: not _PENDING and not _BUSY, timeout)


def _write(row, data, path, wait=True):
    global _WRITER
    if _remote():
        with _SAVING:
            _PENDING[row] = copy.deepcopy(data)  # a copy, so later changes cannot alter what is being written
            if _WRITER is None or not _WRITER.is_alive():
                _WRITER = threading.Thread(target=_writer, daemon=True)
                _WRITER.start()
            _SAVING.notify_all()
        if wait:
            flush()
    else:
        json.dump(data, open(path, "w"))


def save(wait=True):
    _write(_row(), _real(), _file(_row()), wait)


def _erase(row, path):  # remove a deleted event's saved data for good
    if _remote():
        flush()  # nothing queued for that row may be written after it is gone
        with _SAVING:
            _PENDING.pop(row, None)
        _db_del(row)
    elif os.path.exists(path):
        os.remove(path)


def save_meta():
    _write(0, {"events": META} if _remote() else META, _meta_file())


def check_storage():
    """Refuse to start on a setup that would silently lose data."""
    if _remote():
        try:  # reads can succeed with the wrong Supabase key (row-level security just hides everything); only a write proves saving works
            _db_put(1, _real())
        except Exception as e:
            if DB_URL:
                raise RuntimeError(f"Neon can be reached but NOT written: {e}. Check that DATABASE_URL is the full connection string from the Neon dashboard.") from None
            raise RuntimeError(f"Supabase can be read but NOT written: {e}. Use the service_role (secret) key in SUPABASE_SERVICE_KEY, not the anon/publishable key.") from None
    elif os.environ.get("RENDER"):
        seen = {k: ("empty" if not v.strip() else f"set, {len(v)} chars") for k, v in os.environ.items() if "SUPA" in k.upper() or "SERVICE_KEY" in k.upper() or "DATABASE" in k.upper()}
        raise RuntimeError("Running on Render without a database: data would be lost on every restart. "
                           f"Variables Render passed that look related (names only): {seen or 'none'}. "
                           "Add DATABASE_URL (the Neon connection string), or SUPABASE_URL and SUPABASE_SERVICE_KEY, exactly as written, no quotes or spaces, under this service's Environment tab.")


class _Cur(collections.abc.MutableMapping):
    """S: the state of the event the current request is about, so all the auction code below works on one event without knowing about the others."""
    def real(self): return EVENTS[_cur_id()]
    def __getitem__(self, k): return self.real()[k]
    def __setitem__(self, k, v): self.real()[k] = v
    def __delitem__(self, k): del self.real()[k]
    def __iter__(self): return iter(self.real())
    def __len__(self): return len(self.real())


_adopt_supabase()
META[:] = load_meta() or [{"id": "svl26", "name": "SVL 26", "row": 1}]
for _m in META:
    _st = load(_m["row"]) or fresh()
    _st.setdefault("tournament", tn.new())  # states saved before the tournament feature existed
    _st.setdefault("bids", {})  # player id -> [[team id, amount, time], ...] kept after the player leaves the block
    tn.upgrade(_st["tournament"])
    _old = _st["settings"].pop("closeAt", None)  # the closing date of earlier versions: one that had passed means the auction is closed
    if _old and _old <= time.time():
        _st["settings"].setdefault("closedAt", _old)
    EVENTS[_m["id"]] = _st
S = _Cur()
check_storage()


def use(eid):  # select the event a public (no token) call is about; no id means the first event
    eid = eid or META[0]["id"]
    if eid not in EVENTS:
        raise HTTPException(400, "Unknown event")
    CTX.set(eid)


def inc(b):
    return next(x for lim, x in S["settings"]["tiers"] if lim is None or b < lim)


def team(i): return next((t for t in S["teams"] if t["id"] == i), None)
def player(i): return next((p for p in S["players"] if p["id"] == i), None)
def squad(t): return sum(p["team"] == t["id"] for p in S["players"])
def inr(n): return f"Rs {n:,}"
def note(m): S["log"].append({"t": time.time(), "m": m})


PRIVATE = re.compile(r"email|phone|mobile|contact|timestamp|whatsapp|consent|prn|photo|upload|passport", re.I)


def _batch(v):  # "2026-2030" / "26-30" / "(2024-28)" -> "2026-30"; a bare year stays a year
    n = re.findall(r"\d+", str(v).replace(".0", ""))
    full = lambda x: x if len(x) == 4 else "20" + x
    return f"{full(n[0])}-{n[1][-2:]}" if len(n) >= 2 else (full(n[0]) if n else "")


def import_rows(h, rows):
    """Clean a registration sheet (header + rows, from CSV or Excel) and add new players. Returns a summary message."""
    h = [str(k or "").strip() for k in h]
    ni = next((i for i, k in enumerate(h) if re.search("name", k, re.I) and not PRIVATE.search(k)), 0)
    pi = next((i for i, k in enumerate(h) if re.fullmatch(r"prn|reg(istration)? ?(no|number)?", k, re.I)), None)
    have = {p["name"].lower() for p in S["players"]}
    seen, added, dupes = set(), 0, 0
    for r in rows:
        r = [str(c).strip() if c is not None else "" for c in r] + [""] * len(h)
        name = " ".join(r[ni].split())
        if name and (name == name.lower() or name.isupper()):
            name = name.title()
        if not name or sum(bool(c) for c in r[: len(h)]) <= 1:  # blank row, or a section heading like "BATCH 23-27" / "SETTER"
            continue
        key = (r[pi] if pi is not None and r[pi] else name).lower()
        if key in seen or name.lower() in have:
            dupes += 1
            continue
        seen.add(key)
        info = {}
        for i, k in enumerate(h):
            v = r[i]
            if i == ni or not v or not k or PRIVATE.search(k) or re.fullmatch(r"column \d+", k, re.I):
                continue
            if re.search("batch", k, re.I):
                v = _batch(v)
            elif re.search("experience", k, re.I):
                v = v.split(" (")[0]
            elif re.search("position", k, re.I):
                v = v.title()
            info[k] = v
        for i, k in enumerate(h):  # unlabeled extra columns (e.g. "Column 10") hold free-text notes
            if re.fullmatch(r"column \d+", k, re.I) and r[i]:
                info["Notes"] = r[i]
        photo = next((mm.group(1) for i, k in enumerate(h) if re.search("photo|upload", k, re.I) and (mm := re.search(r"(?:id=|/d/)([\w-]{10,})", r[i]))), "")
        S["players"].append({"id": secrets.token_hex(4), "name": name, "info": info, "photo": photo, "status": "pool", "team": None, "price": 0})
        added += 1
    return f"Imported {added} players" + (f" ({dupes} duplicates skipped)" if dupes else "")


def import_csv(text):
    rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    return import_rows(rows[0], rows[1:]) if rows else "Nothing to import"


def import_xlsx(data, raw=False):
    import base64, openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(data if raw else base64.b64decode(data)), read_only=True, data_only=True)
    best = None  # the sheet whose first row has a "name" column and the most rows (the raw form responses)
    for ws in wb.worksheets:
        rows = [r for r in ws.iter_rows(values_only=True) if any(c not in (None, "") for c in r)]
        if rows and any(re.search("name", str(c or ""), re.I) for c in rows[0]) and (best is None or len(rows) > len(best)):
            best = rows
    if not best:
        fail("No sheet with a Name column found")
    return import_rows(best[0], best[1:])


def import_sheet(url):
    """Download a *shared* Google Sheet as Excel and import it. Only the sheet id is taken from the link (never fetch arbitrary URLs)."""
    import urllib.request, urllib.error
    mm = re.search(r"/spreadsheets/d/([\w-]{20,})", url or "") or fail("That doesn't look like a Google Sheets link")
    req = urllib.request.Request(f"https://docs.google.com/spreadsheets/d/{mm.group(1)}/export?format=xlsx", headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body, ctype = r.read(15_000_000), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        fail("The sheet isn't shared. Set General access to 'Anyone with the link' (Viewer)" if e.code in (401, 403, 404) else f"Google returned an error ({e.code})")
    except (urllib.error.URLError, TimeoutError):
        fail("Could not reach Google. Check the internet connection")
    if "html" in ctype:
        fail("The sheet isn't shared. Set General access to 'Anyone with the link' (Viewer)")
    return import_xlsx(body, raw=True)


DEFAULT_LOGOS = os.path.join(ROOT, "web", "dist", "teams")


def logo_of(t):  # the admin's upload wins; otherwise a default logo shipped in web/public/teams/<team id>.webp
    if t.get("logo"):  # sent as a short address, not the image itself, so a live update stays small; the address changes when the logo does
        return f"/api/logo/{_cur_id()}/{t['id']}?v={hashlib.md5(t['logo'].encode()).hexdigest()[:10]}"
    return f"/teams/{t['id']}.webp" if os.path.exists(os.path.join(DEFAULT_LOGOS, t["id"] + ".webp")) else ""


def keep_bids(cur):
    """The player is leaving the block (sold, unsold, assigned): keep who bid how much. Capped at 100 bids per player."""
    if cur and cur["hist"]:
        h = S["bids"].setdefault(cur["player"], [])
        h.extend(cur["hist"])
        del h[:-100]


def view(admin):
    cur = S["current"]
    teams = []
    for t in S["teams"]:
        d = {k: t[k] for k in ("id", "name", "captain", "purse")}
        d["logo"] = logo_of(t)
        d["squad"] = squad(t)
        teams.append(d)
    nxt = cur and (cur["bid"] + inc(cur["bid"]) if cur["team"] else S["settings"]["base"])
    return {"settings": S["settings"], "players": [{**p, "bids": len(S["bids"].get(p["id"], []))} for p in S["players"]], "log": S["log"][-30:], "teams": teams,
            "admin": S["admin"] if admin else None, "current": cur and {**cur, "next": nxt},
            "tournament": tn.view(S["tournament"], [t["id"] for t in S["teams"]]),
            "storage": {"kind": _kind(), "error": SAVE_ERROR} if admin else None,
            "undo": {"label": HIST[-1][0] if HIST else None, "redo": REDO[-1][0] if REDO else None} if admin else None,
            "logCount": len(S["log"]), "event": {"id": _cur_id(), "name": next(m["name"] for m in META if m["id"] == _cur_id())}}


clients = set()  # (asyncio.Queue, is_admin, event id)
LOOP = None      # the server's event loop, so other threads can hand it live updates


def _send(q, text):
    if LOOP and LOOP.is_running():
        LOOP.call_soon_threadsafe(q.put_nowait, text)  # wakes the live feed at once, from any thread
    else:
        q.put_nowait(text)


def push():  # only the viewers of the event that changed
    for q, adm, eid in list(clients):
        if eid == _cur_id():
            _send(q, json.dumps(view(adm)))


def _storage_changed():  # saving broke or recovered: show (or clear) the admin's warning bar without waiting for the next action
    for q, adm, eid in list(clients):
        if adm:
            tok = CTX.set(eid)
            try:
                _send(q, json.dumps(view(True)))
            finally:
                CTX.reset(tok)


def fail(m):
    raise HTTPException(400, m)


# once the admin has ended the auction, nothing in the auction itself can change (the admin can reopen it from the Auction page)
AUCTION = {"bid", "start", "sold", "unsold", "undo", "assign", "release", "repool"}
UNSOLD_LIMIT = 2  # a player who goes unsold this many times stays unsold and never returns to the block


def auction_closed():
    return bool(S["settings"].get("closedAt"))


def is_out(p): return p.get("unsold", 0) >= UNSOLD_LIMIT


def act(role, me, b):
    cur, admin, t = S["current"], role == "admin", b.get("type")
    if not admin:
        fail("View only: the admin records all bids")
    if t in AUCTION and auction_closed():
        fail("The auction has ended. Reopen it from the Auction page to continue")
    if t == "endAuction":  # the admin's button on the Auction page; the date and time are recorded and shown to everyone
        if auction_closed():
            fail("The auction has already ended")
        if cur:
            fail("A player is on the block; sell, mark unsold or return the player to the pool first")
        S["settings"]["closedAt"] = int(time.time())
        note("The auction has ended")
        return "Auction ended"
    if t == "reopenAuction":
        if not auction_closed():
            fail("The auction is not closed")
        S["settings"]["closedAt"] = None
        note("The auction was reopened")
        return "Auction reopened"
    if t == "bid":
        if not cur:
            fail("No player on the block")
        tm = team(b.get("team")) or fail("Pick a team")
        if cur["team"] == tm["id"]:
            fail("Already the highest bidder")
        amt = cur["bid"] + inc(cur["bid"]) if cur["team"] else S["settings"]["base"]
        if b.get("amount") not in (None, ""):  # a jump bid: straight to an amount, which must be one the normal bid steps would reach
            target = int(b["amount"])
            if target < amt:
                fail(f"The bid must be at least {inr(amt)}")
            if target > tm["purse"]:
                fail(f"{tm['name']} has only {inr(tm['purse'])} left")
            while amt < target:
                step = inc(amt)
                if step < 1:
                    fail("Bid steps must be above zero")
                amt += step
            if amt != target:
                fail(f"{inr(target)} is not on the bid steps. The nearest step above is {inr(amt)}")
        if amt > tm["purse"]:
            fail(f"{tm['name']} has only {inr(tm['purse'])} left")
        if S["settings"]["maxSquad"] and squad(tm) >= S["settings"]["maxSquad"]:
            fail("Squad full")
        cur["bid"], cur["team"] = amt, tm["id"]
        cur["hist"].append([tm["id"], amt, round(time.time())])
        return
    if not admin:
        fail("Admin only")
    if t == "start":
        if cur:
            fail("Finish current player first")
        pool = [p for p in S["players"] if p["status"] == "pool"]
        p = player(b["player"]) if b.get("player") else (secrets.choice(pool) if pool else None)
        if not p:
            fail("No players left in pool")
        if p["status"] == "sold":
            fail(f"{p['name']} is already sold")
        if is_out(p):
            fail(f"{p['name']} went unsold {UNSOLD_LIMIT} times and does not return to the auction")
        S["current"] = {"player": p["id"], "bid": 0, "team": None, "hist": []}
        note(f"{p['name']} is on the block")
    elif t == "undo":
        if not cur or not cur["hist"]:
            fail("Nothing to undo")
        cur["hist"].pop()
        l = cur["hist"][-1] if cur["hist"] else None
        cur["team"], cur["bid"] = (l[0], l[1]) if l else (None, 0)
    elif t == "sold":
        if not cur or not cur["team"]:
            fail("No bids yet")
        p, tm = player(cur["player"]), team(cur["team"])
        p.update(status="sold", team=tm["id"], price=cur["bid"])
        tm["purse"] -= cur["bid"]
        keep_bids(cur)
        S["current"] = None
        note(f"SOLD: {p['name']} to {tm['name']} for {inr(p['price'])}")
    elif t == "unsold":
        if not cur:
            fail("No player on the block")
        p = player(cur["player"])
        p["status"] = "unsold"
        p["unsold"] = p.get("unsold", 0) + 1  # the second time is final: the player stays in the unsold list
        keep_bids(cur)
        S["current"] = None
        note(f"UNSOLD: {p['name']}")
    elif t == "assign":  # admin hands an unsold/pool player straight to a team
        p = player(b["player"]) or fail("No player")
        tm = team(b.get("team")) or fail("Pick a team")
        price = int(b.get("price") or 0)
        if p["status"] == "sold":
            fail("Player is already sold")
        if price < 0 or price > tm["purse"]:
            fail(f"{tm['name']} has only {inr(tm['purse'])} left")
        if S["settings"]["maxSquad"] and squad(tm) >= S["settings"]["maxSquad"]:
            fail("Squad full")
        p.update(status="sold", team=tm["id"], price=price)
        tm["purse"] -= price
        if cur and cur["player"] == p["id"]:
            keep_bids(cur)
            S["current"] = None
        note(f"SOLD: {p['name']} to {tm['name']} for {inr(price)}")
    elif t == "clearLog":  # empties the live log shown on the Auction page; sales, purses and results are untouched
        S["log"] = []
        return "Live log cleared"
    elif t == "withdraw":
        S["current"] = None
    elif t == "release":
        p = player(b["player"])
        tm = p and team(p["team"])
        if not tm:
            fail("Not sold")
        tm["purse"] += p["price"]
        p.update(status="pool", team=None, price=0)
        note(f"{p['name']} released back to pool")
    elif t == "repool":  # players who went unsold twice stay where they are
        back = [p for p in S["players"] if p["status"] == "unsold" and not is_out(p)]
        if not back:
            fail("No unsold player can return to the pool")
        for p in back:
            p["status"] = "pool"
        return f"{len(back)} unsold player{'s' if len(back) != 1 else ''} moved back to the pool"
    elif t == "import":
        msg = import_sheet(b["url"]) if b.get("url") else import_xlsx(b["xlsx"]) if b.get("xlsx") else import_csv(b.get("csv", ""))
        note(msg)
        return msg
    elif t == "addPlayer":
        if not b.get("name"):
            fail("Name?")
        S["players"].append({"id": secrets.token_hex(4), "name": b["name"], "info": b.get("info", {}), "status": "pool", "team": None, "price": 0})
    elif t == "delPlayer":  # works for any player; a sold player's price is refunded, the block is cleared if needed
        p = player(b["player"]) or fail("No player")
        tm = p["team"] and team(p["team"])
        if tm and auction_closed():
            fail("The auction has ended, so purses are locked. Reopen the auction before deleting a sold player")
        if tm:
            tm["purse"] += p["price"]
        if cur and cur["player"] == p["id"]:
            S["current"] = None
        S["bids"].pop(p["id"], None)
        S["players"].remove(p)
    elif t == "clearPlayers":  # remove every player, refund all sales, empty the block
        if auction_closed() and any(p["team"] for p in S["players"]):
            fail("The auction has ended, so purses are locked. Reopen the auction before removing sold players")
        for p in S["players"]:
            tm = p["team"] and team(p["team"])
            if tm:
                tm["purse"] += p["price"]
        n = len(S["players"])
        S["players"], S["current"], S["bids"] = [], None, {}
        note(f"Removed all players ({n})")
    elif t == "team":
        tm = team(b["id"]) or fail("No team")
        for k in ("name", "captain"):
            if b.get(k):
                tm[k] = b[k]
        if b.get("purse") is not None and int(b["purse"]) != tm["purse"]:
            if auction_closed():  # the books are closed with the auction: not even the admin changes a purse afterwards
                fail("The auction has ended, so purses are locked. Reopen the auction to change a purse")
            tm["purse"] = int(b["purse"])
        if "logo" in b:  # data URL from the admin's upload (resized in the browser); "" removes it
            lg = b["logo"] or ""
            if lg and not (lg.startswith("data:image/") and len(lg) < 400_000):
                fail("Logo must be a small image")
            tm["logo"] = lg
    elif t == "renameEvent":  # only the name shown changes; the event's id stays, so logins and spectator links keep working
        name = " ".join(str(b.get("name") or "").split())[:40]
        if not slug(name):
            fail("Give the event a name")
        m = next(x for x in META if x["id"] == _cur_id())
        if any(x is not m and (x["name"].lower() == name.lower() or x["id"] == slug(name)) for x in META):
            fail("Another event already has that name")
        m["name"] = name
        save_meta()
        return f"Event renamed to {name}"
    elif t == "removeAllTeams":  # start the team list again; every bought player goes back to the pool
        if S["tournament"]["matches"]:
            fail("Reset the tournament (Tournament → Format) before removing the teams")
        if cur:
            fail("A player is on the block; sell, mark unsold or return the player to the pool first")
        if not S["teams"]:
            fail("There are no teams to remove")
        n = len(S["teams"])
        for p in S["players"]:
            if p["team"]:
                p.update(status="pool", team=None, price=0)
        S["tokens"] = {k: v for k, v in S["tokens"].items() if not v.get("id")}  # captains' logins go with their teams
        S["teams"].clear()
        note(f"All {n} teams removed")
        return f"Removed {n} teams"
    elif t in ("addTeam", "removeTeam"):  # fixtures are built from the team list, so the admin resets the tournament first
        if S["tournament"]["matches"]:
            fail("Reset the tournament (Tournament → Format) before adding or removing a team")
        if t == "addTeam":
            name, cap = " ".join(str(b.get("name") or "").split()), " ".join(str(b.get("captain") or "").split())
            if not name or not cap or not slug(name):
                fail("Team name and captain are needed")
            if team(slug(name)):
                fail("A team with that name already exists")
            S["teams"].append({"id": slug(name), "name": name, "captain": cap, "purse": int(b.get("purse") or PURSE)})
            note(f"Team added: {name} (captain {cap})")
        else:
            tm = team(b.get("id")) or fail("No team")
            if len(S["teams"]) <= 2:
                fail("Keep at least 2 teams")
            if cur and cur["team"] == tm["id"]:
                fail("This team holds the current bid; withdraw the player first")
            for p in S["players"]:  # its players go back to the pool
                if p["team"] == tm["id"]:
                    p.update(status="pool", team=None, price=0)
            S["tokens"] = {k: v for k, v in S["tokens"].items() if v.get("id") != tm["id"]}
            S["teams"].remove(tm)
            note(f"Team removed: {tm['name']}")
    elif t == "settings":
        s = S["settings"]
        if b.get("base"):
            s["base"] = int(b["base"])
        if b.get("maxSquad") is not None:
            s["maxSquad"] = int(b["maxSquad"])
        if b.get("tiers"):
            s["tiers"] = b["tiers"]
        if b.get("admin"):
            S["admin"] = b["admin"]
    elif t in ("genFixtures", "setResult", "clearResult", "tournamentSettings", "resetTournament", "setSchedule", "autoSchedule", "shiftSchedule", "swapSchedule", "pullForward", "postponeDay", "moveFirst", "setBye", "setPotm", "livePoint", "liveSetPoints", "liveEndSet", "liveUndoSet", "livePause", "liveStop", "setScores"):
        T, ids = S["tournament"], [x["id"] for x in S["teams"]]
        try:
            if t == "genFixtures":
                T["matches"], T["playoffs"] = tn.fixtures(ids), {}
                T["order"] = [x["id"] for x in T["matches"]]
                T["schedule"] = {k: v for k, v in T["schedule"].items() if k in tn.active(T, len(ids))}
                T["potm"] = {k: v for k, v in T["potm"].items() if k in tn.active(T, len(ids))}
                T["live"], T["sets"] = {}, {}  # old league dates no longer match the new fixtures
                return f"Created {len(T['matches'])} fixtures"
            if t == "resetTournament":
                T["matches"], T["playoffs"], T["schedule"], T["order"], T["potm"], T["live"], T["sets"] = [], {}, {}, [], {}, {}, {}
                return "Tournament reset"
            if t == "setPotm":
                tn.set_potm(T, b.get("match"), b.get("name"))
                return "Player of the match saved"
            if t == "setSchedule":
                tn.set_schedule(T, b.get("match"), b.get("when"), b.get("court"))
                return "Schedule saved"
            if t == "shiftSchedule":
                n = tn.shift_schedule(T, b.get("match"), b.get("minutes"), bool(b.get("cascade")))
                return f"Moved {n} match{'es' if n != 1 else ''}"
            if t == "livePoint":
                tn.live_point(T, ids, b.get("match"), b.get("side"), b.get("delta", 1))
                return
            if t == "liveSetPoints":
                tn.live_set(T, ids, b.get("match"), b.get("a"), b.get("b"))
                return
            if t == "setScores":
                tn.set_scores(T, ids, b.get("match"), b.get("sets"))
                return "Result saved with the set scores"
            if t == "livePause":
                tn.live_pause(T, b.get("match"), bool(b.get("on", True)))
                return
            if t == "liveEndSet":
                return "Match finished: result saved" if tn.live_end_set(T, ids, b.get("match")) else "Set saved"
            if t == "liveUndoSet":
                tn.live_undo_set(T, b.get("match"))
                return
            if t == "liveStop":
                T["live"].pop(b.get("match"), None)
                return "Live scoring stopped"
            if t == "setBye":
                tn.set_bye(T, ids, b.get("match"), b.get("side"))
                return "Bye saved"
            if t == "moveFirst":
                n = tn.move_first(T, b.get("date"), b.get("count"), b.get("to"), b.get("gap"))
                return f"Moved {n} match{'es' if n != 1 else ''} to {b.get('to')}"
            if t == "postponeDay":
                n, to = tn.postpone_day(T, b.get("date"), b.get("to"), b.get("gap"))
                return f"Moved {n} match{'es' if n != 1 else ''} to {to}"
            if t == "pullForward":
                n, _, cur_end = tn.pull_forward(T, b.get("date"), b.get("count"), b.get("gap"), b.get("until"), b.get("closeGap", True) is not False)
                return f"Moved {n} match{'es' if n != 1 else ''} into {cur_end.day} {cur_end.strftime('%b')}, finishing about {cur_end.strftime('%H:%M')}"
            if t == "swapSchedule":
                tn.swap_schedule(T, b.get("match"), b.get("other"))
                return "Matches swapped"
            if t == "autoSchedule":
                tn.auto_schedule(T, b.get("date"), b.get("time"), b.get("gap"), b.get("perDay"), b["playoffs"] if isinstance(b.get("playoffs"), dict) else bool(b.get("playoffs")))
                return "League schedule created"
            if t == "tournamentSettings":
                tn.update_settings(T, **{k: b.get(k) for k in tn.DEFAULTS})
                return "Tournament settings saved"
            if t == "setResult":
                tn.set_result(T, ids, b.get("match"), b.get("sa"), b.get("sb"))
                return "Result saved"
            tn.clear_result(T, ids, b.get("match"))
            return "Result cleared"
        except ValueError as e:
            fail(str(e))
    elif t == "resetAll":
        for p in S["players"]:
            p.update(status="pool", team=None, price=0)
            p.pop("unsold", None)
        for tm in S["teams"]:
            tm["purse"] = PURSE
        S["settings"]["closedAt"] = None
        S["current"], S["log"], S["bids"] = None, [], {}
    else:
        fail("Unknown action")


app = FastAPI()
# the page can be hosted elsewhere (e.g. Vercel): list its address(es), comma separated, in CORS_ORIGINS
_clean = lambda o: re.sub(r"[^!-~]", "", o).strip("\"'").rstrip("/").lower()  # drops spaces, newlines, invisible characters, quotes, a trailing slash
_origins = [c if c == "*" or c.startswith(("http://", "https://")) else "https://" + c for c in (_clean(o) for o in os.environ.get("CORS_ORIGINS", "").split(",")) if c]  # a missing https:// is added  # "*" allows any page (safe here: logins use tokens, not cookies)
if _origins:
    app.add_middleware(CORSMiddleware, allow_origins=_origins, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


def new_token(a):
    tok = f"{_cur_id()}:{secrets.token_hex(16)}"
    S["tokens"][tok] = a
    save()
    return {"token": tok, **a}


@app.get("/api/bids/{pid}")  # full bid history of one player (loaded only when someone opens it)
def bids(pid: str, token: str):
    who(token)
    p = player(pid) or fail("No such player")
    cur = S["current"]
    live = cur["hist"] if cur and cur["player"] == pid else []
    return {"player": p["name"], "status": p["status"], "price": p["price"], "winner": p["team"],
            "bids": [{"team": b[0], "amount": b[1], "t": b[2] if len(b) > 2 else None} for b in S["bids"].get(pid, []) + live]}


@app.get("/api/logo/{event}/{team_id}")  # an uploaded team logo as a picture the browser can keep (its address changes when the logo does)
def team_logo(event: str, team_id: str):
    t = next((t for t in EVENTS.get(event, {}).get("teams", []) if t["id"] == team_id), None)
    m = t and re.fullmatch(r"data:(image/(?!svg)[\w.+-]+);base64,(.+)", t.get("logo") or "", re.S)
    if not m:
        raise HTTPException(404, "No logo")
    return Response(base64.b64decode(m.group(2)), media_type=m.group(1), headers={"Cache-Control": "public, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff"})


@app.on_event("shutdown")
def _flush_on_exit():  # Render stops the server when it sleeps or redeploys: finish any save still in the queue first
    flush()


@app.get("/api/health")  # open in a browser to see where data is saved and whether saving works
def health():
    return {"storage": _kind() if _remote() else "file (local state.json)", "saveError": SAVE_ERROR or None, "players": len(S["players"]), "teams": len(S["teams"]), "cors": _origins, "events": len(META)}


@app.get("/api/event-list")  # public: the first screen lists the events
def event_list():
    return [{"id": m["id"], "name": m["name"], "teams": len(EVENTS[m["id"]]["teams"]), "players": len(EVENTS[m["id"]]["players"])} for m in META]


@app.post("/api/event/new")  # the admin starts a fresh event (SVL 27): no players, bids, results or schedule
def event_new(b: dict):
    name = " ".join(str(b.get("name") or "").split())[:40]
    if not slug(name):
        fail("Give the event a name")
    if b.get("pass") not in {st["admin"] for st in EVENTS.values()}:
        raise HTTPException(401, "Wrong admin password")
    with LOCK:
        eid = slug(name)
        if eid in EVENTS:
            fail("An event with that name already exists")
        st = fresh()
        st["admin"] = b["pass"]
        # same teams, captains and logos with full purses, or none (the admin adds them under Admin -> Teams)
        st["teams"] = [{**{k: v for k, v in t.items() if k != "purse"}, "purse": PURSE} for t in EVENTS[META[0]["id"]]["teams"]] if b.get("sameTeams", True) else []
        EVENTS[eid] = st
        META.append({"id": eid, "name": name, "row": max(m["row"] for m in META) + 1})
        CTX.set(eid)
        save()
        save_meta()
    return {"id": eid, "name": name}


@app.post("/api/event/delete")  # the admin of an event removes it for good: its players, bids, results and schedule
def event_delete(b: dict):
    a = who(b.get("token"))
    if a["role"] != "admin":
        fail("Admin only")
    if b.get("pass") != S["admin"]:
        raise HTTPException(401, "Wrong admin password")
    with LOCK:
        if len(META) < 2:
            fail("This is the only event, so it cannot be deleted. Reset the auction and the tournament instead.")
        eid = _cur_id()
        m = next(x for x in META if x["id"] == eid)
        try:
            _erase(m["row"], _file(m["row"]))
        except Exception as e:  # nothing was removed from the list, so the event is still whole
            raise HTTPException(502, f"Could not delete the saved data: {str(e)[:200]}")
        META.remove(m)
        del EVENTS[eid]
        HIST.d.pop(eid, None)
        REDO.d.pop(eid, None)
        save_meta()
        for c in [c for c in clients if c[2] == eid]:  # everybody watching it goes back to the first screen
            _send(c[0], json.dumps({"deleted": True}))
            clients.discard(c)
    return {"deleted": eid, "name": m["name"]}


@app.post("/api/login")  # admin only
def login(b: dict):
    use(b.get("event"))
    if b.get("user") == "admin" and b.get("pass") == S["admin"]:
        return new_token({"role": "admin"})
    raise HTTPException(401, "Wrong username or password")


@app.get("/api/teams")  # public: the login page lists the teams
def teams(event: str = ""):
    use(event)
    return [{"id": t["id"], "name": t["name"], "captain": t["captain"], "logo": logo_of(t)} for t in S["teams"]]


@app.post("/api/enter")  # captains enter their (view-only) team screen without a password
def enter(b: dict):
    use(b.get("event"))
    if b.get("viewer"):  # spectator: same one-tap entry as a captain, but not tied to a team (the first event keeps the plain "viewer" token)
        return {"token": VIEWER if _cur_id() == META[0]["id"] else f"{_cur_id()}:{VIEWER}", "role": "viewer"}
    tm = team(b.get("team")) or fail("Unknown team")
    return new_token({"role": "team", "id": tm["id"]})


VIEWER = "viewer"  # fixed token for the read-only spectator page: it can see everything a captain sees and change nothing


def who(tok):  # "<event>:<random>" (or "<event>:viewer"); a token with no event belongs to the first event, as before events existed
    tok = str(tok or "")
    eid, _, rest = tok.rpartition(":")
    use(eid)
    if rest == VIEWER:
        return {"role": "viewer"}
    a = S["tokens"].get(tok)
    if not a:
        raise HTTPException(401, "Login again")
    return a


@app.get("/api/events")
async def events(token: str):
    global LOOP
    LOOP = asyncio.get_running_loop()
    a = who(token)
    q = asyncio.Queue()
    c = (q, a["role"] == "admin", _cur_id())
    clients.add(c)
    q.put_nowait(json.dumps(view(c[1])))

    async def gen():
        try:
            while True:
                try:
                    yield f"data: {await asyncio.wait_for(q.get(), 15)}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            clients.discard(c)
    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


# ---- undo / redo: every admin change keeps a snapshot of the auction + tournament, so the last change can always be taken back ----
LOCK = threading.Lock()
class _PerEvent(collections.abc.MutableSequence):  # one undo list per event
    def __init__(self): self.d = {}
    def _l(self): return self.d.setdefault(_cur_id(), [])
    def __getitem__(self, i): return self._l()[i]
    def __setitem__(self, i, v): self._l()[i] = v
    def __delitem__(self, i): del self._l()[i]
    def __len__(self): return len(self._l())
    def insert(self, i, v): self._l().insert(i, v)


HIST, REDO = _PerEvent(), _PerEvent()  # [(label, snapshot)], newest last; kept in memory (up to 50 steps), cleared if the server restarts
KEEP = ("tokens", "admin")  # logins and the admin password are never rolled back
LABELS = {"bid": "bid", "start": "player put on the block", "sold": "sale", "unsold": "unsold mark", "undo": "bid undo", "withdraw": "player returned to pool",
          "release": "release", "repool": "unsold players back to pool", "import": "player import", "addPlayer": "added player", "delPlayer": "deleted player",
          "clearPlayers": "remove all players", "assign": "player assignment", "team": "team edit", "addTeam": "add team", "removeTeam": "remove team", "removeAllTeams": "remove all teams", "endAuction": "end of the auction", "reopenAuction": "reopening the auction", "settings": "settings change", "resetAll": "auction reset",
          "genFixtures": "fixtures", "setResult": "match result", "clearResult": "cleared result", "tournamentSettings": "scoring rules",
          "resetTournament": "tournament reset", "clearLog": "cleared live log", "setPotm": "player of the match", "setSchedule": "schedule change", "autoSchedule": "auto schedule", "shiftSchedule": "match move",
          "swapSchedule": "match swap", "pullForward": "matches pulled forward", "postponeDay": "matches pushed to the next day", "moveFirst": "matches moved to another day", "setBye": "bye", "liveEndSet": "set score", "setScores": "set scores"}


# live point-by-point scoring: kept in memory only (no undo step, no database write per point). The finished match is saved with its result.
QUIET = {"livePoint", "liveSetPoints", "liveUndoSet", "livePause", "liveStop", "renameEvent"}  # not saved as event state and not undoable


def snap():
    return {k: copy.deepcopy(v) for k, v in S.items() if k not in KEEP}


def restore(s):
    for k, v in s.items():
        S[k] = copy.deepcopy(v)


@app.post("/api/act")
def do(b: dict):
    a = who(b.get("token"))
    t = b.get("type")
    with LOCK:  # one change at a time, so a snapshot always matches the state it was taken from
        if t in ("undoLast", "redoLast"):
            if a["role"] != "admin":
                fail("Admin only")
            src, dst = (HIST, REDO) if t == "undoLast" else (REDO, HIST)
            if not src:
                fail("Nothing to undo" if t == "undoLast" else "Nothing to redo")
            label, s = src.pop()
            dst.append((label, snap()))
            restore(s)
            msg = ("Undid: " if t == "undoLast" else "Redid: ") + label
        else:
            before = snap() if a["role"] == "admin" and t not in QUIET else None
            try:
                msg = act(a["role"], a.get("id"), b)
            except HTTPException:
                raise
            except Exception:  # bad numbers, corrupt uploads, missing fields
                fail("Invalid input")
            if before is not None:
                HIST.append((LABELS.get(t, t), before))
                del HIST[:-50]
                REDO.clear()
        push()  # every screen updates first ...
        if t not in QUIET:
            save(wait=False)  # ... and the save follows in the background
    return {"msg": msg} if msg else {}


SEED = os.path.join(ROOT, "players.csv")  # drop the sheet's CSV here; loaded once when no players exist
if not S["players"] and os.path.exists(SEED):
    import_csv(open(SEED, encoding="utf-8-sig").read())
    save()

@app.get("/favicon.ico", include_in_schema=False)
def favicon():  # browsers ask for this path by default, whatever the <link rel=icon> says
    return FileResponse(os.path.join(ROOT, "web", "dist", "logo.webp"), media_type="image/webp")


@app.exception_handler(404)
def not_found(req, exc):
    if req.url.path.startswith("/api"):
        return JSONResponse({"detail": getattr(exc, "detail", "Not found")}, 404)
    return HTMLResponse("<body style='font-family:system-ui;background:#070b17;color:#eef2fb;text-align:center;padding:18vh 20px'>"
                        "<img src='/logo.webp' width='110' height='110' style='border-radius:50%;object-fit:cover' alt=''><h1>404 &mdash; Out of bounds</h1><p>That page doesn't exist.</p>"
                        "<a href='/' style='color:#ffb703'>Back to the auction</a></body>", 404)


DIST = os.path.join(ROOT, "web", "dist")
if os.path.isdir(DIST):
    app.mount("/", StaticFiles(directory=DIST, html=True))
