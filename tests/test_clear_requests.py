"""Run: python tests/test_clear_requests.py"""
import os, sys, tempfile, time
from pathlib import Path
os.environ.update(NVR_DATA=tempfile.mkdtemp(), ADMIN_PASSWORD="test-only-admin-password", GO2RTC_URL="http://127.0.0.1:1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
import app
ok = lambda n, c: print(("PASS " if c else "FAIL ") + n)
now = time.time()
def rec(key, who, status, used=None):
    app.q("INSERT INTO recording_requests(request_key,requester,camera_id,camera_name,location,area,kind,start_ts,end_ts,status,requested_ts,decided_by,hash_id,used_ts) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (key, who, 1, "Cam", "Loc", "", "view", now - 900, now - 800, status, now, "admin" if status != "pending" else "", "H" + key if status == "approved" else "", used), commit=True)
    return app.q("SELECT id FROM recording_requests WHERE request_key=?", (key,), one=True)["id"]
with TestClient(app.app) as c:
    c.post("/api/login", json={"username": "admin", "password": "test-only-admin-password"})
    for u, r in (("guard", "user"), ("sup", "it_support")):
        c.post("/api/admin/users", json={"username": u, "password": "oldpass123", "role": r, "all_locations": True, "location_ids": [], "all_areas": True})
    a_pend, a_deny, a_done, a_unused = rec("a", "guard", "pending"), rec("b", "guard", "denied"), rec("c", "guard", "approved", now), rec("d", "guard", "approved")
    pw_done = app.q("INSERT INTO password_resets(username,role,reason,status,token_hash,created_ts) VALUES('guard','user','r','done','h1',?)", (now,), commit=True)
    pw_pend = app.q("INSERT INTO password_resets(username,role,reason,status,token_hash,created_ts) VALUES('guard','user','r','pending','h2',?)", (now,), commit=True)
    g = TestClient(app.app); g.post("/api/login", json={"username": "guard", "password": "oldpass123"})
    ok("user cannot clear review scope", g.post("/api/requests/clear", json={"scope": "review"}).status_code == 403)
    r = g.post("/api/requests/clear", json={"scope": "mine"}); ok("user clear mine", r.status_code == 200 and r.json()["cleared"] == 3)
    h = {x["id"]: x["hidden_mine"] for x in g.get("/api/recording-requests").json()}
    ok("declined + used + approved-unused hidden", h[a_deny] and h[a_done] and h[a_unused])
    ok("pending stays", not h[a_pend])
    sup = TestClient(app.app); sup.post("/api/login", json={"username": "sup", "password": "oldpass123"})
    ok("reviewer list unaffected by user's clear", not any(x["hidden_review"] for x in sup.get("/api/recording-requests").json()))
    r = sup.post("/api/requests/clear", json={"scope": "review"}); ok("reviewer clear", r.status_code == 200 and r.json()["cleared"] == 4)
    h = {x["id"]: x["hidden_review"] for x in sup.get("/api/recording-requests").json()}
    ok("decided hidden, pending stays", h[a_deny] and h[a_done] and h[a_unused] and not h[a_pend])
    pw = {x["id"]: x["hidden"] for x in sup.get("/api/password-requests").json()}
    ok("password: done hidden, pending stays", pw[pw_done] and not pw[pw_pend])
    ok("another reviewer still sees them", not any(x["hidden_review"] for x in c.get("/api/recording-requests").json()))
    ok("nothing deleted + logged", app.q("SELECT COUNT(*) n FROM recording_requests", one=True)["n"] == 4 and app.q("SELECT 1 FROM audit_log WHERE action='clear_requests'", one=True) is not None)
    ok("clear is repeatable", sup.post("/api/requests/clear", json={"scope": "review"}).status_code == 200)
