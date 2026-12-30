"""Push unplayed matches to the next day: python test/test_postpone.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import tournament as tn
fails = []
def ok(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: fails.append(label)
def setup():
    ids = [f"t{i}" for i in range(8)]
    T = tn.new(); T["matches"] = tn.fixtures(ids); T["order"] = [m["id"] for m in T["matches"]]
    tn.auto_schedule(T, "2026-10-08", "17:00", 24, 10, {"date": "2026-10-11", "time": "16:00", "gap": "100,65,100"})
    return T, ids
day = lambda T, d: [k for _, k in sorted((v["when"], k) for k, v in T["schedule"].items() if k not in tn.DEPENDS and v["when"].startswith(d))]
T, ids = setup()
d1, d2 = day(T, "2026-10-08"), day(T, "2026-10-09")
for k in d1[:3]: tn.set_result(T, ids, k, 2, 0)           # only 3 of day 1 were played
n, to = tn.postpone_day(T, "2026-10-08")
ok("7 unplayed matches pushed to the next day", n == 7 and to == "2026-10-09" and len(day(T, "2026-10-08")) == 3)
nd = day(T, "2026-10-09")
ok("they come first on the next day, then its own matches", nd == d1[3:] + d2 and len(nd) == 17)
ok("they start where the next day started, 24 minutes apart", T["schedule"][d1[3]]["when"] == "2026-10-09T17:00" and T["schedule"][d1[4]]["when"] == "2026-10-09T17:24")
ok("the day's own matches slid later by 7 x 24 minutes", T["schedule"][d2[0]]["when"] == "2026-10-09T19:48")
ok("played matches stayed", all(T["schedule"][k]["when"].startswith("2026-10-08") for k in d1[:3]))
ok("match numbers follow", [m["id"] for m in tn.numbered(T)][:10] == d1[:3] + d1[3:])
T, ids = setup()
try: tn.postpone_day(T, "2026-10-10", "2026-10-11"); ok("a day with knockouts is refused as target", False)
except ValueError: ok("a day with knockouts is refused as target", True)
for k in day(T, "2026-10-08"): tn.set_result(T, ids, k, 2, 0)
try: tn.postpone_day(T, "2026-10-08"); ok("nothing to push when all played", False)
except ValueError: ok("nothing to push when all played", True)
try: tn.postpone_day(T, "2026-10-09", "2026-10-09"); ok("same day refused", False)
except ValueError: ok("same day refused", True)
T, ids = setup()
n, to = tn.postpone_day(T, "2026-10-10", "2026-10-12", 30)
ok("an empty target day gets them at the same time of day, custom gap", to == "2026-10-12" and T["schedule"][day(T, "2026-10-12")[0]]["when"] == "2026-10-12T17:00" and n == len(day(T, "2026-10-12")))
# undo an accidental push: the push of day 2 moved its matches onto day 3; move_first brings the same matches back
T, ids = setup()
orig = {k: dict(v) for k, v in T["schedule"].items()}
tn.postpone_day(T, "2026-10-09")
d2 = [k for k, v in orig.items() if k not in tn.DEPENDS and v["when"].startswith("2026-10-09")]
n = tn.move_first(T, "2026-10-10", len(d2), "2026-10-09")
ok("moving the pushed matches back restores day 2 exactly", n == len(d2) and all(T["schedule"][k]["when"] == orig[k]["when"] for k in d2))
ok("and day 3 starts at its usual time again", all(T["schedule"][k]["when"] == orig[k]["when"] for k in orig if k not in tn.DEPENDS))
ok("knockouts untouched", all(T["schedule"][k]["when"] == orig[k]["when"] for k in tn.DEPENDS))
T, ids = setup()
tn.set_result(T, ids, day(T, "2026-10-08")[0], 2, 0)
n = tn.move_first(T, "2026-10-08", 3, "2026-10-12")
ok("played matches can be moved too, onto an empty day at the same time of day", n == 3 and day(T, "2026-10-12")[0] == day(T, "2026-10-12")[0] and T["schedule"][day(T, "2026-10-12")[0]]["when"] == "2026-10-12T17:00")
ok("the rest of the source day moved up", T["schedule"][day(T, "2026-10-08")[0]]["when"] == "2026-10-08T17:00" and len(day(T, "2026-10-08")) == 7)
for args in [("2026-10-08", 0, "2026-10-09"), ("2026-10-08", 99, "2026-10-09"), ("2026-10-08", 2, "2026-10-08"), ("2026-10-08", 2, "2026-10-11"), ("nope", 2, "2026-10-09"), ("2026-10-08", "x", "2026-10-09")]:
    try: tn.move_first(T, *args); ok(f"bad move refused: {args}", False)
    except ValueError: ok(f"bad move refused: {args}", True)
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
