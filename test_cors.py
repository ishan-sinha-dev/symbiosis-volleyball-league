"""CORS for a page hosted elsewhere (Netlify): python test_cors.py"""
import os, tempfile
# messy on purpose: capitals, quotes, spaces, a trailing slash, an invisible character and a newline
os.environ["CORS_ORIGINS"] = ' "https://My-Site.netlify.app/" ,​https://other.example\n'
import main
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json")
main.S = main.fresh()
from fastapi.testclient import TestClient

c = TestClient(main.app)
ok = lambda n, cond: print(("PASS " if cond else "FAIL ") + n) or cond
r = []
h = c.get("/api/health", headers={"Origin": "https://my-site.netlify.app"})
r.append(ok("allowed origin gets the header", h.headers.get("access-control-allow-origin") == "https://my-site.netlify.app"))
r.append(ok("a stranger's origin does not", "access-control-allow-origin" not in c.get("/api/health", headers={"Origin": "https://evil.example"}).headers))
pf = c.options("/api/act", headers={"Origin": "https://my-site.netlify.app", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
r.append(ok("preflight for the JSON POST succeeds", pf.status_code == 200 and pf.headers.get("access-control-allow-origin") == "https://my-site.netlify.app"))
r.append(ok("health still reports storage (the page's wake-up check relies on it)", "storage" in h.json()))
r.append(ok("quotes, invisible characters, capitals and newlines are ignored, and a missing https:// is added", h.json()["cors"] == ["https://my-site.netlify.app", "https://other.example", "https://bare-domain.netlify.app"]))
print("\nALL PASSED" if all(r) else "\nSOME FAILED")
