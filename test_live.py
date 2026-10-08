"""Live set scoring: python test_live.py (isolated temp state)"""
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
T = lambda: main.S["tournament"]
view = lambda: main.view(False)["tournament"]
A(type="genFixtures"); m = T()["matches"][0]["id"]
hist = len(main.HIST)

ok("captain cannot score", A(cap, type="livePoint", match=m, side="a").status_code == 400)
ok("put the match live", A(type="livePoint", match=m, side="a", delta=0).status_code == 200 and view()["live"][m] == {"sets": [], "cur": [0, 0]})
for _ in range(15): A(type="livePoint", match=m, side="a")
for _ in range(11): A(type="livePoint", match=m, side="b")
ok("points show live to everyone", view()["live"][m]["cur"] == [15, 11])
ok("points make no undo steps", len(main.HIST) == hist)
A(type="livePoint", match=m, side="b", delta=-1)
ok("a point can be taken back, never below zero", view()["live"][m]["cur"] == [15, 10] and (A(type="livePoint", match=m, side="b", delta=-1), A(type="livePoint", match=m, side="b", delta=-1), view()["live"][m]["cur"][1])[2] == 8)
ok("end of set 1", A(type="liveEndSet", match=m).status_code == 200 and view()["live"][m] == {"sets": [[15, 8]], "cur": [0, 0]})
ok("a level set cannot be closed", A(type="liveEndSet", match=m).status_code == 400)
for _ in range(15): A(type="livePoint", match=m, side="b")
A(type="livePoint", match=m, side="a", delta=1)
A(type="liveEndSet", match=m)
ok("1-1 in sets, still live", view()["live"][m]["sets"] == [[15, 8], [1, 15]] and next(x for x in view()["matches"] if x["id"] == m)["sa"] is None)
A(type="liveUndoSet", match=m)
ok("a set closed by mistake can be reopened", view()["live"][m]["sets"] == [[15, 8]] and view()["live"][m]["cur"] == [1, 15])
A(type="liveEndSet", match=m)
for _ in range(15): A(type="livePoint", match=m, side="a")
r = A(type="liveEndSet", match=m)
mm = next(x for x in view()["matches"] if x["id"] == m)
ok("winning the second set ends the match and saves the result", r.json().get("msg", "").startswith("Match finished") and (mm["sa"], mm["sb"]) == (2, 1) and m not in view()["live"])
ok("the set scores are kept", view()["sets"][m] == [[15, 8], [1, 15], [15, 0]])
ok("a played match cannot go live", A(type="livePoint", match=m, side="a").status_code == 400)
ok("standings follow", any(r["p"] == 1 for r in view()["standings"]))
A(type="clearResult", match=m)
ok("clearing the result clears the set scores", m not in view()["sets"])
m2 = T()["matches"][1]["id"]
A(type="livePoint", match=m2, side="a", delta=0); A(type="setResult", match=m2, sa=2, sb=0)
ok("typing a result replaces live scoring", m2 not in view()["live"])
A(type="livePoint", match=m2, side="a", delta=0) 
ok("knockouts not decided cannot go live", A(type="livePoint", match="q1", side="a").status_code == 400)
m3 = T()["matches"][2]["id"]; A(type="livePoint", match=m3, side="a", delta=0); A(type="liveStop", match=m3)
ok("stop live scoring", m3 not in view()["live"])
A(type="livePoint", match=m3, side="a", delta=0); A(type="genFixtures")
ok("new fixtures drop live scores", view()["live"] == {})
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
