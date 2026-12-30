"""Neon (Postgres) storage with a fake connection, and the one-time move from Supabase: python test/test_neon.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import json, tempfile, time
import main
from fastapi.testclient import TestClient

fails = []
def ok(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: fails.append(label)

class FakePg:
    """Answers the handful of statements the server sends, the way Postgres would."""
    opened = 0
    def __init__(self, table):
        self.table, self.closed, self.calls = table, False, []
        FakePg.opened += 1
    def run(self, sql, **p):
        if self.closed: raise OSError("connection is closed")
        self.calls.append(sql.split()[0])
        if sql.startswith("create table if not exists auction_state"): return None
        if sql.startswith("select data from auction_state where id"): return [[self.table[p["id"]]]] if p["id"] in self.table else []
        if sql.startswith("select 1 from auction_state"): return [[1]] if self.table else []
        if sql.startswith("insert into auction_state"):
            assert "on conflict (id) do update" in sql and isinstance(p["data"], str)
            self.table[p["id"]] = json.loads(p["data"]); return None
        if sql.startswith("delete from auction_state where id"): self.table.pop(p["id"], None); return None
        raise AssertionError("unexpected SQL: " + sql)
    def close(self): self.closed = True

neon, cons = {}, []
def connect():
    cons.append(FakePg(neon)); return cons[-1]
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json")
main.DB_URL, main.SB_URL, main._pg_connect, main._PG = "postgresql://user:secret@ep-test.neon.tech/neondb?sslmode=require", "", connect, None

ok("with DATABASE_URL set, storage is Neon", main._kind() == "neon" and main._remote())
ok("an empty database starts fresh", main.load() is None and main.load_meta() is None and cons[0].calls[0] == "create")
main.S = main.fresh(); main.S["players"].append({"id": "p1", "name": "A"}); main.save()
ok("a save lands in Neon and survives a restart", neon[1]["players"][0]["name"] == "A" and main.load()["players"][0]["name"] == "A")
main.S["players"].clear(); main.save()
ok("saving again replaces the row", main.load()["players"] == [] and list(neon) == [1])
main.save_meta()
ok("the event list is row 0", neon[0] == {"events": main.META} and main.load_meta() == main.META)
main.check_storage()
ok("the start-up write check passes", True)

cons[-1].closed = True                                   # Neon closes idle connections
main.S["players"].append({"id": "p2", "name": "B"}); main.save()
ok("a dropped connection is reopened and the save still lands", main.SAVE_ERROR == "" and neon[1]["players"][0]["name"] == "B" and len(cons) == 2)

def down(): raise OSError("could not reach Neon")
main._pg_connect, main._PG = down, None
main.save()
ok("a failed save is reported, not hidden", "could not reach Neon" in main.SAVE_ERROR and "secret" not in main.SAVE_ERROR)
try: main.check_storage(); ok("start-up refuses when Neon cannot be written", False)
except RuntimeError as e: ok("start-up refuses when Neon cannot be written", "DATABASE_URL" in str(e) and "secret" not in str(e))
main._pg_connect = connect; main.save()
ok("and clears once saving works again", main.SAVE_ERROR == "")

c = TestClient(main.app)
h = c.get("/api/health").json()
ok("health reports Neon", h["storage"] == "neon" and h["saveError"] is None)
adm = c.post("/api/login", json={"user": "admin", "pass": "admin123"}).json()["token"]
ok("logins are saved in Neon with everything else", adm in neon[1]["tokens"] and neon[1]["admin"] == "admin123")
c.post("/api/act", json={"token": adm, "type": "addPlayer", "name": "Via Api"}); main.flush()
ok("an action is saved in the background", any(p["name"] == "Via Api" for p in neon[1]["players"]))
main._write(7, {"x": 1}, "", wait=True); main._erase(7, "")
ok("deleting an event removes its row", 7 not in neon)

# moving from Supabase: both configured and Neon still empty -> every row is copied once
supa = {0: {"events": [{"id": "svl26", "name": "SVL 26", "row": 1}, {"id": "svl27", "name": "SVL 27", "row": 2}]}, 1: {"players": ["old league"]}, 2: {"players": []}}
asked = []
def fake_sb(method, query="", body=None, prefer=None):
    asked.append((method, query))
    assert method == "GET", "Supabase must only be read during the move"
    return [{"id": k, "data": v} for k, v in sorted(supa.items())]
neon.clear(); main._PG = None
main.SB_URL, main._sb = "https://x.supabase.co", fake_sb
ok("all rows are copied from Supabase", main._adopt_supabase() == 3 and neon == supa)
ok("the event list and each event read back from Neon", main.load_meta() == supa[0]["events"] and main.load(1) == supa[1] and main.load(2) == supa[2])
neon[1] = {"players": ["changed in Neon"]}; asked.clear()
ok("once Neon has data, Supabase is never read again", main._adopt_supabase() == 0 and asked == [] and neon[1] == {"players": ["changed in Neon"]})
main.S = main.fresh(); main.save()
ok("and later saves go to Neon only", asked == [] and "teams" in neon[1])

# the connection string from the Neon dashboard is read correctly (no network: the driver's connect is replaced)
import pg8000.native
seen = {}
class Capture:
    def __init__(self, **kw): seen.update(kw)
real_cls = pg8000.native.Connection
fresh_main_connect = main._pg_connect_real
pg8000.native.Connection = Capture
main.DB_URL = "postgresql://neondb_owner:p%40ss%2Fword@ep-cool-name-123-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
fresh_main_connect()
ok("user, password, host and database are taken from the address", (seen["user"], seen["password"], seen["host"], seen["port"], seen["database"]) == ("neondb_owner", "p@ss/word", "ep-cool-name-123-pooler.ap-southeast-1.aws.neon.tech", 5432, "neondb"))
ok("the connection is encrypted and has a time limit", seen["ssl_context"] is not None and seen["ssl_context"].check_hostname and seen["timeout"] == 15)
pg8000.native.Connection = real_cls
main.DB_URL = ""
ok("without DATABASE_URL the app is back on Supabase", main._kind() == "supabase")
main.SB_URL = ""
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
