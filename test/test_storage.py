"""Supabase storage path with a fake backend: python test/test_storage.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import json, main

db = {}
def fake(method, query="", body=None, prefer=None):
    if method == "GET": return [{"data": db[1]}] if 1 in db else []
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
