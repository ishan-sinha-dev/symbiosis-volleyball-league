"""Auction closing date: python test/test_close.py (isolated temp state)"""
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
A(type="addPlayer", name="P1"); A(type="addPlayer", name="P2")
future = int(time.time()) + 3600
ok("admin sets a closing date", A(type="settings", closeAt=future).status_code == 200 and main.S["settings"]["closeAt"] == future)
ok("before the date everything works", A(type="start").status_code == 200 and A(type="bid", team="aces").status_code == 200)
A(type="settings", closeAt=int(time.time()) - 1)
for typ, kw in [("bid", {"team": "setpoint"}), ("sold", {}), ("unsold", {}), ("undo", {}), ("start", {}), ("repool", {})]:
    r = A(type=typ, **kw)
    ok(f"closed: {typ} refused", r.status_code == 400 and "closed" in r.text)
ok("closed: assign refused", A(type="assign", player=main.S["players"][1]["id"], team="aces", price=0).status_code == 400)
ok("closed: the admin can still manage the rest", A(type="addPlayer", name="P3").status_code == 200 and A(type="withdraw").status_code == 200 and A(type="genFixtures").status_code == 200)
ok("a captain still cannot do anything", A(cap, type="settings", closeAt=0).status_code == 400)
A(type="settings", closeAt=int(time.time()) + 3600)
ok("moving the date forward reopens it", A(type="start").status_code == 200)
A(type="settings", closeAt="")
ok("an empty date clears it", main.S["settings"]["closeAt"] is None and A(type="bid", team="setpoint").status_code == 200)
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
