"""Run: python tests/test_delete_user.py"""
import os, sys, tempfile
from pathlib import Path
os.environ.update(NVR_DATA=tempfile.mkdtemp(), ADMIN_PASSWORD="test-only-admin-password", GO2RTC_URL="http://127.0.0.1:1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
import app
ok = lambda n, c: print(("PASS " if c else "FAIL ") + n)
with TestClient(app.app) as c:
    me = c.post("/api/login", json={"username": "admin", "password": "test-only-admin-password"}).json()
    u1 = c.post("/api/admin/users", json={"username": "temp1", "password": "temppass123", "role": "user", "all_locations": True, "location_ids": [], "all_areas": True}).json()["id"]
    c.post("/api/admin/users", json={"username": "mgrx", "password": "mgrxpass123", "role": "manager", "all_locations": True, "location_ids": [], "all_areas": True})

    mgr = TestClient(app.app)
    mgr.post("/api/login", json={"username": "mgrx", "password": "mgrxpass123"})
    ok("manager cannot delete a user", mgr.request("DELETE", f"/api/admin/users/{u1}", json={"username": "mgrx", "password": "mgrxpass123"}).status_code == 403)

    me_id = app.q("SELECT id FROM users WHERE username='admin'", one=True)["id"]
    ok("admin cannot delete own account", c.request("DELETE", f"/api/admin/users/{me_id}", json={"username": "admin", "password": "test-only-admin-password"}).status_code == 400)

    ok("wrong password is rejected", c.request("DELETE", f"/api/admin/users/{u1}", json={"username": "admin", "password": "wrongpass"}).status_code == 403)
    ok("deleting an unknown id 404s", c.request("DELETE", "/api/admin/users/999999", json={"username": "admin", "password": "test-only-admin-password"}).status_code == 404)

    r = c.request("DELETE", f"/api/admin/users/{u1}", json={"username": "admin", "password": "test-only-admin-password"})
    ok("admin deletes a user with correct confirmation", r.status_code == 200)
    ok("deleted user no longer appears", not any(x["id"] == u1 for x in c.get("/api/access/users").json()))

    logs = c.get("/api/admin/audit").json()
    ok("audit has a delete_user entry", any(x["action"] == "delete_user" for x in logs))

print("done")
