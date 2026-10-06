"""Symbiosis Volleyball League auction. (c) Ishan Sinha, Batch 23-27. All rights reserved."""
import asyncio, csv, io, json, os, re, secrets, time
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

FILE = os.path.join(os.path.dirname(__file__), "state.json")
TEAMS = [("Black Huskers", "Jesline Pinto"), ("SETPOINT", "Karmanya Singh"), ("Sets on the Beach", "Harshit Gajjar"),
         ("Spike Syndicates", "Sanika Tambe"), ("Symbi Spikers", "Sai Tawade"), ("V Pookie", "Naveen Ladha"),
         ("Volley Rogers", "Vishakha"), ("Aces", "Ishan Sinha")]
slug = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
PURSE = 2_000_000
HIDDEN = re.compile(r"email|phone|mobile|contact|timestamp|whatsapp|consent", re.I)


def fresh():
    return {"admin": "admin123", "tokens": {}, "players": [], "current": None, "log": [],
            # tiers: [bid below this, increment]; None = no limit
            "settings": {"base": 20000, "maxSquad": 0, "tiers": [[100000, 20000], [300000, 35000], [None, 50000]]},
            "teams": [{"id": slug(n), "name": n, "captain": c, "purse": PURSE} for n, c in TEAMS]}


S = json.load(open(FILE)) if os.path.exists(FILE) else fresh()


def save():
    json.dump(S, open(FILE, "w"))


def inc(b):
    return next(x for lim, x in S["settings"]["tiers"] if lim is None or b < lim)


def team(i): return next((t for t in S["teams"] if t["id"] == i), None)
def player(i): return next((p for p in S["players"] if p["id"] == i), None)
def squad(t): return sum(p["team"] == t["id"] for p in S["players"])
def inr(n): return f"Rs {n:,}"
def note(m): S["log"].append({"t": time.time(), "m": m})


def import_csv(text):
    rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    if not rows:
        return 0
    h, rows = rows[0], rows[1:]
    ni = next((i for i, k in enumerate(h) if re.search("name", k, re.I) and not HIDDEN.search(k)), 0)
    n = 0
    for r in rows:
        name = r[ni].strip() if ni < len(r) else ""
        if not name:
            continue
        info = {k.strip(): r[i].strip() for i, k in enumerate(h) if i != ni and i < len(r) and r[i].strip() and not HIDDEN.search(k)}
        S["players"].append({"id": secrets.token_hex(4), "name": name, "info": info, "status": "pool", "team": None, "price": 0})
        n += 1
    return n


def view(admin):
    cur = S["current"]
    teams = []
    for t in S["teams"]:
        d = {k: t[k] for k in ("id", "name", "captain", "purse")}
        d["logo"] = t.get("logo", "")
        d["squad"] = squad(t)
        teams.append(d)
    nxt = cur and (cur["bid"] + inc(cur["bid"]) if cur["team"] else S["settings"]["base"])
    return {"settings": S["settings"], "players": S["players"], "log": S["log"][-30:], "teams": teams,
            "admin": S["admin"] if admin else None, "current": cur and {**cur, "next": nxt}}


clients = set()  # (asyncio.Queue, is_admin)


def push():
    for q, adm in clients:
        q.put_nowait(json.dumps(view(adm)))


def fail(m):
    raise HTTPException(400, m)


def act(role, me, b):
    cur, admin, t = S["current"], role == "admin", b.get("type")
    if not admin:
        fail("View only: the admin records all bids")
    if t == "bid":
        if not cur:
            fail("No player on the block")
        tm = team(b.get("team")) or fail("Pick a team")
        if cur["team"] == tm["id"]:
            fail("Already the highest bidder")
        amt = cur["bid"] + inc(cur["bid"]) if cur["team"] else S["settings"]["base"]
        if amt > tm["purse"]:
            fail(f"{tm['name']} has only {inr(tm['purse'])} left")
        if S["settings"]["maxSquad"] and squad(tm) >= S["settings"]["maxSquad"]:
            fail("Squad full")
        cur["bid"], cur["team"] = amt, tm["id"]
        cur["hist"].append([tm["id"], amt])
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
        S["current"] = None
        note(f"SOLD: {p['name']} to {tm['name']} for {inr(p['price'])}")
    elif t == "unsold":
        if not cur:
            fail("No player on the block")
        p = player(cur["player"])
        p["status"] = "unsold"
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
            S["current"] = None
        note(f"SOLD: {p['name']} to {tm['name']} for {inr(price)}")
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
    elif t == "repool":
        for p in S["players"]:
            if p["status"] == "unsold":
                p["status"] = "pool"
    elif t == "import":
        note(f"Imported {import_csv(b.get('csv', ''))} players")
    elif t == "addPlayer":
        if not b.get("name"):
            fail("Name?")
        S["players"].append({"id": secrets.token_hex(4), "name": b["name"], "info": b.get("info", {}), "status": "pool", "team": None, "price": 0})
    elif t == "delPlayer":  # works for any player; a sold player's price is refunded, the block is cleared if needed
        p = player(b["player"]) or fail("No player")
        tm = p["team"] and team(p["team"])
        if tm:
            tm["purse"] += p["price"]
        if cur and cur["player"] == p["id"]:
            S["current"] = None
        S["players"].remove(p)
    elif t == "clearPlayers":  # remove every player, refund all sales, empty the block
        for p in S["players"]:
            tm = p["team"] and team(p["team"])
            if tm:
                tm["purse"] += p["price"]
        n = len(S["players"])
        S["players"], S["current"] = [], None
        note(f"Removed all players ({n})")
    elif t == "team":
        tm = team(b["id"]) or fail("No team")
        for k in ("name", "captain"):
            if b.get(k):
                tm[k] = b[k]
        if b.get("purse") is not None:
            tm["purse"] = int(b["purse"])
        if "logo" in b:  # data URL from the admin's upload (resized in the browser); "" removes it
            lg = b["logo"] or ""
            if lg and not (lg.startswith("data:image/") and len(lg) < 400_000):
                fail("Logo must be a small image")
            tm["logo"] = lg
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
    elif t == "resetAll":
        for p in S["players"]:
            p.update(status="pool", team=None, price=0)
        for tm in S["teams"]:
            tm["purse"] = PURSE
        S["current"], S["log"] = None, []
    else:
        fail("Unknown action")


app = FastAPI()


def new_token(a):
    tok = secrets.token_hex(16)
    S["tokens"][tok] = a
    save()
    return {"token": tok, **a}


@app.post("/api/login")  # admin only
def login(b: dict):
    if b.get("user") == "admin" and b.get("pass") == S["admin"]:
        return new_token({"role": "admin"})
    raise HTTPException(401, "Wrong username or password")


@app.get("/api/teams")  # public: the login page lists the teams
def teams():
    return [{k: t.get(k, "") for k in ("id", "name", "captain", "logo")} for t in S["teams"]]


@app.post("/api/enter")  # captains enter their (view-only) team screen without a password
def enter(b: dict):
    tm = team(b.get("team")) or fail("Unknown team")
    return new_token({"role": "team", "id": tm["id"]})


def who(tok):
    a = S["tokens"].get(tok)
    if not a:
        raise HTTPException(401, "Login again")
    return a


@app.get("/api/events")
async def events(token: str):
    a = who(token)
    q = asyncio.Queue()
    c = (q, a["role"] == "admin")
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


@app.post("/api/act")
def do(b: dict):
    a = who(b.get("token"))
    try:
        act(a["role"], a.get("id"), b)
    except (ValueError, TypeError, KeyError):
        fail("Invalid input")
    save()
    push()
    return {}


SEED = os.path.join(os.path.dirname(__file__), "players.csv")  # drop the sheet's CSV here; loaded once when no players exist
if not S["players"] and os.path.exists(SEED):
    import_csv(open(SEED, encoding="utf-8-sig").read())
    save()

@app.get("/favicon.ico", include_in_schema=False)
def favicon():  # browsers ask for this path by default, whatever the <link rel=icon> says
    return FileResponse(os.path.join(os.path.dirname(__file__), "web", "dist", "logo.webp"), media_type="image/webp")


@app.exception_handler(404)
def not_found(req, exc):
    if req.url.path.startswith("/api"):
        return JSONResponse({"detail": getattr(exc, "detail", "Not found")}, 404)
    return HTMLResponse("<body style='font-family:system-ui;background:#070b17;color:#eef2fb;text-align:center;padding:18vh 20px'>"
                        "<img src='/logo.webp' width='110' height='110' style='border-radius:50%;object-fit:cover' alt=''><h1>404 &mdash; Out of bounds</h1><p>That page doesn't exist.</p>"
                        "<a href='/' style='color:#ffb703'>Back to the auction</a></body>", 404)


DIST = os.path.join(os.path.dirname(__file__), "web", "dist")
if os.path.isdir(DIST):
    app.mount("/", StaticFiles(directory=DIST, html=True))
