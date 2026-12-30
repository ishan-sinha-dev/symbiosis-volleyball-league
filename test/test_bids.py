"""Bid history tests: python test/test_bids.py (isolated temp state)"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import os, tempfile
import main
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json")
main.S = main.fresh()
from fastapi.testclient import TestClient

c = TestClient(main.app, raise_server_exceptions=False)
adm = c.post("/api/login", json={"user": "admin", "pass": "admin123"}).json()["token"]
cap = c.post("/api/enter", json={"team": "aces"}).json()["token"]
fails = []
def A(**k): return c.post("/api/act", json={"token": adm, **k})
def ok(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: fails.append(label)
S = lambda: main.S
def hist(pid, tok=adm): return c.get(f"/api/bids/{pid}?token={tok}")

A(type="import", csv="Full Name,Gender\nA One,Male\nB Two,Female\nC Three,Male")
ids = [p["id"] for p in S()["players"]]
A(type="start", player=ids[0])
for t in ["aces", "setpoint", "aces", "setpoint"]: A(type="bid", team=t)
cur = main.view(False)["current"]
ok("the stage carries the live bids (team, amount, time)", [(b[0], b[1]) for b in cur["hist"]] == [("aces", 20000), ("setpoint", 40000), ("aces", 60000), ("setpoint", 80000)] and all(len(b) == 3 for b in cur["hist"]))
r = hist(ids[0], "viewer").json()
ok("history endpoint works while on the block (any viewer)", r["status"] == "pool" and len(r["bids"]) == 4 and r["bids"][0]["team"] == "aces")
A(type="undo")
ok("undoing a bid removes it from the history", len(hist(ids[0]).json()["bids"]) == 3)
A(type="bid", team="setpoint")   # 80000 again
ok("SOLD keeps the whole history", A(type="sold").status_code == 200 and S()["current"] is None)
h = hist(ids[0], cap).json()
ok("after the sale: 4 bids, winner and price known", len(h["bids"]) == 4 and h["status"] == "sold" and h["winner"] == "setpoint" and h["price"] == 80000 and h["bids"][-1]["amount"] == 80000)
ok("player list carries the bid count", next(p for p in main.view(False)["players"] if p["id"] == ids[0])["bids"] == 4 and next(p for p in main.view(False)["players"] if p["id"] == ids[1])["bids"] == 0)

# unsold keeps it too; back to the pool does not
A(type="start", player=ids[1]); A(type="bid", team="aces"); A(type="bid", team="setpoint")
ok("UNSOLD keeps the history", A(type="unsold").status_code == 200 and len(hist(ids[1]).json()["bids"]) == 2 and hist(ids[1]).json()["status"] == "unsold")
A(type="start", player=ids[2]); A(type="bid", team="aces")
A(type="withdraw")
ok("back to pool throws the bids away", hist(ids[2]).json()["bids"] == [])
# assigning the player on the block keeps the bids; a plain assign has none
A(type="start", player=ids[2]); A(type="bid", team="volleyrogers")
ok("direct sale of the player on the block keeps the bids", A(type="assign", player=ids[2], team="aces", price=70000).status_code == 200 and len(hist(ids[2]).json()["bids"]) == 1)

# undo / redo, delete, reset, limits, security
A(type="undoLast")
ok("undoing the direct sale puts the bids back on the block", S()["current"]["hist"] and hist(ids[2]).json()["bids"] and len(S()["bids"].get(ids[2], [])) == 0)
A(type="withdraw")
A(type="start", player=ids[0]); A(type="bid", team="aces"); A(type="unsold"); A(type="undoLast")
ok("undo of unsold restores the history too", len(S()["bids"].get(ids[0], [])) == 4)
A(type="delPlayer", player=ids[1])
ok("deleting a player deletes their history", ids[1] not in S()["bids"] and hist(ids[1]).status_code == 400)
ok("bad token refused", hist(ids[0], "zzz").status_code == 401)
ok("unknown player refused", hist("nope").status_code == 400)
S()["bids"][ids[0]] = [["aces", 1000 + i, 0] for i in range(150)]
A(type="start", player=ids[0]); A(type="bid", team="aces"); A(type="unsold")
ok("history is capped at 100 bids per player", len(S()["bids"][ids[0]]) == 100)
A(type="resetAll")
ok("auction reset clears all histories", S()["bids"] == {})
A(type="import", csv="Full Name\nX Y"); A(type="start"); A(type="bid", team="aces"); A(type="sold"); A(type="clearPlayers")
ok("remove all players clears histories", S()["bids"] == {})
old = main.fresh(); del old["tournament"]
print("\n%d FAILED: %s" % (len(fails), fails) if fails else "\nALL PASSED")
