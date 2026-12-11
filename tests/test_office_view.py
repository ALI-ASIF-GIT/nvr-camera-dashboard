"""Run: python tests/test_office_view.py"""
import os, sys, tempfile
from pathlib import Path
os.environ.update(NVR_DATA=tempfile.mkdtemp(), ADMIN_PASSWORD="test-only-admin-password", GO2RTC_URL="http://127.0.0.1:1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
import app
ok = lambda n, c: print(("PASS " if c else "FAIL ") + n)
with TestClient(app.app) as c:
    c.post("/api/login", json={"username": "admin", "password": "test-only-admin-password"})
    l1 = c.post("/api/admin/locations", json={"name": "Block A"}).json()["id"]
    l2 = c.post("/api/admin/locations", json={"name": "Block B"}).json()["id"]
    n1 = c.post("/api/admin/nvrs", json={"name": "NVR1", "location_id": l1, "ip": "10.0.0.1", "port": 554, "vendor": "generic", "username": "u", "password": "p"}).json()["id"]
    n2 = c.post("/api/admin/nvrs", json={"name": "NVR2", "location_id": l2, "ip": "10.0.0.2", "port": 554, "vendor": "generic", "username": "u", "password": "p"}).json()["id"]
    cam1 = c.post("/api/admin/cameras", json={"nvr_id": n1, "name": "Gate", "channel": 1}).json()["id"]
    cam2 = c.post("/api/admin/cameras", json={"nvr_id": n2, "name": "Lobby", "channel": 1}).json()["id"]

    # --- creating an office account
    r = c.post("/api/admin/users", json={"username": "dean_tv", "password": "officepass123", "role": "office", "all_locations": True, "location_ids": [], "all_areas": True})
    ok("office account created", r.status_code == 200)
    r = c.post("/api/admin/users", json={"username": "sup1", "password": "suppass123", "role": "it_support", "all_locations": True, "location_ids": [], "all_areas": True})
    ok("it_support account created", r.status_code == 200)
    r = c.post("/api/admin/users", json={"username": "mgr1", "password": "mgrpass123", "role": "manager", "all_locations": True, "location_ids": [], "all_areas": True})
    ok("manager account created", r.status_code == 200)

    dean = TestClient(app.app)
    dean.post("/api/login", json={"username": "dean_tv", "password": "officepass123"})

    # --- office user cannot configure their own view
    ok("office user cannot read targets list", dean.get("/api/office-view/targets").status_code == 403)
    ok("office user cannot GET configure endpoint", dean.get("/api/office-view/dean_tv").status_code == 403)
    ok("office user cannot PUT their own view", dean.put("/api/office-view/dean_tv", json={"camera_ids": [cam1]}).status_code == 403)

    # --- IT Support configures it (cross-NVR, custom order), not location-restricted
    sup = TestClient(app.app)
    sup.post("/api/login", json={"username": "sup1", "password": "suppass123"})
    ok("IT Support sees office account in targets", any(u["username"] == "dean_tv" for u in sup.get("/api/office-view/targets").json()))
    g = sup.get("/api/office-view/dean_tv").json()
    ok("configurator sees all cameras across NVRs", len(g["cameras"]) == 2)
    r = sup.put("/api/office-view/dean_tv", json={"camera_ids": [cam2, cam1]})
    ok("IT Support saves cross-NVR grid", r.status_code == 200)

    # --- office user can now see their own configured grid, in saved order, across NVRs
    v = dean.get("/api/office-view").json()
    ok("office user's own view has both cameras from different NVRs", len(v) == 2)
    ok("order preserved (cam2 first)", v[0]["id"] == cam2 and v[1]["id"] == cam1)

    # --- manager can also configure (recording_reviewer scope)
    mgr = TestClient(app.app)
    mgr.post("/api/login", json={"username": "mgr1", "password": "mgrpass123"})
    ok("manager can reconfigure too", mgr.put("/api/office-view/dean_tv", json={"camera_ids": [cam1]}).status_code == 200)

    # --- max 24 cameras per TV view
    many_cams = [
        c.post("/api/admin/cameras", json={"nvr_id": n1, "name": f"Cam{i}", "channel": i + 2}).json()["id"]
        for i in range(25)
    ]
    ok("more than 24 cameras rejected", c.put("/api/office-view/dean_tv", json={"camera_ids": many_cams}).status_code == 400)
    ok("exactly 24 cameras accepted", c.put("/api/office-view/dean_tv", json={"camera_ids": many_cams[:24]}).status_code == 200)

    c.post("/api/admin/users", json={"username": "guard1", "password": "guardpass123", "role": "user", "all_locations": True, "location_ids": [], "all_areas": True})
    guard = TestClient(app.app)
    guard.post("/api/login", json={"username": "guard1", "password": "guardpass123"})
    ok("normal user cannot configure an office view", guard.put("/api/office-view/dean_tv", json={"camera_ids": [cam1]}).status_code == 403)

    # --- a plain user/manager account cannot be targeted (not office role)
    ok("cannot configure a non-office account", sup.put("/api/office-view/mgr1", json={"camera_ids": [cam1]}).status_code == 404)
    ok("cannot configure unknown username", sup.put("/api/office-view/ghost", json={"camera_ids": []}).status_code == 404)

    # --- audit trail written
    logs = c.get("/api/admin/audit").json()
    ok("audit has set_office_view entries", any(x["action"] == "set_office_view" for x in logs))

    # --- role validation still rejects junk roles
    ok("unknown role rejected on create", c.post("/api/admin/users", json={"username": "ghostrole", "password": "ghostpass123", "role": "superadmin", "all_locations": True, "location_ids": [], "all_areas": True}).status_code == 400)

    # --- session length: office gets the long-lived cookie, others keep the normal one
    login_resp = c.post("/api/login", json={"username": "dean_tv", "password": "officepass123"})
    ok("office login succeeds", login_resp.status_code == 200)
    sc = login_resp.headers.get("set-cookie", "")
    ok("office cookie has a long max-age (>= 30 days)", "Max-Age=" in sc and int([p.split("=")[1] for p in sc.split("; ") if p.startswith("Max-Age")][0]) >= app.OFFICE_SESSION_HOURS * 3600 - 5)

    sup_login = sup.post("/api/login", json={"username": "sup1", "password": "suppass123"})
    sc2 = sup_login.headers.get("set-cookie", "")
    ok("it_support cookie keeps the normal (short) max-age", int([p.split("=")[1] for p in sc2.split("; ") if p.startswith("Max-Age")][0]) == app.SESSION_HOURS * 3600)

print("done")
