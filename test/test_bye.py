"""Bye: python test/test_bye.py (isolated temp state)"""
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
view = lambda: main.view(False)["tournament"]
row = lambda t: next(r for r in view()["standings"] if r["team"] == t)
A(type="genFixtures"); m = view()["matches"][0]
ok("captain cannot give a bye", A(cap, type="setBye", match=m["id"], side="a").status_code == 400)
ok("bye for team A", A(type="setBye", match=m["id"], side="a").status_code == 200)
w, l = row(m["a"]), row(m["b"])
ok("winner: one match won, match-win points only, no set points", (w["p"], w["w"], w["l"], w["sw"], w["sl"], w["pts"]) == (1, 1, 0, 0, 0, 2))
ok("other team: a loss, no set penalty, but -5 for losing to a bye", (l["p"], l["w"], l["l"], l["sw"], l["sl"], l["pts"]) == (1, 0, 1, 0, 0, -5))
ok("the match shows as played with the bye flag", view()["matches"][0]["bye"] is True and view()["matches"][0]["sa"] is not None)
A(type="setBye", match=m["id"], side="b")
ok("the bye can be switched to the other team", row(m["b"])["pts"] == 2 and row(m["a"])["pts"] == -5)
A(type="tournamentSettings", byeLoss=-3)
ok("the penalty is a setting", row(m["a"])["pts"] == -3)
A(type="tournamentSettings", byeLoss=-5)
A(type="setResult", match=m["id"], sa=2, sb=1)
ok("a typed result replaces the bye and counts sets", "bye" not in view()["matches"][0] and row(m["a"])["pts"] == 2 + 2 - 1 and row(m["a"])["sw"] == 2)
A(type="setBye", match=m["id"], side="a"); A(type="clearResult", match=m["id"])
ok("clearing removes the bye", "bye" not in view()["matches"][0] and row(m["a"])["p"] == 0)
ok("bad side refused", A(type="setBye", match=m["id"], side="x").status_code == 400)
ok("no bye for knockouts", A(type="setBye", match="q1", side="a").status_code == 400)
ok("the bye can be undone", (A(type="setBye", match=m["id"], side="a"), A(type="undoLast").status_code, view()["matches"][0]["sa"])[2] is None)
import tournament as tn
ok("a state saved with the old -2 moves to -5", tn.upgrade({"settings": {"byeLoss": -2}, "matches": []})["settings"]["byeLoss"] == -5 and tn.upgrade({"settings": {"byeLoss": -3}, "matches": []})["settings"]["byeLoss"] == -3)
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
