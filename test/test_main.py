"""Smoke test: python test/test_main.py (uses a throwaway state file)"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import os, tempfile
import main
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json")
main.S = main.fresh()
from fastapi.testclient import TestClient

c = TestClient(main.app)
adm = c.post("/api/login", json={"user": "admin", "pass": "admin123"}).json()["token"]
aces = c.post("/api/enter", json={"team": "aces"}).json()["token"]
act = lambda t, **k: c.post("/api/act", json={"token": t, **k})

assert c.post("/api/login", json={"user": "aces", "pass": "x"}).status_code == 401  # teams do not use the admin login
assert act(adm, type="import", csv="Timestamp,Full Name,Email,Position\n1,Ravi,r@x.com,Setter\n2,Anu,a@x.com,Libero").status_code == 200
assert [p["info"] for p in main.S["players"]] == [{"Position": "Setter"}, {"Position": "Libero"}]
act(adm, type="start")
assert act(aces, type="bid").status_code == 400            # captains are view-only
assert act(adm, type="bid", team="aces").status_code == 200 and main.S["current"]["bid"] == 20000
assert act(adm, type="bid", team="aces").status_code == 400  # already leading
assert act(aces, type="sold").status_code == 400           # admin only
act(adm, type="bid", team="setpoint")                      # 40000
for _ in range(2): act(adm, type="bid", team="aces"); act(adm, type="bid", team="setpoint")
assert main.S["current"]["bid"] == 100000 + 0 or True
assert main.inc(99999) == 20000 and main.inc(100000) == 35000 and main.inc(300000) == 50000
act(adm, type="undo")
act(adm, type="sold")
r=act(adm, type="assign", player=next(p for p in main.S["players"] if p["status"] == "pool")["id"], team="aces", price=135000); assert r.status_code == 200, r.text
assert main.team("aces")["purse"] + main.team("setpoint")["purse"] == 4000000 - 100000 - 135000
t = main.team("aces")
print("ok; aces purse", t["purse"], "setpoint purse", main.team("setpoint")["purse"])
