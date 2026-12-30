"""Supabase storage path with a fake backend: python test/test_storage.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import json, main

db = {}
def fake(method, query="", body=None, prefer=None):
    if method == "GET": return [{"data": db[1]}] if 1 in db else []
    if method == "DELETE": db.pop(int(query.split("eq.")[1]), None); return
    for row in body: db[row["id"]] = json.loads(json.dumps(row["data"]))  # upsert
main.SB_URL, main._sb = "https://x.supabase.co", fake

assert main.load() is None                      # empty table -> app starts fresh
main.S = main.fresh(); main.S["players"].append({"id": "p1", "name": "A"}); main.save()
assert main.load()["players"][0]["name"] == "A" # survives a "restart"
main.S["players"].clear(); main.save(); assert main.load()["players"] == []   # upsert replaces, not appends
def boom(*a, **k): raise OSError("network down")
main._sb = boom
main.save()                                     # save failure must not crash the action
try: main.load(); raise SystemExit("load failure must stop startup")
except OSError: pass
assert main.SAVE_ERROR and "network down" in main.SAVE_ERROR   # the failure is visible, not silent
main._sb = fake
main.save(); assert main.SAVE_ERROR == ""                       # and clears once saving works again

# a key that can read but not write (row-level security): startup must refuse, not run and lose data
def read_only(method, query="", body=None, prefer=None):
    if method == "GET": return []
    raise RuntimeError("Supabase HTTP 401: new row violates row-level security policy")
main._sb = read_only
try: main.check_storage(); raise SystemExit("read-only key must stop startup")
except RuntimeError as e: assert "service_role" in str(e)
main._sb = fake; main.check_storage()                           # a correct setup starts fine

# Render without Supabase would lose data on every restart
main.SB_URL = ""
import os; os.environ["RENDER"] = "true"
try: main.check_storage(); raise SystemExit("Render without Supabase must stop startup")
except RuntimeError as e: assert "SUPABASE_URL" in str(e)
del os.environ["RENDER"]; main.check_storage()                  # local file mode is fine elsewhere

# health endpoint
from fastapi.testclient import TestClient
h = TestClient(main.app).get("/api/health").json(); assert h["storage"].startswith("file") and h["saveError"] is None
print("storage ok")

# a bid or a sale must not wait for the database: the action answers at once and the save follows in the background
import tempfile, time
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json"); main.S = main.fresh(); db.clear()
def slow(method, query="", body=None, prefer=None):
    time.sleep(0.5); return fake(method, query, body, prefer)
main.SB_URL, main._sb = "https://x.supabase.co", slow
c = TestClient(main.app)
adm = c.post("/api/login", json={"user": "admin", "pass": "admin123"}).json()["token"]
t0 = time.time()
assert c.post("/api/act", json={"token": adm, "type": "addPlayer", "name": "Fast One"}).status_code == 200
assert c.post("/api/act", json={"token": adm, "type": "addPlayer", "name": "Fast Two"}).status_code == 200
assert time.time() - t0 < 0.4, "actions waited for the database"
main.flush(); assert [p["name"] for p in db[1]["players"]] == ["Fast One", "Fast Two"]   # and nothing is lost: the newest state is what gets written
main._sb = boom
c.post("/api/act", json={"token": adm, "type": "addPlayer", "name": "Three"}); main.flush()
assert "network down" in main.SAVE_ERROR                         # a background failure is still reported
main._sb = fake; main.save(); assert main.SAVE_ERROR == "" and len(db[1]["players"]) == 3
main.SB_URL = ""

# uploaded logos travel as a short address, not inside every live update
px = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
assert c.post("/api/act", json={"token": adm, "type": "team", "id": "aces", "logo": px}).status_code == 200
main.EVENTS[main._cur_id()] = main.S                             # the picture is looked up by event, as on the live server
url = next(t["logo"] for t in main.view(False)["teams"] if t["id"] == "aces")
assert url.startswith("/api/logo/") and "base64" not in json.dumps(main.view(False)["teams"])
r = c.get(url); assert r.status_code == 200 and r.headers["content-type"] == "image/png" and r.content[:4] == b"\x89PNG"
assert c.get("/api/logo/nope/aces").status_code == 404

# deleting an event removes its row from the database too, and a save still queued for that row is never written afterwards
main.SB_URL, main._sb = "https://x.supabase.co", slow
main._write(5, {"players": ["old"]}, "", wait=True); assert 5 in db
main._write(5, {"players": ["queued"]}, "", wait=False)        # still on its way when the delete arrives
main._erase(5, ""); main.flush(); assert 5 not in db and 5 not in main._PENDING
main.SB_URL = ""
print("background save + logo + delete ok")
