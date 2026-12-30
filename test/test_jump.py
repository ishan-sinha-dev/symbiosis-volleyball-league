"""Jump bids: python test/test_jump.py (isolated temp state)"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import os, tempfile
import main
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json")
main.S = main.fresh()
from fastapi.testclient import TestClient
c = TestClient(main.app, raise_server_exceptions=False)
adm = c.post("/api/login", json={"user": "admin", "pass": "admin123"}).json()["token"]
fails = []
def A(**k): return c.post("/api/act", json={"token": adm, **k})
def ok(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: fails.append(label)
A(type="addPlayer", name="P1"); A(type="start")
cur = lambda: main.S["current"]
ok("first bid can jump to a step amount (20k,40k,60k,80k,100k)", A(type="bid", team="aces", amount=100000).status_code == 200 and cur()["bid"] == 100000 and cur()["team"] == "aces")
ok("history has the single jump entry", [h[1] for h in cur()["hist"]] == [100000])
ok("next step after 1L is +35k", A(type="bid", team="setpoint", amount=135000).status_code == 200)
r = A(type="bid", team="aces", amount=150000)
ok("off-ladder amount refused and the nearest step is named", r.status_code == 400 and "170" in r.text and cur()["bid"] == 135000)
ok("below the next bid refused", A(type="bid", team="aces", amount=135000).status_code == 400 and A(type="bid", team="aces", amount=100000).status_code == 400)
ok("more than the purse refused", A(type="bid", team="aces", amount=2_500_000).status_code == 400)
ok("jump across tiers follows the same maths (170k, 205k, 240k, 275k, 310k, 360k)", A(type="bid", team="aces", amount=360000).status_code == 200 and cur()["bid"] == 360000)
ok("normal bids continue from there (+50k)", A(type="bid", team="setpoint").status_code == 200 and cur()["bid"] == 410000)
A(type="sold")
ok("sale at the jumped-to price", main.team("setpoint")["purse"] == main.PURSE - 410000)
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
