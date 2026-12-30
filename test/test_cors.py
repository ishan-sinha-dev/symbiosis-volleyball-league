"""CORS for a page hosted elsewhere (Vercel): python test/test_cors.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))  # find main.py in backend/
import os, tempfile
# messy on purpose: capitals, quotes, spaces, a trailing slash, an invisible character, a newline and an address without https://
os.environ["CORS_ORIGINS"] = ' "https://My-Site.vercel.app/" ,​https://other.example\n, bare-domain.vercel.app'
import main
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json")
main.S = main.fresh()
from fastapi.testclient import TestClient

c = TestClient(main.app)
ok = lambda n, cond: print(("PASS " if cond else "FAIL ") + n) or cond
r = []
h = c.get("/api/health", headers={"Origin": "https://my-site.vercel.app"})
r.append(ok("allowed origin gets the header", h.headers.get("access-control-allow-origin") == "https://my-site.vercel.app"))
r.append(ok("a stranger's origin does not", "access-control-allow-origin" not in c.get("/api/health", headers={"Origin": "https://evil.example"}).headers))
pf = c.options("/api/act", headers={"Origin": "https://my-site.vercel.app", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
r.append(ok("preflight for the JSON POST succeeds", pf.status_code == 200 and pf.headers.get("access-control-allow-origin") == "https://my-site.vercel.app"))
r.append(ok("health still reports storage (the page's wake-up check relies on it)", "storage" in h.json()))
r.append(ok("quotes, invisible characters, capitals and newlines are ignored", h.json()["cors"][:2] == ["https://my-site.vercel.app", "https://other.example"]))
r.append(ok("an address without https:// gets it added", h.json()["cors"][2] == "https://bare-domain.vercel.app"))
b = c.get("/api/health", headers={"Origin": "https://bare-domain.vercel.app"})
r.append(ok("and that origin is then allowed", b.headers.get("access-control-allow-origin") == "https://bare-domain.vercel.app"))
print("\nALL PASSED" if all(r) else "\nSOME FAILED")
