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

# remove all teams at once: bought players return to the pool, captains' logins stop, and Undo brings the teams back
S = main.S
A(type="addPlayer", name="Solo"); pid = S["players"][-1]["id"]; first = S["teams"][0]["id"]
cap2 = c.post("/api/enter", json={"team": first}).json()["token"]
A(type="assign", player=pid, team=first, price=20000)
ok("a captain cannot remove all teams", A(cap2, type="removeAllTeams").status_code == 400 and n() == 7)
A(type="start", player=S["players"][0]["id"]) if S["players"][0]["status"] == "pool" else None
A(type="genFixtures")
ok("blocked while fixtures exist", A(type="removeAllTeams").status_code == 400 and n() == 7)
A(type="resetTournament"); A(type="addPlayer", name="Block"); A(type="start", player=S["players"][-1]["id"])
ok("blocked while a player is on the block", A(type="removeAllTeams").status_code == 400 and n() == 7)
A(type="withdraw")
r = A(type="removeAllTeams")
ok("all teams removed", r.status_code == 200 and n() == 0 and "7" in r.json()["msg"])
ok("bought players are back in the pool", all(p["team"] is None and p["status"] == "pool" and p["price"] == 0 for p in S["players"]))
ok("captain logins stop, the admin stays in", A(cap2, type="bid").status_code == 401 and A(type="addPlayer", name="Still Admin").status_code == 200)
ok("nothing left to remove", A(type="removeAllTeams").status_code == 400)
ok("a team can be added again", A(type="addTeam", name="Fresh Start", captain="Cap").status_code == 200 and n() == 1)
A(type="undoLast"); A(type="undoLast"); A(type="undoLast")
ok("undo brings the teams and the sale back", n() == 7 and main.player(pid)["team"] == first)
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
