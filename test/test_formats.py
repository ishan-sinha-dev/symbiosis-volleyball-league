"""Playoff format tests: python test/test_formats.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import tournament as tn
fails = []
def ok(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: fails.append(label)

def played(n, fmt):
    ids = [f"t{i}" for i in range(n)]
    T = tn.new(); tn.update_settings(T, format=fmt)
    T["matches"] = tn.fixtures(ids); T["order"] = [m["id"] for m in T["matches"]]
    for m in T["matches"]:  # lower index always wins 2-0, so the table order is t0, t1, t2...
        tn.set_result(T, ids, m["id"], 2, 0) if ids.index(m["a"]) < ids.index(m["b"]) else tn.set_result(T, ids, m["id"], 0, 2)
    return T, ids
keys = lambda T, ids: [n["key"] for n in tn.view(T, ids)["playoffs"]]

T, ids = played(8, "ipl")
ok("ipl: 4 matches, top 4", keys(T, ids) == ["q1", "elim", "q2", "final"] and tn.view(T, ids)["qualify"] == 4)
T, ids = played(6, "semis"); po = {n["key"]: n for n in tn.view(T, ids)["playoffs"]}
ok("semis: 1v4 and 2v3 then final", keys(T, ids) == ["q1", "elim", "final"] and (po["q1"]["a"], po["q1"]["b"], po["elim"]["a"], po["elim"]["b"]) == ("t0", "t3", "t1", "t2"))
tn.set_result(T, ids, "q1", 3, 0); tn.set_result(T, ids, "elim", 2, 1)
po = {n["key"]: n for n in tn.view(T, ids)["playoffs"]}
ok("semis winners meet in the final", (po["final"]["a"], po["final"]["b"]) == ("t0", "t1"))
tn.set_result(T, ids, "final", 3, 2)
ok("semis champion", tn.view(T, ids)["champion"] == "t0")
try: tn.set_result(T, ids, "q2", 3, 0); ok("inactive match refused", False)
except ValueError: ok("inactive match refused", True)
T, ids = played(5, "final"); po = tn.view(T, ids)
ok("final only: top 2 play, 2 qualify", keys(T, ids) == ["final"] and po["qualify"] == 2 and (po["playoffs"][0]["a"], po["playoffs"][0]["b"]) == ("t0", "t1"))
T, ids = played(3, "ipl")
ok("3 teams fall back to a straight final", tn.view(T, ids)["format"] == "final" and keys(T, ids) == ["final"])
T, ids = played(8, "ipl"); tn.set_result(T, ids, "q1", 3, 0)
tn.update_settings(T, format="semis")
ok("changing format clears playoff results", T["playoffs"] == {} and tn.view(T, ids)["format"] == "semis")
try: tn.update_settings(T, format="bogus"); ok("bad format refused", False)
except ValueError: ok("bad format refused", True)
tn.auto_schedule(T, "2026-10-11", "16:00", 30, 10, {"date": "2026-10-12", "time": "16:00", "gap": "90"})
ok("knockout schedule covers only the active matches", [k for k in T["schedule"] if k in tn.DEPENDS] == ["q1", "elim", "final"])
tn.update_settings(T, format="final")
ok("dropping matches removes their dates", [k for k in T["schedule"] if k in tn.DEPENDS] == ["final"])
ids = [f"t{i}" for i in range(8)]
T = tn.new(); T["matches"] = tn.fixtures(ids)
ok("no table yet: slots empty", all(n["a"] is None and not n["provisional"] for n in tn.view(T, ids)["playoffs"]))
m = T["matches"][0]; tn.set_result(T, ids, m["id"], 2, 0)
po = tn.view(T, ids)["playoffs"]
ok("mid-league: slots follow the live table, marked provisional", po[0]["a"] == m["a"] and po[0]["provisional"] and po[1]["a"] is not None)
try: tn.set_result(T, ids, "q1", 3, 0); ok("no knockout result while provisional", False)
except ValueError: ok("no knockout result while provisional", True)
T, ids = played(8, "ipl")
ok("league done: final seeds, not provisional", not any(n["provisional"] for n in tn.view(T, ids)["playoffs"]))
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
