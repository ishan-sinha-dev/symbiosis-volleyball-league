"""Undo/redo tests: python test/test_undo.py (isolated temp state)"""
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
purse = lambda t: main.team(t)["purse"]
info = lambda: main.view(True)["undo"]

ok("nothing to undo at first", A(type="undoLast").status_code == 400 and A(type="redoLast").status_code == 400 and info() == {"label": None, "redo": None})
A(type="import", csv="Full Name,Position\nA One,Setter\nB Two,Libero")
ok("import is undoable", len(S()["players"]) == 2 and info()["label"] == "player import")
A(type="start"); A(type="bid", team="aces"); A(type="bid", team="setpoint"); A(type="sold")
sold = next(p for p in S()["players"] if p["status"] == "sold")
ok("sold, purse paid", sold["team"] == "setpoint" and purse("setpoint") < 2000000 and S()["current"] is None and info()["label"] == "sale")
ok("undo the sale: player back on the block with the winning bid", A(type="undoLast").status_code == 200 and S()["current"]["team"] == "setpoint" and purse("setpoint") == 2000000 and main.player(sold["id"])["status"] == "pool")
ok("the sale log line is gone too", not any(l["m"].startswith("SOLD") for l in S()["log"]))
ok("redo the sale", A(type="redoLast").status_code == 200 and main.player(sold["id"])["status"] == "sold" and purse("setpoint") < 2000000)
ok("undo twice walks back (sale, then last bid)", A(type="undoLast").status_code == 200 and A(type="undoLast").status_code == 200 and S()["current"]["team"] == "aces")
ok("a new change clears redo", A(type="bid", team="volleyrogers").status_code == 200 and info()["redo"] is None and A(type="redoLast").status_code == 400)

# destructive actions
A(type="withdraw")
A(type="clearPlayers")
ok("remove all players, then undo brings everyone back", S()["players"] == [] and A(type="undoLast").status_code == 200 and len(S()["players"]) == 2)
A(type="resetAll")
ok("reset auction is undoable", A(type="undoLast").status_code == 200 and len(S()["players"]) == 2)

# tournament changes
A(type="genFixtures"); A(type="autoSchedule", date="2026-10-08", time="17:00", gap=24, perDay=10)
ms = S()["tournament"]["matches"]
A(type="setResult", match=ms[0]["id"], sa=2, sb=0)
ok("result saved then undone", ms[0]["sa"] == 2 and A(type="undoLast").status_code == 200 and S()["tournament"]["matches"][0]["sa"] is None)
w1 = S()["tournament"]["schedule"]["L1"]["when"]
A(type="swapSchedule", match="L1", other="L2")
ok("swap undone, slots restored", S()["tournament"]["schedule"]["L1"]["when"] != w1 and A(type="undoLast").status_code == 200 and S()["tournament"]["schedule"]["L1"]["when"] == w1)
ok("auto schedule undone", A(type="undoLast").status_code == 200 and S()["tournament"]["schedule"] == {})
ok("fixtures undone", A(type="undoLast").status_code == 200 and S()["tournament"]["matches"] == [])

# safety
ok("a refused action leaves no undo step", (lambda n: (A(type="sold"), len(main.HIST) == n)[1])(len(main.HIST)))
ok("captain cannot undo or redo", all(c.post("/api/act", json={"token": cap, "type": t}).status_code == 400 for t in ("undoLast", "redoLast")))
ok("captain view has no undo info", main.view(False)["undo"] is None)
A(type="undoLast")
ok("logins survive an undo", A(type="addPlayer", name="y").status_code == 200 and c.post("/api/act", json={"token": cap, "type": "bid"}).status_code == 400)
before_pw, steps = S()["admin"], len(main.HIST)
r = A(type="settings", admin="newpass")
ok("nobody can change the admin password, the admin included", r.status_code == 400 and "cannot be changed" in r.text and S()["admin"] == before_pw and len(main.HIST) == steps)
ok("the old password still logs in and the refused one does not", c.post("/api/login", json={"user": "admin", "pass": before_pw}).status_code == 200 and c.post("/api/login", json={"user": "admin", "pass": "newpass"}).status_code == 401)
ok("the password is never sent to a screen, not even the admin's", main.view(True)["admin"] is None and before_pw not in __import__("json").dumps(main.view(True)))
A(type="undoLast")
ok("admin password is not rolled back", S()["admin"] == before_pw)
for _ in range(60): A(type="addPlayer", name="x")
ok("history is capped at 50 steps", len(main.HIST) == 50)
A(type="import", csv="Full Name\nLog Test")
n = len(S()["log"]); sold_before = [p["status"] for p in S()["players"]]
ok("captain cannot clear the log", c.post("/api/act", json={"token": cap, "type": "clearLog"}).status_code == 400 and len(S()["log"]) == n)
ok("clear the live log: empty, players and purses untouched", A(type="clearLog").status_code == 200 and S()["log"] == [] and [p["status"] for p in S()["players"]] == sold_before)
ok("clearing the log is undoable", A(type="undoLast").status_code == 200 and len(S()["log"]) == n)
print("\n%d FAILED: %s" % (len(fails), fails) if fails else "\nALL PASSED")
