"""Supabase storage path with a fake backend: python test_storage.py"""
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
print("storage ok")
