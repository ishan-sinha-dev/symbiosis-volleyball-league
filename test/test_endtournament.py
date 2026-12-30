"""Ending and reopening the tournament: python test/test_endtournament.py (isolated temp state)"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import tempfile, time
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

ok("a new tournament is open", T()["endedAt"] is None and main.view(False)["tournament"]["endedAt"] is None)
ok("there is nothing to end before the fixtures exist", A(type="endTournament").status_code == 400 and T()["endedAt"] is None)
A(type="genFixtures"); first = T()["matches"][0]["id"]
A(type="setResult", match=first, sa=2, sb=0)
ok("a captain cannot end the tournament", A(cap, type="endTournament").status_code == 400 and T()["endedAt"] is None)
second = T()["matches"][1]["id"]
A(type="livePoint", match=second, side="a", delta=1)
ok("not while a match is being scored live", A(type="endTournament").status_code == 400 and T()["endedAt"] is None)
A(type="liveStop", match=second)
t0 = int(time.time())
r = A(type="endTournament")
ok("the admin ends the tournament and the time is recorded", r.status_code == 200 and t0 <= T()["endedAt"] <= t0 + 5)
ok("everyone is told when it ended", main.view(False)["tournament"]["endedAt"] == T()["endedAt"])
main.EVENTS[main._cur_id()] = main.S                             # the first screen reads the event list, as on the live server
ok("the first screen is told the event has ended", c.get("/api/event-list").json()[0]["ended"] == T()["endedAt"])
ok("it cannot be ended twice", A(type="endTournament").status_code == 400)
for typ, kw in [("setResult", {"match": second, "sa": 2, "sb": 1}), ("clearResult", {"match": first}), ("setPotm", {"match": first, "name": "X"}), ("genFixtures", {}),
                ("resetTournament", {}), ("autoSchedule", {"start": "2026-10-08T17:00", "minutes": 20, "perDay": 10}), ("livePoint", {"match": second, "side": "a", "delta": 1}),
                ("setBye", {"match": second, "side": "a"}), ("tournamentSettings", {"matchWin": 3})]:
    r = A(type=typ, **kw)
    ok(f"ended: {typ} refused", r.status_code == 400 and "ended" in r.text)
ok("ended: the saved result is untouched", T()["matches"][0]["sa"] == 2 and T()["matches"][1]["sa"] is None and len(T()["matches"]) == 28)
ok("ended: the auction and players can still be managed", A(type="addPlayer", name="Late").status_code == 200)
ok("a captain cannot reopen it", A(cap, type="reopenTournament").status_code == 400 and T()["endedAt"])
ok("the admin reopens it", A(type="reopenTournament").status_code == 200 and T()["endedAt"] is None and A(type="setResult", match=second, sa=2, sb=1).status_code == 200)
ok("after reopening, the first screen shows it as running again", c.get("/api/event-list").json()[0]["ended"] is None)
ok("reopening an open tournament is refused", A(type="reopenTournament").status_code == 400)
A(type="endTournament"); A(type="undoLast")
ok("Undo takes back ending the tournament", T()["endedAt"] is None)

# the admin can give the date and time it really ended (a tournament closed some time after the event)
import calendar
oct11 = calendar.timegm((2026, 10, 11, 13, 0, 0))                # 11 Oct 2026, 18:30 India time
A(type="reopenTournament") if T()["endedAt"] else None
real_now = time.time; time.time = lambda: real_now() + 400 * 86400  # pretend today is well after the event
r = A(type="endTournament", at=oct11)
ok("ended with a chosen earlier date", r.status_code == 200 and T()["endedAt"] == oct11 and main.view(False)["tournament"]["endedAt"] == oct11)
A(type="reopenTournament")
ok("a date in the future is refused", A(type="endTournament", at=int(time.time()) + 86400).status_code == 400 and T()["endedAt"] is None)
ok("nonsense dates are refused", A(type="endTournament", at="soon").status_code == 400 and A(type="endTournament", at=5).status_code == 400 and T()["endedAt"] is None)
t1 = int(time.time())
ok("with no date given, it ends now", A(type="endTournament", at="").status_code == 200 and t1 <= T()["endedAt"] <= t1 + 5)
time.time = real_now
A(type="reopenTournament"); A(type="resetTournament")
ok("a reset leaves the tournament open", T()["endedAt"] is None and T()["matches"] == [])
import tournament as tn
ok("a tournament saved before this feature loads as open", tn.upgrade({"matches": []})["endedAt"] is None)
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
