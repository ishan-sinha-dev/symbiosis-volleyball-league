"""Ending the auction, players unsold twice, calling a chosen player: python test/test_close.py (isolated temp state)"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import os, tempfile, time
import main
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json")
main.S = main.fresh()
from fastapi.testclient import TestClient
c = TestClient(main.app, raise_server_exceptions=False)
adm = c.post("/api/login", json={"user": "admin", "pass": "admin123"}).json()["token"]
cap = c.post("/api/enter", json={"team": "aces"}).json()["token"]
fails = []
def A(tok=adm, **k): return c.post("/api/act", json={"token": tok, **k})
def ok(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: fails.append(label)
S = main.S
for nm in ["P1", "P2", "P3", "P4"]: A(type="addPlayer", name=nm)
pid = lambda nm: next(p["id"] for p in S["players"] if p["name"] == nm)
st = lambda nm: main.player(pid(nm))["status"]

# the auctioneer calls a chosen player straight to the block
ok("a captain cannot call a player", A(cap, type="start", player=pid("P3")).status_code == 400)
ok("the admin calls the chosen player", A(type="start", player=pid("P3")).status_code == 200 and S["current"]["player"] == pid("P3"))
ok("only one player on the block at a time", A(type="start", player=pid("P1")).status_code == 400)
A(type="bid", team="aces"); A(type="sold")
r = A(type="start", player=pid("P3"))
ok("a sold player cannot be called again", r.status_code == 400 and "already sold" in r.text)

# unsold twice: the player stays unsold and never returns to the block
A(type="start", player=pid("P1")); A(type="unsold")
ok("unsold once: counted, still allowed back", main.player(pid("P1"))["unsold"] == 1 and st("P1") == "unsold")
A(type="start", player=pid("P2")); A(type="unsold")
ok("send back to pool returns players unsold once", A(type="repool").status_code == 200 and st("P1") == "pool" and st("P2") == "pool")
A(type="start", player=pid("P1")); A(type="unsold")
ok("unsold twice is recorded", main.player(pid("P1"))["unsold"] == 2 and st("P1") == "unsold")
r = A(type="start", player=pid("P1"))
ok("unsold twice: cannot be called to the block", r.status_code == 400 and "unsold 2 times" in r.text and S["current"] is None)
A(type="start", player=pid("P2")); A(type="withdraw")
ok("returning a player to the pool is not an unsold", main.player(pid("P2"))["unsold"] == 1)
A(type="start", player=pid("P2")); A(type="unsold")
ok("with only twice-unsold players, nothing returns to the pool", A(type="repool").status_code == 400 and st("P1") == "unsold" and st("P2") == "unsold")
for _ in range(6):
    if A(type="start").status_code == 200:
        ok("the random draw never picks a twice-unsold player", S["current"]["player"] == pid("P4")); A(type="withdraw")
ok("the view tells the page who is out", next(p for p in main.view(False)["players"] if p["name"] == "P1")["unsold"] == 2)
ok("the admin can still hand a twice-unsold player to a team", A(type="assign", player=pid("P1"), team="aces", price=20000).status_code == 200 and st("P1") == "sold")

# ending the auction: the admin's button, with the date and time recorded
ok("a captain cannot end the auction", A(cap, type="endAuction").status_code == 400)
A(type="start", player=pid("P4"))
ok("not while a player is on the block", A(type="endAuction").status_code == 400 and not S["settings"].get("closedAt"))
A(type="withdraw")
t0 = int(time.time())
ok("the admin ends the auction and the time is recorded", A(type="endAuction").status_code == 200 and t0 <= S["settings"]["closedAt"] <= t0 + 5 and main.view(False)["settings"]["closedAt"] == S["settings"]["closedAt"])
ok("it cannot be ended twice", A(type="endAuction").status_code == 400)
for typ, kw in [("start", {}), ("start", {"player": pid("P4")}), ("bid", {"team": "setpoint"}), ("sold", {}), ("unsold", {}), ("undo", {}), ("repool", {}), ("release", {"player": pid("P3")})]:
    r = A(type=typ, **kw)
    ok(f"ended: {typ} refused", r.status_code == 400 and "ended" in r.text)
ok("ended: assign refused", A(type="assign", player=pid("P4"), team="aces", price=0).status_code == 400)
ok("ended: the admin can still manage the rest", A(type="addPlayer", name="P5").status_code == 200 and A(type="genFixtures").status_code == 200)

# once the auction has ended the purses are locked, for the admin too
aces = main.team("aces"); before = aces["purse"]
r = A(type="team", id="aces", purse=before + 500000)
ok("ended: the admin cannot edit a purse", r.status_code == 400 and "locked" in r.text and aces["purse"] == before)
ok("ended: name, captain and an unchanged purse can still be saved", A(type="team", id="aces", name="Aces", captain="New Cap", purse=before).status_code == 200 and aces["captain"] == "New Cap" and aces["purse"] == before)
ok("ended: deleting a sold player (a refund) is refused", A(type="delPlayer", player=pid("P3")).status_code == 400 and aces["purse"] == before)
ok("ended: removing all players (refunds) is refused", A(type="clearPlayers").status_code == 400 and aces["purse"] == before and len(S["players"]) >= 5)
ok("ended: an unsold player can still be deleted", A(type="delPlayer", player=pid("P5")).status_code == 200)
A(type="reopenAuction")
ok("reopened: the admin can edit a purse again", A(type="team", id="aces", purse=before + 500000).status_code == 200 and aces["purse"] == before + 500000)
A(type="team", id="aces", purse=before); A(type="endAuction")
ok("a captain cannot reopen it", A(cap, type="reopenAuction").status_code == 400)
ok("the admin reopens it", A(type="reopenAuction").status_code == 200 and not S["settings"]["closedAt"] and A(type="start", player=pid("P4")).status_code == 200)
ok("reopening an open auction is refused", A(type="reopenAuction").status_code == 400)
A(type="withdraw"); A(type="endAuction"); A(type="undoLast")
ok("Undo takes back ending the auction", not S["settings"].get("closedAt"))
A(type="endAuction"); A(type="resetAll")
ok("resetting the auction reopens it and clears the unsold counts", not S["settings"].get("closedAt") and all("unsold" not in p and p["status"] == "pool" for p in S["players"]))
ok("the old closing-date setting is gone", A(type="settings", closeAt=int(time.time()) - 5).status_code == 200 and "closeAt" not in S["settings"] and A(type="start").status_code == 200)
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
