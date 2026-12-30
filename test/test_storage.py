"""Saving to the database with a stand-in connection: python test/test_storage.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import json, tempfile, time, main
from fastapi.testclient import TestClient

db = {}          # row id -> saved data, standing in for the auction_state table
delay = [0]      # seconds each statement takes, to imitate a slow database
broken = [None]  # set to an error to imitate the database being unreachable
def fake_pg(sql, **p):
    if broken[0]: raise broken[0]
    time.sleep(delay[0])
    if sql.startswith("select data"): return [[json.loads(json.dumps(db[p["id"]]))]] if p["id"] in db else []
    if sql.startswith("insert into auction_state"): db[p["id"]] = json.loads(p["data"]); return None   # insert, or replace the row with that id
    if sql.startswith("delete from auction_state"): db.pop(p["id"], None); return None
    raise AssertionError("unexpected SQL: " + sql)
def on(): main.DB_URL, main._pg = "postgresql://user:secret@host/db", fake_pg
def off(): main.DB_URL = ""
on()

assert main.load() is None                      # empty table -> app starts fresh
main.S = main.fresh(); main.S["players"].append({"id": "p1", "name": "A"}); main.save()
assert main.load()["players"][0]["name"] == "A" # survives a "restart"
main.S["players"].clear(); main.save(); assert main.load()["players"] == []   # a save replaces the row, it does not add another
broken[0] = OSError("network down")
main.save()                                     # save failure must not crash the action
try: main.load(); raise SystemExit("load failure must stop startup")
except OSError: pass
assert main.SAVE_ERROR and "network down" in main.SAVE_ERROR   # the failure is visible, not silent
broken[0] = None
main.save(); assert main.SAVE_ERROR == ""                       # and clears once saving works again

# a database that can be reached but not written: startup must refuse, not run and lose data
broken[0] = RuntimeError("permission denied for table auction_state")
try: main.check_storage(); raise SystemExit("an unwritable database must stop startup")
except RuntimeError as e: assert "NOT written" in str(e) and "DATABASE_URL" in str(e) and "secret" not in str(e)
broken[0] = None; main.check_storage()                          # a correct setup starts fine

# Render without a database would lose data on every restart
off()
os.environ["RENDER"] = "true"
try: main.check_storage(); raise SystemExit("Render without a database must stop startup")
except RuntimeError as e: assert "DATABASE_URL" in str(e)
del os.environ["RENDER"]; main.check_storage()                  # local file mode is fine elsewhere

# health endpoint
h = TestClient(main.app).get("/api/health").json(); assert h["storage"].startswith("file") and h["saveError"] is None
print("storage ok")

# a bid or a sale must not wait for the database: the action answers at once and the save follows in the background
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json"); main.S = main.fresh(); db.clear()
on(); delay[0] = 0.5
c = TestClient(main.app)
adm = c.post("/api/login", json={"user": "admin", "pass": "admin123"}).json()["token"]
t0 = time.time()
assert c.post("/api/act", json={"token": adm, "type": "addPlayer", "name": "Fast One"}).status_code == 200
assert c.post("/api/act", json={"token": adm, "type": "addPlayer", "name": "Fast Two"}).status_code == 200
assert time.time() - t0 < 0.4, "actions waited for the database"
main.flush(); assert [p["name"] for p in db[1]["players"]] == ["Fast One", "Fast Two"]   # and nothing is lost: the newest state is what gets written
broken[0] = OSError("network down")
c.post("/api/act", json={"token": adm, "type": "addPlayer", "name": "Three"}); main.flush()
assert "network down" in main.SAVE_ERROR                         # a background failure is still reported
broken[0] = None; delay[0] = 0
main.save(); assert main.SAVE_ERROR == "" and len(db[1]["players"]) == 3
off()

# uploaded logos travel as a short address, not inside every live update
px = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
assert c.post("/api/act", json={"token": adm, "type": "team", "id": "aces", "logo": px}).status_code == 200
main.EVENTS[main._cur_id()] = main.S                             # the picture is looked up by event, as on the live server
url = next(t["logo"] for t in main.view(False)["teams"] if t["id"] == "aces")
assert url.startswith("/api/logo/") and "base64" not in json.dumps(main.view(False)["teams"])
r = c.get(url); assert r.status_code == 200 and r.headers["content-type"] == "image/png" and r.content[:4] == b"\x89PNG"
assert c.get("/api/logo/nope/aces").status_code == 404

# deleting an event removes its row from the database too, and a save still queued for that row is never written afterwards
on(); delay[0] = 0.5
main._write(5, {"players": ["old"]}, "", wait=True); assert 5 in db
main._write(5, {"players": ["queued"]}, "", wait=False)        # still on its way when the delete arrives
main._erase(5, ""); main.flush(); assert 5 not in db and 5 not in main._PENDING
delay[0] = 0; off()
print("background save + logo + delete ok")
