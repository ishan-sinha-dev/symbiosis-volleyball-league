"""Add/remove team tests: python test/test_teams.py (isolated temp state)"""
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
def A(tok=adm, **k): return c.post("/api/act", json={"token": tok, **k})
def ok(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: fails.append(label)
n = lambda: len(main.S["teams"])

ok("captain cannot add a team", A(cap, type="addTeam", name="X", captain="Y").status_code >= 400 and n() == 8)
ok("add a team", A(type="addTeam", name="New Team", captain="Cap One").status_code == 200 and n() == 9 and main.team("newteam")["purse"] == main.PURSE)
ok("duplicate name refused", A(type="addTeam", name="new  team", captain="Z").status_code >= 400 and n() == 9)
ok("blank captain refused", A(type="addTeam", name="Foo", captain=" ").status_code >= 400)
ok("new team can enter", c.post("/api/enter", json={"team": "newteam"}).status_code == 200)
A(type="addPlayer", name="A One")
pid = main.S["players"][0]["id"]
A(type="start", player=pid); A(type="bid", team="newteam"); A(type="sold")
ok("sold to new team", main.S["players"][0]["team"] == "newteam")
ok("remove team returns player to pool", A(type="removeTeam", id="newteam").status_code == 200 and main.S["players"][0]["team"] is None and main.S["players"][0]["status"] == "pool" and n() == 8)
ok("removed team cannot enter", c.post("/api/enter", json={"team": "newteam"}).status_code >= 400)
A(type="start", player=pid); A(type="bid", team="aces")
ok("team holding the live bid cannot be removed", A(type="removeTeam", id="aces").status_code >= 400 and n() == 8)
A(type="withdraw")
A(type="genFixtures")
ok("locked once fixtures exist", A(type="removeTeam", id="aces").status_code >= 400 and A(type="addTeam", name="Late", captain="L").status_code >= 400 and n() == 8)
A(type="resetTournament")
ok("unlocked after reset", A(type="removeTeam", id="aces").status_code == 200 and n() == 7)
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
