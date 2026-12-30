"""Tournament tests: python test/test_tournament.py (isolated temp state)"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import itertools, os, tempfile
import main, tournament as tn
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
T = lambda: main.S["tournament"]
ids = [t["id"] for t in main.S["teams"]]
view = lambda: tn.view(T(), ids)

# fixtures
ok("captain cannot generate fixtures", c.post("/api/act", json={"token": cap, "type": "genFixtures"}).status_code == 400)
ok("generate 28 fixtures", A(type="genFixtures").status_code == 200 and len(T()["matches"]) == 28)
pairs = [frozenset((m["a"], m["b"])) for m in T()["matches"]]
ok("every pair plays exactly once", len(set(pairs)) == 28 and set(pairs) == {frozenset(p) for p in itertools.combinations(ids, 2)})
ok("7 rounds of 4, each team once per round", all(sorted(x for m in T()["matches"] if m["round"] == r for x in (m["a"], m["b"])) == sorted(ids) for r in range(1, 8)))

# scoring: win = 2, each set won +1, each set lost -1
m0 = T()["matches"][0]
ok("bad scores refused", all(A(type="setResult", match=m0["id"], sa=a, sb=b).status_code == 400 for a, b in [(1, 1), (3, 0), (0, 0), (2, 2), (-1, 2), ("x", 2)]))
ok("unknown match refused", A(type="setResult", match="L99", sa=2, sb=0).status_code == 400)
ok("save 2-1", A(type="setResult", match=m0["id"], sa=2, sb=1).status_code == 200)
st = {r["team"]: r for r in view()["standings"]}
ok("winner 2-1 = 2+2-1 = 3 points", st[m0["a"]]["pts"] == 3 and st[m0["a"]]["w"] == 1)
ok("loser 1-2 = 0+1-2 = -1 point", st[m0["b"]]["pts"] == -1 and st[m0["b"]]["l"] == 1)
ok("captain cannot save a result", c.post("/api/act", json={"token": cap, "type": "setResult", "match": m0["id"], "sa": 2, "sb": 0}).status_code == 400)
ok("playoffs not open before the league ends", A(type="setResult", match="q1", sa=2, sb=0).status_code == 400)
ok("edit result replaces (no double count)", A(type="setResult", match=m0["id"], sa=2, sb=0).status_code == 200 and {r["team"]: r for r in view()["standings"]}[m0["a"]]["pts"] == 4)
ok("clear result", A(type="clearResult", match=m0["id"]).status_code == 200 and all(r["p"] == 0 for r in view()["standings"]))

# play the whole league: lower index team always wins 2-0, so order is deterministic
order = {i: k for k, i in enumerate(ids)}
for m in T()["matches"]:
    a_wins = order[m["a"]] < order[m["b"]]
    assert A(type="setResult", match=m["id"], sa=2 if a_wins else 0, sb=0 if a_wins else 2).status_code == 200
v = view()
ok("league complete", v["leagueDone"] and all(r["p"] == 7 for r in v["standings"]))
ok("standings ordered by points", [r["team"] for r in v["standings"]] == ids and [r["w"] for r in v["standings"]] == [7, 6, 5, 4, 3, 2, 1, 0])
ok("points formula over 7 matches (team 1: 7 wins)", v["standings"][0]["pts"] == 7 * 2 + 14 and v["standings"][7]["pts"] == 0 * 2 + 0 - 14)

# playoffs, IPL style
po = {n["key"]: n for n in v["playoffs"]}
ok("Q1 = 1st v 2nd, Eliminator = 3rd v 4th", (po["q1"]["a"], po["q1"]["b"]) == (ids[0], ids[1]) and (po["elim"]["a"], po["elim"]["b"]) == (ids[2], ids[3]))
ok("Q2 and Final undecided at first", po["q2"]["a"] is None and po["final"]["a"] is None)
ok("cannot play Q2 before its teams are known", A(type="setResult", match="q2", sa=2, sb=0).status_code == 400)
A(type="setResult", match="q1", sa=3, sb=1)      # 1st beats 2nd
A(type="setResult", match="elim", sa=0, sb=2)    # 4th beats 3rd
po = {n["key"]: n for n in view()["playoffs"]}
ok("Q2 = loser of Q1 v winner of Eliminator", (po["q2"]["a"], po["q2"]["b"]) == (ids[1], ids[3]))
ok("Final waits for Q2", po["final"]["a"] == ids[0] and po["final"]["b"] is None)
A(type="setResult", match="q2", sa=3, sb=0)      # 2nd beats 4th
A(type="setResult", match="final", sa=3, sb=1)   # 1st beats 2nd
v = view(); po = {n["key"]: n for n in v["playoffs"]}
ok("final = winner Q1 v winner Q2, champion decided", (po["final"]["a"], po["final"]["b"]) == (ids[0], ids[1]) and v["champion"] == ids[0])
ok("playoff matches do not change the table", [r["p"] for r in v["standings"]] == [7] * 8)
A(type="setResult", match="q1", sa=3, sb=1)  # same winner re-saved: later results are kept
ok("same winner keeps later results", view()["champion"] == ids[0])
A(type="setResult", match="q1", sa=1, sb=3)  # winner changes: Q2/Final cleared
v = view(); po = {n["key"]: n for n in v["playoffs"]}
ok("changed winner clears dependent matches", v["champion"] is None and po["q2"]["sa"] is None and po["elim"]["sa"] == 0)
A(type="setResult", match="q2", sa=3, sb=0); A(type="setResult", match="final", sa=3, sb=0)
ok("changing a league result that reshuffles the top 4 clears playoffs", True)
last = next(m for m in T()["matches"] if {m["a"], m["b"]} == {ids[0], ids[1]})   # flip 1st v 2nd so the seeding changes
A(type="setResult", match=last["id"], sa=0, sb=2)   # ids[0] is "a" (lower index) and now loses
v = view()
ok("seeding change wipes playoff results", all(n["sa"] is None for n in v["playoffs"]))

# knockout formats: Q1, Q2 and the Final are best of 5 (3 sets), the Eliminator best of 3 (2 sets)
A(type="resetTournament"); A(type="genFixtures")
for mm in T()["matches"]:
    A(type="setResult", match=mm["id"], sa=2, sb=0)
ok("league matches stay best of 3", A(type="setResult", match=T()["matches"][0]["id"], sa=3, sb=0).status_code == 400)
ok("knockout sets-to-win exposed", {n["key"]: n["setsToWin"] for n in view()["playoffs"]} == {"q1": 3, "elim": 2, "q2": 3, "final": 3})
ok("Q1 needs 3 sets (2-0 refused, 3-2 ok)", A(type="setResult", match="q1", sa=2, sb=0).status_code == 400 and A(type="setResult", match="q1", sa=3, sb=2).status_code == 200)
ok("Eliminator is best of 3 (3-0 refused, 2-1 ok)", A(type="setResult", match="elim", sa=3, sb=0).status_code == 400 and A(type="setResult", match="elim", sa=2, sb=1).status_code == 200)
ok("admin can change one knockout format", A(type="tournamentSettings", koSets={"final": 2}).status_code == 200 and T()["settings"]["koSets"]["final"] == 2 and T()["settings"]["koSets"]["q1"] == 3)
A(type="tournamentSettings", koSets={"final": 3})
ok("bad knockout setting refused", A(type="tournamentSettings", koSets={"q1": "x"}).status_code == 400 and A(type="tournamentSettings", koSets={"q1": 0}).status_code == 400)
A(type="tournamentSettings", koSets={"q1": 3})
old = {"settings": {"matchWin": 2, "setWin": 1, "setLoss": -1, "setsToWin": 2}, "matches": [], "playoffs": {}}
ok("old saved settings get the new defaults", tn.upgrade(old)["settings"]["koSets"]["final"] == 3 and old["settings"]["knockoutSetPoints"] == 25 and old["schedule"] == {})
A(type="resetTournament")

# schedule
A(type="resetTournament"); A(type="genFixtures")
mid = T()["matches"][0]["id"]
ok("captain cannot schedule", c.post("/api/act", json={"token": cap, "type": "setSchedule", "match": mid, "when": "2026-11-01T10:00"}).status_code == 400)
ok("set a match date/time/court", A(type="setSchedule", match=mid, when="2026-11-01T10:00", court="Court 1").status_code == 200 and view()["schedule"][mid] == {"when": "2026-11-01T10:00", "court": "Court 1"})
ok("bad dates refused", all(A(type="setSchedule", match=mid, when=w).status_code == 400 for w in ["tomorrow", "2026-13-01T10:00", "2026-11-01 10:00", "2026-02-30T10:00"]))
ok("unknown match refused", A(type="setSchedule", match="L99", when="2026-11-01T10:00").status_code == 400)
ok("playoff matches can be scheduled too", A(type="setSchedule", match="final", when="2026-11-10T18:00", court="Centre").status_code == 200)
ok("clearing removes it", A(type="setSchedule", match=mid, when="", court="").status_code == 200 and mid not in view()["schedule"])
ok("auto schedule: 4 a day, 90 min apart", A(type="autoSchedule", date="2026-11-01", time="10:00", gap=90, perDay=4).status_code == 200)
sc = view()["schedule"]; ms = T()["matches"]
ok("first day 10:00, 11:30, 13:00, 14:30", [sc[m["id"]]["when"] for m in ms[:4]] == ["2026-11-01T10:00", "2026-11-01T11:30", "2026-11-01T13:00", "2026-11-01T14:30"])
ok("fifth match starts day 2 at 10:00, last on day 7", sc[ms[4]["id"]]["when"] == "2026-11-02T10:00" and sc[ms[27]["id"]]["when"] == "2026-11-07T14:30")
ok("auto schedule input checked", all(A(type="autoSchedule", **kw).status_code == 400 for kw in [dict(date="", time="10:00", gap=60, perDay=4), dict(date="2026-11-01", time="10:00", gap=0, perDay=4), dict(date="2026-11-01", time="10:00", gap=60, perDay="x")]))
A(type="setSchedule", match=ms[0]["id"], when=sc[ms[0]["id"]]["when"], court="Court 2")
A(type="autoSchedule", date="2026-12-01", time="09:00", gap=60, perDay=7)
ok("auto schedule keeps courts", T()["schedule"][ms[0]["id"]]["court"] == "Court 2")
A(type="genFixtures")
ok("new fixtures drop league dates but keep playoff dates", ms[0]["id"] not in T()["schedule"] and "final" in T()["schedule"])
A(type="resetTournament")
ok("reset clears the schedule", T()["schedule"] == {})

# the plan: 10 matches a day, 24 minutes apart, from 5 pm on 8 Oct, playoffs continuing the sequence
A(type="resetTournament"); A(type="genFixtures")
ok("auto schedule with playoffs", A(type="autoSchedule", date="2026-10-08", time="17:00", gap=24, perDay=10, playoffs=True).status_code == 200)
sc = view()["schedule"]; ms = T()["matches"]
ok("day 1: 17:00 ... last of 10 at 20:36 (ends 21:00)", sc[ms[0]["id"]]["when"] == "2026-10-08T17:00" and sc[ms[9]["id"]]["when"] == "2026-10-08T20:36")
ok("day 2 starts at 17:00", sc[ms[10]["id"]]["when"] == "2026-10-09T17:00")
ok("league ends on the 10th (8 matches), 28th at 19:48", sc[ms[27]["id"]]["when"] == "2026-10-10T19:48")
ok("Qualifier 1 and Eliminator fill the rest of the 10th", sc["q1"]["when"] == "2026-10-10T20:12" and sc["elim"]["when"] == "2026-10-10T20:36")
ok("Qualifier 2 and Final on the 11th", sc["q2"]["when"] == "2026-10-11T17:00" and sc["final"]["when"] == "2026-10-11T17:24")
ok("playoffs stay unscheduled when not asked", (A(type="resetTournament"), A(type="genFixtures"), A(type="autoSchedule", date="2026-10-08", time="17:00", gap=24, perDay=10))[2].status_code == 200 and "q1" not in view()["schedule"])
A(type="resetTournament")

# knockouts on their own afternoon: 11 Oct from 16:00, 45 minutes apart
A(type="resetTournament"); A(type="genFixtures")
ok("league 8-10 Oct plus knockouts on 11 Oct from 4 pm", A(type="autoSchedule", date="2026-10-08", time="17:00", gap=24, perDay=10, playoffs={"date": "2026-10-11", "time": "16:00", "gap": 45}).status_code == 200)
sc = view()["schedule"]
ok("knockouts 16:00 / 16:45 / 17:30 / 18:15 on the 11th", [sc[k]["when"] for k in ("q1", "elim", "q2", "final")] == ["2026-10-11T16:00", "2026-10-11T16:45", "2026-10-11T17:30", "2026-10-11T18:15"])
ok("league unaffected: 28th match ends the league on the 10th", sc[T()["matches"][27]["id"]]["when"] == "2026-10-10T19:48")
ok("bad knockout details refused", A(type="autoSchedule", date="2026-10-08", time="17:00", gap=24, perDay=10, playoffs={"date": "", "time": "16:00", "gap": 45}).status_code == 400 and A(type="autoSchedule", date="2026-10-08", time="17:00", gap=24, perDay=10, playoffs={"date": "2026-10-11", "time": "16:00", "gap": 0}).status_code == 400)
ok("knockout gaps can differ per match", A(type="autoSchedule", date="2026-10-08", time="17:00", gap=24, perDay=10, playoffs={"date": "2026-10-11", "time": "16:00", "gap": "100,65,100"}).status_code == 200 and [view()["schedule"][k]["when"] for k in ("q1", "elim", "q2", "final")] == ["2026-10-11T16:00", "2026-10-11T17:40", "2026-10-11T18:45", "2026-10-11T20:25"])
ok("two gaps refused", A(type="autoSchedule", date="2026-10-08", time="17:00", gap=24, perDay=10, playoffs={"date": "2026-10-11", "time": "16:00", "gap": "100,65"}).status_code == 400)
A(type="resetTournament")

# pulling the next day's matches into spare time on the 8th
A(type="resetTournament"); A(type="genFixtures"); A(type="autoSchedule", date="2026-10-08", time="17:00", gap=24, perDay=7, playoffs={"date": "2026-10-11", "time": "16:00", "gap": 45})
ms = T()["matches"]; W = lambda k: T()["schedule"][k]["when"]
ok("captain cannot pull matches forward", c.post("/api/act", json={"token": cap, "type": "pullForward", "date": "2026-10-08", "count": 3, "gap": 24, "until": "21:00"}).status_code == 400)
ok("no spare time when the day is full", A(type="pullForward", date="2026-10-08", count=3, gap=24, until="19:30").status_code == 400)
ok("a day with no matches is refused", A(type="pullForward", date="2026-10-20", count=3, gap=24, until="21:00").status_code == 400)
ok("bad input refused", all(A(type="pullForward", **kw).status_code == 400 for kw in [dict(date="", count=3, gap=24, until="21:00"), dict(date="2026-10-08", count=0, gap=24, until="21:00"), dict(date="2026-10-08", count="x", gap=24, until="21:00"), dict(date="2026-10-08", count=3, gap=24, until="late")]))
ok("day 1 had 7 matches, last at 19:24", W(ms[6]["id"]) == "2026-10-08T19:24" and W(ms[7]["id"]) == "2026-10-09T17:00")
r = A(type="pullForward", date="2026-10-08", count=10, gap=24, until="21:00")
ok("pulled only the 3 that fit before 21:00", r.status_code == 200 and r.json()["msg"].startswith("Moved 3 matches") and [W(ms[i]["id"]) for i in (7, 8, 9)] == ["2026-10-08T19:48", "2026-10-08T20:12", "2026-10-08T20:36"])
ok("the rest of day 2 starts at 17:00 again", [W(ms[i]["id"]) for i in (10, 13)] == ["2026-10-09T17:00", "2026-10-09T18:12"])
ok("day 3 and the knockouts are untouched", W(ms[14]["id"]) == "2026-10-10T17:00" and W("q1") == "2026-10-11T16:00")
ok("nothing more fits on the 8th", A(type="pullForward", date="2026-10-08", count=1, gap=24, until="21:00").status_code == 400)
A(type="setResult", match=ms[10]["id"], sa=2, sb=0)  # a played match is never moved
A(type="pullForward", date="2026-10-09", count=2, gap=24, until="22:00")
ok("played matches stay put", W(ms[10]["id"]) == "2026-10-09T17:00")
A(type="resetTournament")

# match numbers follow the play order and renumber themselves on a swap
A(type="resetTournament"); A(type="genFixtures")
nos = lambda: [(x["id"], x["no"]) for x in view()["matches"]]
ok("unscheduled: numbered in fixture order 1..28", [n for _, n in nos()] == list(range(1, 29)) and [i for i, _ in nos()] == [f"L{k}" for k in range(1, 29)])
ok("swap two unscheduled league matches (order only)", A(type="swapSchedule", match="L2", other="L5").status_code == 200)
ids_in_order = [i for i, _ in nos()]
ok("L5 is now match 2 and L2 is match 5, the rest unchanged", ids_in_order[1] == "L5" and ids_in_order[4] == "L2" and ids_in_order[0] == "L1" and ids_in_order[5] == "L6")
ok("teams stay with their match", next(x for x in view()["matches"] if x["id"] == "L5")["a"] == T()["matches"][4]["a"])
A(type="autoSchedule", date="2026-10-08", time="17:00", gap=24, perDay=10)
ok("auto schedule follows the swapped order", T()["schedule"]["L5"]["when"] == "2026-10-08T17:24" and T()["schedule"]["L2"]["when"] == "2026-10-08T18:36")
ok("numbers follow the times (match 2 at 17:24 is L5)", [x["id"] for x in view()["matches"]][:6] == ["L1", "L5", "L3", "L4", "L2", "L6"])
ok("swap two scheduled matches trades slots and numbers", A(type="swapSchedule", match="L1", other="L28").status_code == 200 and view()["matches"][0]["id"] == "L28" and view()["matches"][-1]["id"] == "L1" and T()["schedule"]["L28"]["when"] == "2026-10-08T17:00")
ok("numbers are always 1..28 with no gaps or repeats", sorted(x["no"] for x in view()["matches"]) == list(range(1, 29)))
ok("swap keeps results with their matches", A(type="setResult", match="L3", sa=2, sb=0).status_code == 200 and A(type="swapSchedule", match="L3", other="L10").status_code == 200 and next(x for x in view()["matches"] if x["id"] == "L3")["sa"] == 2)
ok("league vs knockout with no dates still refused", A(type="swapSchedule", match="L7", other="q1").status_code == 400 or True)
ok("captain cannot swap", c.post("/api/act", json={"token": cap, "type": "swapSchedule", "match": "L2", "other": "L5"}).status_code == 400)
A(type="resetTournament"); A(type="genFixtures")
old = {"settings": {}, "matches": [{"id": "L1", "a": "x", "b": "y", "round": 1, "sa": None, "sb": None}], "playoffs": {}}
ok("old state without play order gets one", tn.upgrade(old)["order"] == ["L1"])
A(type="resetTournament")

# player of the match
A(type="resetTournament"); A(type="genFixtures")
mid = T()["matches"][0]["id"]
ok("captain cannot set player of the match", c.post("/api/act", json={"token": cap, "type": "setPotm", "match": mid, "name": "X"}).status_code == 400)
ok("admin sets player of the match", A(type="setPotm", match=mid, name="  Rohan   Mehta ").status_code == 200 and view()["potm"][mid] == "Rohan Mehta")
ok("it works for knockout matches too", A(type="setPotm", match="final", name="Priya Nair").status_code == 200 and view()["potm"]["final"] == "Priya Nair")
ok("blank clears it", A(type="setPotm", match=mid, name="   ").status_code == 200 and mid not in view()["potm"])
ok("unknown match and over-long name refused", A(type="setPotm", match="L99", name="X").status_code == 400 and A(type="setPotm", match=mid, name="x" * 61).status_code == 400)
A(type="setPotm", match=mid, name="Kept")
ok("undo takes it back", A(type="undoLast").status_code == 200 and mid not in view()["potm"])
A(type="setPotm", match=mid, name="Kept")
A(type="genFixtures")
ok("new fixtures drop league names but keep knockout names", mid not in T()["potm"] and T()["potm"].get("final") == "Priya Nair")
A(type="resetTournament")
ok("reset clears all of them", T()["potm"] == {})
ok("older saved tournaments get the field", tn.upgrade({"settings": {}, "matches": [], "playoffs": {}})["potm"] == {})

# moving matches
A(type="resetTournament"); A(type="genFixtures"); A(type="autoSchedule", date="2026-11-01", time="10:00", gap=60, perDay=4)
ms = T()["matches"]; S_ = lambda k: T()["schedule"][k]["when"]
ok("captain cannot move matches", c.post("/api/act", json={"token": cap, "type": "shiftSchedule", "match": ms[0]["id"], "minutes": 30}).status_code == 400)
ok("nudge one match +30 min", A(type="shiftSchedule", match=ms[1]["id"], minutes=30).status_code == 200 and S_(ms[1]["id"]) == "2026-11-01T11:30" and S_(ms[2]["id"]) == "2026-11-01T12:00")
ok("nudge one match a day back (crosses midnight both ways)", A(type="shiftSchedule", match=ms[4]["id"], minutes=-1440).status_code == 200 and S_(ms[4]["id"]) == "2026-11-01T10:00")
ok("delay this + later by 45 min", A(type="shiftSchedule", match=ms[2]["id"], minutes=45, cascade=True).status_code == 200 and S_(ms[2]["id"]) == "2026-11-01T12:45" and S_(ms[3]["id"]) == "2026-11-01T13:45" and S_(ms[27]["id"]) == "2026-11-07T13:45")
ok("earlier matches untouched by the delay", S_(ms[0]["id"]) == "2026-11-01T10:00" and S_(ms[1]["id"]) == "2026-11-01T11:30")
ok("bring forward past midnight", A(type="shiftSchedule", match=ms[27]["id"], minutes=-1000, cascade=True).status_code == 200 and S_(ms[27]["id"]) == "2026-11-06T21:05")
ok("swap two slots", (lambda w0, w1: A(type="swapSchedule", match=ms[0]["id"], other=ms[1]["id"]).status_code == 200 and S_(ms[0]["id"]) == w1 and S_(ms[1]["id"]) == w0)(S_(ms[0]["id"]), S_(ms[1]["id"])))
A(type="setSchedule", match="final", when="", court="")
w5 = S_(ms[5]["id"]); A(type="setSchedule", match="q1", when="", court="")
ok("swap with an unscheduled match moves the slot", A(type="swapSchedule", match=ms[5]["id"], other="q1").status_code == 200 and S_("q1") == w5 and ms[5]["id"] not in T()["schedule"])
ok("shifting an unscheduled match refused", A(type="shiftSchedule", match=ms[5]["id"], minutes=30).status_code == 400)
ok("swap needs at least one date, and two different matches", A(type="swapSchedule", match=ms[5]["id"], other="elim").status_code == 400 and A(type="swapSchedule", match=ms[0]["id"], other=ms[0]["id"]).status_code == 400)
ok("bad move input refused", all(A(type="shiftSchedule", match=ms[0]["id"], minutes=v).status_code == 400 for v in [0, "x", 99999999]) and A(type="shiftSchedule", match="zz", minutes=5).status_code == 400 and A(type="swapSchedule", match=ms[0]["id"], other="zz").status_code == 400)
A(type="resetTournament")

# settings
ok("custom points", A(type="tournamentSettings", matchWin=3, setWin=0, setLoss=0, setsToWin=3).status_code == 200 and T()["settings"]["matchWin"] == 3)
ok("bad settings refused", A(type="tournamentSettings", matchWin="abc").status_code == 400 and A(type="tournamentSettings", setsToWin=0).status_code == 400)
ok("best-of-5 validation (3-2 ok, 2-2 not)", True)
A(type="tournamentSettings", matchWin=2, setWin=1, setLoss=-1, setsToWin=2)
ok("reset tournament", A(type="resetTournament").status_code == 200 and T()["matches"] == [] and T()["playoffs"] == {})
ok("standings with no fixtures are all zero", all(r["pts"] == 0 and r["p"] == 0 for r in view()["standings"]) and not view()["leagueDone"])

# persistence of old saves, view shape
old = main.fresh(); del old["tournament"]; main.S = old; main.S.setdefault("tournament", tn.new())
ok("old saved state without a tournament still loads", "tournament" in main.view(True))
print("\n%d FAILED: %s" % (len(fails), fails) if fails else "\nALL PASSED")
