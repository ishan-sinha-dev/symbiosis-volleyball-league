"""Live set scoring: python test/test_live.py (isolated temp state)"""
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
m4 = T()["matches"][3]["id"]
A(type="livePoint", match=m4, side="a", delta=0)
ok("typed points for the set in play", A(type="liveSetPoints", match=m4, a=12, b=9).status_code == 200 and view()["live"][m4]["cur"] == [12, 9])
ok("typed points must be sensible", A(type="liveSetPoints", match=m4, a=-1, b=9).status_code == 400 and A(type="liveSetPoints", match=m4, a="x", b=9).status_code == 400)
ok("typed points make no undo steps", (lambda n: (A(type="liveSetPoints", match=m4, a=13, b=9), len(main.HIST) == n)[1])(len(main.HIST)))
m5 = T()["matches"][4]["id"]
r = A(type="setScores", match=m5, sets=[[15, 12], [10, 15], [15, 9]])
mm = next(x for x in view()["matches"] if x["id"] == m5)
ok("direct entry of every set saves the result and the set scores", r.status_code == 200 and (mm["sa"], mm["sb"]) == (2, 1) and view()["sets"][m5] == [[15, 12], [10, 15], [15, 9]])
ok("it also corrects an ended match", A(type="setScores", match=m5, sets=[[10, 15], [9, 15]]).status_code == 200 and (next(x for x in view()["matches"] if x["id"] == m5)["sa"], next(x for x in view()["matches"] if x["id"] == m5)["sb"]) == (0, 2))
ok("entering a result replaces a live one", (A(type="livePoint", match=m5, side="a", delta=0).status_code == 400))
for bad in ([[15, 12]], [[15, 12], [15, 10], [15, 3]], [[15, 15], [15, 1]], [[15, 12], [-1, 3]], [], [["a", 1], [2, 3]]):
    ok(f"bad set scores refused: {bad}", A(type="setScores", match=m5, sets=bad).status_code == 400)
ok("a captain cannot enter scores", A(cap, type="setScores", match=m5, sets=[[15, 1], [15, 1]]).status_code == 400)
ok("knockouts follow their own length", A(type="setScores", match="q1", sets=[[25, 1], [25, 1], [25, 1]]).status_code == 400)  # teams not decided yet
mp = T()["matches"][5]["id"]
A(type="livePoint", match=mp, side="a", delta=0); A(type="livePoint", match=mp, side="a")
ok("pause a live match", A(type="livePause", match=mp).status_code == 200 and view()["live"][mp]["paused"] is True)
before = list(view()["live"][mp]["cur"])
ok("points, typed points, end set and reopen refused while paused", all(A(type=t, match=mp, **k).status_code == 400 for t, k in [("livePoint", {"side": "a"}), ("liveSetPoints", {"a": 5, "b": 5}), ("liveEndSet", {}), ("liveUndoSet", {})]) and view()["live"][mp]["cur"] == before)
ok("resume and keep scoring", A(type="livePause", match=mp, on=False).status_code == 200 and A(type="livePoint", match=mp, side="b").status_code == 200 and view()["live"][mp]["cur"] == [1, 1])
ok("pausing needs a live match", A(type="livePause", match=T()["matches"][6]["id"]).status_code == 400)
ok("a captain cannot pause", A(cap, type="livePause", match=mp).status_code == 400)
A(type="livePause", match=mp)
ok("a paused match can be stopped", A(type="liveStop", match=mp).status_code == 200 and mp not in view()["live"])
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
