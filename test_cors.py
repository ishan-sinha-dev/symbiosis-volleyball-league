"""CORS for a page hosted elsewhere (Netlify): python test_cors.py"""
import os, tempfile
os.environ["CORS_ORIGINS"] = "https://my-site.netlify.app/, https://other.example"
import main
main.FILE = os.path.join(tempfile.mkdtemp(), "s.json")
main.S = main.fresh()
from fastapi.testclient import TestClient

c = TestClient(main.app)
ok = lambda n, cond: print(("PASS " if cond else "FAIL ") + n) or cond
r = []
h = c.get("/api/health", headers={"Origin": "https://my-site.netlify.app"})
r.append(ok("allowed origin gets the header (trailing slash in the setting is ignored)", h.headers.get("access-control-allow-origin") == "https://my-site.netlify.app"))
r.append(ok("a stranger's origin does not", "access-control-allow-origin" not in c.get("/api/health", headers={"Origin": "https://evil.example"}).headers))
pf = c.options("/api/act", headers={"Origin": "https://my-site.netlify.app", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
r.append(ok("preflight for the JSON POST succeeds", pf.status_code == 200 and pf.headers.get("access-control-allow-origin") == "https://my-site.netlify.app"))
r.append(ok("health still reports storage (the page's wake-up check relies on it)", "storage" in h.json()))
print("\nALL PASSED" if all(r) else "\nSOME FAILED")
