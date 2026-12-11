"""Run: python tests/test_retention.py"""
import os, sys, tempfile, time
from pathlib import Path
os.environ.update(NVR_DATA=tempfile.mkdtemp(), ADMIN_PASSWORD="test-only-admin-password", GO2RTC_URL="http://127.0.0.1:1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
import app
ok = lambda n, c: print(("PASS " if c else "FAIL ") + n)
with TestClient(app.app) as c:
    c.post("/api/login", json={"username": "admin", "password": "test-only-admin-password"})
    l1 = c.post("/api/admin/locations", json={"name": "Block A"}).json()["id"]
    # NVR with a 7-day retention
    n1 = c.post(
        "/api/admin/nvrs",
        json={"name": "NVR1", "location_id": l1, "ip": "10.0.0.1", "port": 554, "vendor": "generic",
              "username": "u", "password": "p", "retention_days": 7},
    ).json()["id"]
    # NVR with no retention set
    n2 = c.post(
        "/api/admin/nvrs",
        json={"name": "NVR2", "location_id": l1, "ip": "10.0.0.2", "port": 554, "vendor": "generic",
              "username": "u", "password": "p"},
    ).json()["id"]
    cam1 = c.post("/api/admin/cameras", json={"nvr_id": n1, "name": "Gate", "channel": 1}).json()["id"]
    cam2 = c.post("/api/admin/cameras", json={"nvr_id": n2, "name": "Lobby", "channel": 1}).json()["id"]

    # --- add_nvr stored the retention_days
    g = c.get("/api/admin/overview").json()["nvrs"]
    ok("retention_days saved on create", next(x for x in g if x["id"] == n1)["retention_days"] == 7)
    ok("retention_days null when not given", next(x for x in g if x["id"] == n2)["retention_days"] is None)

    # --- edit_nvr can change it
    r = c.put(
        f"/api/admin/nvrs/{n1}",
        json={"name": "NVR1", "location_id": l1, "ip": "10.0.0.1", "port": 554, "vendor": "generic",
              "retention_days": 14},
    )
    ok("edit_nvr updates retention_days", r.status_code == 200)
    g2 = c.get("/api/admin/overview").json()["nvrs"]
    ok("edit_nvr persisted new value", next(x for x in g2 if x["id"] == n1)["retention_days"] == 14)

    now = time.time()

    # --- recording request within retention window is accepted
    r = c.post(
        "/api/recording-requests",
        json={"camera_id": cam1, "kind": "view", "start_ts": now - 2 * 86400, "end_ts": now - 2 * 86400 + 3600},
    )
    ok("request within retention window accepted", r.status_code == 200)

    # --- recording request older than retention window is rejected with a clear message
    r = c.post(
        "/api/recording-requests",
        json={"camera_id": cam1, "kind": "view", "start_ts": now - 20 * 86400, "end_ts": now - 20 * 86400 + 3600},
    )
    ok("request older than retention window rejected", r.status_code == 400)
    ok("rejection message names the retention window", "14 day" in r.json()["detail"])

    # --- camera on an NVR with no retention set has no restriction
    r = c.post(
        "/api/recording-requests",
        json={"camera_id": cam2, "kind": "view", "start_ts": now - 100 * 86400, "end_ts": now - 100 * 86400 + 3600},
    )
    ok("no retention set -> old request still accepted", r.status_code == 200)

    # --- retention report
    rows = c.get("/api/admin/retention-report").json()
    ok("report has both NVRs", len(rows) == 2)
    row1 = next(x for x in rows if x["id"] == n1)
    ok("report shows 14-day retention", row1["retention_days"] == 14)
    ok("report computes an oldest_available date", row1["oldest_available"] is not None)
    row2 = next(x for x in rows if x["id"] == n2)
    ok("report shows no oldest_available when retention not set", row2["oldest_available"] is None)

    # --- permission boundary: only admin/manager/it_support can see the report
    c.post("/api/admin/users", json={"username": "guard1", "password": "guardpass123", "role": "user",
                                      "all_locations": True, "location_ids": [], "all_areas": True})
    guard = TestClient(app.app)
    guard.post("/api/login", json={"username": "guard1", "password": "guardpass123"})
    ok("plain user cannot see retention report", guard.get("/api/admin/retention-report").status_code == 403)
    ok("plain user cannot export retention report", guard.get("/api/admin/retention-report.xlsx").status_code == 403)

    c.post("/api/admin/users", json={"username": "mgr1", "password": "mgrpass123", "role": "manager",
                                      "all_locations": True, "location_ids": [], "all_areas": True})
    mgr = TestClient(app.app)
    mgr.post("/api/login", json={"username": "mgr1", "password": "mgrpass123"})
    ok("manager can see retention report", mgr.get("/api/admin/retention-report").status_code == 200)

    # --- excel export works and is a real xlsx
    r = c.get("/api/admin/retention-report.xlsx")
    ok("excel export returns 200", r.status_code == 200)
    ok("excel export has spreadsheet content-type",
       "spreadsheet" in r.headers.get("content-type", ""))
    ok("excel export looks like a real zip/xlsx (PK header)", r.content[:2] == b"PK")

    # --- audit trail
    logs = c.get("/api/admin/audit").json()
    ok("audit has retention_report entry", any(x["action"] == "retention_report" for x in logs))

print("done")
