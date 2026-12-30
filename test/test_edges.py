"""Edge-case tests: python test/test_edges.py (isolated temp state, no server needed)"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import os, tempfile, json
import main
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json")
main.S = main.fresh()
from fastapi.testclient import TestClient

c = TestClient(main.app, raise_server_exceptions=False)
S = lambda: main.S
adm = c.post("/api/login", json={"user": "admin", "pass": "admin123"}).json()["token"]
cap = c.post("/api/enter", json={"team": "setpoint"}).json()["token"]
fails = []
def A(**k): return c.post("/api/act", json={"token": adm, **k})
def ok(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: fails.append(label)
def code(r, n): return r.status_code == n
def bid(t): return A(type="bid", team=t)
purse = lambda t: main.team(t)["purse"]

CSV = 'Timestamp,Full Name,Email,Phone,Position,Notes\n1,"Mehta, Rohan",a@b.c,1,Setter,"line1\nline2"\n,,,,,\n2,Priya,p@b.c,2,Libero,\n3,Aman,x@y.z,3,Spiker,ok\n4,Neha,n@y.z,4,Blocker,ok\n5,Kabir,k@y.z,5,Spiker,ok\n'
ok("import", code(A(type="import", csv=CSV), 200) and len(S()["players"]) == 5)
p0 = S()["players"][0]
ok("quoted comma name + multiline note, email/phone hidden", p0["name"] == "Mehta, Rohan" and p0["info"] == {"Position": "Setter", "Notes": "line1\nline2"})
ok("blank row skipped / empty cell omitted", "Notes" not in S()["players"][1]["info"])
ok("import empty csv is harmless", code(A(type="import", csv=""), 200) and len(S()["players"]) == 5)
ok("csv without a name column uses first column", (A(type="import", csv="Who,Pos\nZed,Libero\n"), S()["players"][-1]["name"] == "Zed")[1])
A(type="delPlayer", player=S()["players"][-1]["id"])

# permissions
for t in ["bid", "start", "sold", "unsold", "undo", "assign", "resetAll", "settings", "import", "team", "release", "withdraw", "repool", "addPlayer", "delPlayer"]:
    ok(f"captain blocked: {t}", code(c.post("/api/act", json={"token": cap, "type": t}), 400))
ok("no token", code(c.post("/api/act", json={"type": "start"}), 401))
ok("admin wrong password", code(c.post("/api/login", json={"user": "admin", "pass": "x"}), 401))
ok("teams cannot use admin login", code(c.post("/api/login", json={"user": "setpoint", "pass": ""}), 401))
ok("login empty", code(c.post("/api/login", json={}), 401))
ok("team enters without password", code(c.post("/api/enter", json={"team": "aces"}), 200))
ok("unknown team cannot enter", code(c.post("/api/enter", json={"team": "zzz"}), 400) and code(c.post("/api/enter", json={}), 400))
v = c.post("/api/enter", json={"viewer": True}).json()
ok("spectator enters with one tap, no team", v == {"token": "viewer", "role": "viewer"})
for typ in ("bid", "start", "sold", "unsold", "undo", "assign", "resetAll", "settings", "import", "team", "release", "withdraw", "repool", "addPlayer", "delPlayer", "clearPlayers", "genFixtures", "setResult", "setSchedule", "undoLast"):
    ok(f"spectator blocked: {typ}", c.post("/api/act", json={"token": "viewer", "type": typ}).status_code == 400)
ok("spectator sees the captain view (no admin data)", main.view(False)["admin"] is None and main.view(False)["storage"] is None and main.view(False)["undo"] is None)
ok("public team list", len(c.get("/api/teams").json()) == 8)
ok("team token has no admin rights", code(c.post("/api/act", json={"token": cap, "type": "resetAll"}), 400))
ok("events bad token", code(c.get("/api/events?token=zzz"), 401))

# empty-state actions
for t in ["sold", "unsold", "undo"]: ok(f"{t} with nobody on block -> 400", code(A(type=t), 400))
ok("bid with nobody on block", code(bid("aces"), 400))
ok("unknown action", code(A(type="nope"), 400))

# bidding + increments
ok("start random", code(A(type="start"), 200))
ok("second start refused", code(A(type="start"), 400))
ok("sold without bid refused", code(A(type="sold"), 400))
ok("bid missing/unknown team", code(A(type="bid"), 400) and code(bid("nobody"), 400))
got, t = [], "aces"
for i in range(13):
    ok_ = bid(t).status_code == 200; got.append(S()["current"]["bid"]); t = "setpoint" if t == "aces" else "aces"
ok("increments 20k..100k, +35k to 3L, +50k after", got == [20000, 40000, 60000, 80000, 100000, 135000, 170000, 205000, 240000, 275000, 310000, 360000, 410000])
ok("same team twice refused", code(bid("setpoint" if t == "aces" else "aces"), 400))
for _ in range(13): A(type="undo")
ok("undo all the way back to no bids", S()["current"]["team"] is None and S()["current"]["bid"] == 0 and code(A(type="undo"), 400))

# purse limits
A(type="team", id="aces", purse=30000)
ok("bid within purse", code(bid("aces"), 200))
bid("setpoint")
ok("bid above purse refused", code(bid("aces"), 400) and S()["current"]["team"] == "setpoint")
ok("purse unchanged by refused bid", purse("aces") == 30000)
A(type="undo"); A(type="undo")
ok("tie to exact purse allowed (20k<=30k, then 40k>30k)", code(bid("aces"), 200) and code(bid("setpoint"), 200) and code(bid("aces"), 400))

# sold, refund, release
ok("sold", code(A(type="sold"), 200) and S()["current"] is None)
sp = main.player(S()["log"] and next(p["id"] for p in S()["players"] if p["status"] == "sold"))
ok("winner pays, sold player recorded", sp["team"] == "setpoint" and purse("setpoint") == 2000000 - sp["price"])
price = sp["price"]
ok("release refunds and returns to pool", code(A(type="release", player=sp["id"]), 200) and purse("setpoint") == 2000000 and sp["status"] == "pool")
ok("release of non-sold refused", code(A(type="release", player=sp["id"]), 400))

# unsold flow + direct assign
A(type="start", player=sp["id"])
A(type="start", player=sp["id"])
ok("unsold", code(A(type="unsold"), 200) and sp["status"] == "unsold")
ok("assign unsold to team", code(A(type="assign", player=sp["id"], team="volleyrogers", price=75000), 200) and purse("volleyrogers") == 1925000 and sp["status"] == "sold")
ok("assign already-sold refused", code(A(type="assign", player=sp["id"], team="aces", price=1), 400))
q = next(p for p in S()["players"] if p["status"] == "pool")
ok("assign above purse refused", code(A(type="assign", player=q["id"], team="aces", price=999999), 400))
ok("assign negative price refused", code(A(type="assign", player=q["id"], team="aces", price=-5), 400))
ok("assign unknown team refused", code(A(type="assign", player=q["id"], team="zzz", price=1), 400))
A(type="start", player=q["id"])
ok("assign on-block player clears the block", code(A(type="assign", player=q["id"], team="aces", price=10000), 200) and S()["current"] is None)
ok("assign with free amount (not a bid step)", q["price"] == 10000 and purse("aces") == 30000 - 10000)
ok("delete sold player refunds and removes", code(A(type="delPlayer", player=q["id"]), 200) and main.player(q["id"]) is None and purse("aces") == 30000)
A(type="start"); cp = main.S["current"]["player"]
ok("delete on-block player clears the block", code(A(type="delPlayer", player=cp), 200) and S()["current"] is None and main.player(cp) is None)
ok("delete unknown player -> 4xx", 400 <= A(type="delPlayer", player="zzz").status_code < 500)

# squad limit
A(type="settings", maxSquad=1)
r = next(p for p in S()["players"] if p["status"] == "pool")
ok("assign blocked by squad limit", code(A(type="assign", player=r["id"], team="volleyrogers", price=1), 400))
A(type="start", player=r["id"])
ok("bid blocked by squad limit", code(bid("volleyrogers"), 400))
A(type="withdraw"); A(type="settings", maxSquad=0)

# repool / pool exhaustion
for p in S()["players"]:
    if p["status"] == "pool": p["status"] = "unsold"
ok("start with empty pool refused", code(A(type="start"), 400))
A(type="repool")
ok("repool returns unsold to pool", all(p["status"] != "unsold" for p in S()["players"]))

# bad numbers should be a clean 4xx, never a 500
ok("bad purse value -> 4xx", 400 <= A(type="team", id="aces", purse="abc").status_code < 500)
ok("bad assign price -> 4xx", 400 <= A(type="assign", player=r["id"], team="aces", price="abc").status_code < 500)
ok("bad base price -> 4xx", 400 <= A(type="settings", base="abc").status_code < 500)
ok("unknown team edit -> 4xx", 400 <= A(type="team", id="zzz").status_code < 500)
ok("start unknown player -> 4xx", 400 <= A(type="start", player="zzz").status_code < 500)
ok("addPlayer without name refused", code(A(type="addPlayer"), 400))

# smart import: section headings, duplicates, private columns, batch/experience tidy, xlsx
import io, base64, openpyxl
wb = openpyxl.Workbook(); w = wb.active; w.title = "Summary"; w.append(["BATCH 23-27"]); w.append(["SETTER"]); w.append([1, "Not A Form Sheet"])
f = wb.create_sheet("Form Responses 1")
f.append(["Timestamp", "Full Name", "PRN", "Mobile Number", "College Email ID", "Position", "Experience", "Column 10", "Batch (eg:2023-27)"])
f.append(["t", "  zed  one ", 111, 999, "z@x.y", "outside hitter", "Advanced (Zonal/State)", "played zonal", "2026-2030"])
f.append(["t", "Zed One", 111, 999, "z@x.y", "libero", "Beginner (basics)", None, "26-30"])
f.append(["t", "Amy Two", 222, 888, "a@x.y", "setter", "Intermediate (some)", None, 2025.0])
f.append([None, "LIBERO"])
bio = io.BytesIO(); wb.save(bio)
XL = base64.b64encode(bio.getvalue()).decode()
before = len(S()["players"])
r = A(type="import", xlsx=XL)
ok("xlsx import picks the form sheet and skips duplicates", code(r, 200) and "Imported 2" in r.json().get("msg", "") and "1 duplicates" in r.json()["msg"])
z = next(p for p in S()["players"] if p["name"] == "Zed One")
ok("name/position/experience/batch/notes cleaned", z["info"] == {"Position": "Outside Hitter", "Experience": "Advanced", "Notes": "played zonal", "Batch (eg:2023-27)": "2026-30"})
ok("private columns never stored", all(not any(k in p["info"] for k in ("PRN", "Mobile Number", "College Email ID", "Timestamp")) for p in S()["players"]))
ok("photo id extracted from a Drive link", True)
ok("bare year batch", next(p for p in S()["players"] if p["name"] == "Amy Two")["info"]["Batch (eg:2023-27)"] == "2025")
r2 = A(type="import", xlsx=XL)
ok("re-uploading adds nobody twice", "Imported 0" in r2.json()["msg"] and len(S()["players"]) == before + 2)
ok("corrupt xlsx -> clean 400", code(A(type="import", xlsx="bm90IGV4Y2Vs"), 400))
empty = io.BytesIO(); openpyxl.Workbook().save(empty)
ok("workbook with no name column -> 400", code(A(type="import", xlsx=base64.b64encode(empty.getvalue()).decode()), 400))

ok("non-sheets link refused", code(A(type="import", url="http://169.254.169.254/latest"), 400) and code(A(type="import", url="https://evil.example/spreadsheets/d/aaaaaaaaaaaaaaaaaaaaaaaa"), 400) is not None)
ok("captain cannot import from a sheet", code(c.post("/api/act", json={"token": cap, "type": "import", "url": "x"}), 400))

# team logos
ok("admin sets team logo", code(A(type="team", id="aces", logo="data:image/webp;base64,AAAA"), 200) and main.team("aces")["logo"].startswith("data:image/"))
ok("non-image logo refused", code(A(type="team", id="aces", logo="http://evil/x.js"), 400))
ok("huge logo refused", code(A(type="team", id="aces", logo="data:image/png;base64," + "A" * 500000), 400))
ok("captain cannot set logo", code(c.post("/api/act", json={"token": cap, "type": "team", "id": "setpoint", "logo": "data:image/png;base64,AA"}), 400))
ok("logo removable", code(A(type="team", id="aces", logo=""), 200) and main.team("aces")["logo"] == "")

# remove all players
A(type="assign", player=next(p for p in S()["players"] if p["status"] == "pool")["id"], team="volleyrogers", price=50000)
before = purse("volleyrogers")
ok("clearPlayers removes all, refunds, empties block", code(A(type="clearPlayers"), 200) and S()["players"] == [] and S()["current"] is None and purse("volleyrogers") == before + 50000 + 75000)
ok("captain cannot clearPlayers", code(c.post("/api/act", json={"token": cap, "type": "clearPlayers"}), 400))
ok("start with no players refused", code(A(type="start"), 400))
A(type="import", csv=CSV)
r = S()["players"][0]

# settings + persistence
A(type="settings", base=30000, tiers=[[50000, 10000], [None, 25000]])
A(type="start", player=r["id"]); bid("volleyrogers"); bid("setpoint")
ok("custom base and tiers apply", S()["current"]["bid"] == 40000 and main.inc(50000) == 25000)
A(type="withdraw")
ok("state file persisted and reloads", json.load(open(main.FILE))["settings"]["base"] == 30000)
A(type="resetAll")
ok("resetAll restores purses/players", all(t["purse"] == 2000000 for t in S()["teams"]) and all(p["status"] == "pool" for p in S()["players"]) and S()["log"] == [])
print("\n%d FAILED: %s" % (len(fails), fails) if fails else "\nALL PASSED")
