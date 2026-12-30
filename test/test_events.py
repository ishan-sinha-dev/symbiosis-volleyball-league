"""Multiple events (SVL 26, SVL 27 ...): python test/test_events.py (isolated temp state)"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import asyncio, json, os, tempfile
import main
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json")
main.META[:] = [{"id": "svl26", "name": "SVL 26", "row": 1}]
main.EVENTS.clear()
main.EVENTS["svl26"] = main.fresh()
from fastapi.testclient import TestClient

c = TestClient(main.app, raise_server_exceptions=False)
fails = []
def ok(label, cond):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: fails.append(label)
def login(ev=None):
    return c.post("/api/login", json={"user": "admin", "pass": "admin123", **({"event": ev} if ev else {})}).json()["token"]
def A(tok, **k): return c.post("/api/act", json={"token": tok, **k})
lst = lambda: {e["id"]: e for e in c.get("/api/event-list").json()}

adm26 = login()
A(adm26, type="addPlayer", name="Old Player")
ok("one event to start with", list(lst()) == ["svl26"] and lst()["svl26"]["players"] == 1 and lst()["svl26"]["teams"] == 8)

ok("wrong password cannot create an event", c.post("/api/event/new", json={"name": "SVL 27", "user": "admin", "pass": "nope"}).status_code == 401)
ok("a wrong or missing user ID cannot create an event", c.post("/api/event/new", json={"name": "SVL 27", "user": "someone", "pass": "admin123"}).status_code == 401 and c.post("/api/event/new", json={"name": "SVL 27", "pass": "admin123"}).status_code == 401 and "svl27" not in main.EVENTS)
ok("the login is checked before anything else, and the user ID ignores capitals and spaces", c.post("/api/event/new", json={"name": "  ", "user": "someone", "pass": "admin123"}).status_code == 401 and c.post("/api/event/new", json={"name": "  ", "user": " Admin ", "pass": "admin123"}).status_code == 400)
ok("an event needs a name", c.post("/api/event/new", json={"name": "  ", "user": "admin", "pass": "admin123"}).status_code == 400)
ok("create SVL 27", c.post("/api/event/new", json={"name": "SVL 27", "user": "admin", "pass": "admin123"}).json() == {"id": "svl27", "name": "SVL 27"})
ok("duplicate name refused", c.post("/api/event/new", json={"name": "svl 27", "user": "admin", "pass": "admin123"}).status_code == 400)
ok("new event is empty (no players), teams carried over with full purses",
   lst()["svl27"]["players"] == 0 and lst()["svl27"]["teams"] == 8 and all(t["purse"] == main.PURSE for t in main.EVENTS["svl27"]["teams"]))
ok("the old event is untouched", lst()["svl26"]["players"] == 1)

adm27 = login("svl27")
ok("event tokens carry the event", adm27.startswith("svl27:") and not adm26.startswith("svl27:"))
A(adm27, type="addPlayer", name="New Player"); A(adm27, type="addPlayer", name="Another")
ok("changes stay inside their event", lst()["svl26"]["players"] == 1 and lst()["svl27"]["players"] == 2)
ok("teams are listed per event", len(c.get("/api/teams?event=svl27").json()) == 8 and len(c.get("/api/teams").json()) == 8)
ok("unknown event refused", c.get("/api/teams?event=nope").status_code == 400)

A(adm27, type="team", id=main.EVENTS["svl27"]["teams"][0]["id"], purse=1)
ok("a purse edit in SVL 27 leaves SVL 26", main.EVENTS["svl26"]["teams"][0]["purse"] == main.PURSE)
A(adm27, type="undoLast")
ok("undo in SVL 27 only undoes SVL 27", main.EVENTS["svl27"]["teams"][0]["purse"] == main.PURSE and lst()["svl26"]["players"] == 1)
ok("each event has its own undo list", (A(adm26, type="undoLast").status_code, lst()["svl26"]["players"]) == (200, 0) and lst()["svl27"]["players"] == 2)

v26 = c.post("/api/enter", json={"viewer": True}).json()
v27 = c.post("/api/enter", json={"viewer": True, "event": "svl27"}).json()
ok("spectator tokens: plain for the first event, prefixed for the others", v26 == {"token": "viewer", "role": "viewer"} and v27 == {"token": "svl27:viewer", "role": "viewer"})
ok("spectators cannot change anything", A(v27["token"], type="clearPlayers").status_code == 400 and lst()["svl27"]["players"] == 2)
t27 = c.post("/api/enter", json={"team": main.EVENTS["svl27"]["teams"][0]["id"], "event": "svl27"}).json()["token"]
ok("captain tokens work in their event", t27.startswith("svl27:") and A(t27, type="clearPlayers").status_code == 400)
ok("a captain token from one event is useless in another", A("svl26:" + t27.split(":")[1], type="clearPlayers").status_code == 401)

q26, q27 = asyncio.Queue(), asyncio.Queue()
main.clients.update({(q26, True, "svl26"), (q27, True, "svl27")})
A(adm27, type="addPlayer", name="Third")
ok("live updates only reach the event that changed", q27.qsize() == 1 and q26.qsize() == 0 and json.loads(q27.get_nowait())["event"] == {"id": "svl27", "name": "SVL 27"})
main.clients.clear()

c2 = c.post("/api/event/new", json={"name": "SVL 28", "user": "admin", "pass": "admin123", "sameTeams": False}).json()
ok("an event can start with no teams", main.EVENTS[c2["id"]]["teams"] == [] and c.get("/api/teams?event=svl28").json() == [])

ev_file = os.path.join(os.path.dirname(main.FILE), "events.json")
ok("event list and each event are saved separately", [m["id"] for m in json.load(open(ev_file))] == ["svl26", "svl27", "svl28"]
   and json.load(open(main._file(2)))["players"][0]["name"] == "New Player" and json.load(open(main.FILE))["players"] == [])

# renaming: only the shown name changes, so the id, logins and links keep working
ok("a captain cannot rename the event", A(t27, type="renameEvent", name="X").status_code == 400)
ok("an empty name is refused", A(adm27, type="renameEvent", name="  ").status_code == 400)
ok("a name another event has is refused", A(adm27, type="renameEvent", name="svl 26").status_code == 400)
r = A(adm27, type="renameEvent", name="  Winter   Cup ")
ok("the admin renames the event", r.status_code == 200 and next(m for m in main.META if m["id"] == "svl27")["name"] == "Winter Cup")
ok("the new name is saved and listed, the id is unchanged", [m["name"] for m in json.load(open(ev_file))] == ["SVL 26", "Winter Cup", "SVL 28"] and c.get("/api/event-list").json()[1] == {**c.get("/api/event-list").json()[1], "id": "svl27", "name": "Winter Cup"})
ok("logins from before the rename still work", A(adm27, type="addPlayer", name="After Rename").status_code == 200 and main.view(True)["event"]["id"] in ("svl26", "svl27"))

# deleting an event: admin of that event only, password again, never the last one; its data and logins go, the others stay
D = lambda tok, pw: c.post("/api/event/delete", json={"token": tok, "pass": pw})
ok("a captain cannot delete an event", D(t27, "admin123").status_code == 400 and "svl27" in main.EVENTS)
ok("the wrong password deletes nothing", D(adm27, "nope").status_code == 401 and "svl27" in main.EVENTS)
q27 = asyncio.Queue(); main.clients.add((q27, False, "svl27"))
f27 = main._file(2)
r = D(adm27, "admin123")
ok("the admin deletes their own event", r.status_code == 200 and r.json()["deleted"] == "svl27" and "svl27" not in main.EVENTS and [m["id"] for m in main.META] == ["svl26", "svl28"])
ok("its saved file is removed and it leaves the saved event list", not os.path.exists(f27) and [m["id"] for m in json.load(open(ev_file))] == ["svl26", "svl28"])
ok("people watching it are sent back to the first screen", json.loads(q27.get_nowait()) == {"deleted": True} and not main.clients)
ok("its logins stop working", A(adm27, type="addPlayer", name="Ghost").status_code == 400 and c.get("/api/teams?event=svl27").status_code == 400)
ok("the other events are untouched", [e["id"] for e in c.get("/api/event-list").json()] == ["svl26", "svl28"] and os.path.exists(main.FILE))
ok("a new event after a delete gets its own row", c.post("/api/event/new", json={"name": "SVL 29", "user": "admin", "pass": "admin123"}).status_code == 200 and len({m["row"] for m in main.META}) == 3)
for eid in ["svl29", "svl28"]:
    tok = c.post("/api/login", json={"user": "admin", "pass": "admin123", "event": eid}).json()["token"]
    ok(f"{eid} can be deleted", D(tok, "admin123").status_code == 200)
last = c.post("/api/login", json={"user": "admin", "pass": "admin123"}).json()["token"]
ok("the last event cannot be deleted", D(last, "admin123").status_code == 400 and list(main.EVENTS) == ["svl26"])
print("ALL PASSED" if not fails else f"{len(fails)} FAILED")
