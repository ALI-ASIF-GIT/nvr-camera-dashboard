"""Run: python tests/test_signup.py"""
import os, sys, tempfile
from pathlib import Path
os.environ.update(NVR_DATA=tempfile.mkdtemp(), ADMIN_PASSWORD="test-only-admin-password", GO2RTC_URL="http://127.0.0.1:1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
import app
ok = lambda n, c: print(("PASS " if c else "FAIL ") + n)
with TestClient(app.app) as c:
    app.SIGNUP_REQ.clear()
    c.post("/api/login", json={"username": "admin", "password": "test-only-admin-password"})
    for u, r in (("mgr", "manager"), ("sup", "it_support"), ("guard", "user")):
        c.post("/api/admin/users", json={"username": u, "password": "oldpass123", "role": r, "all_locations": True, "location_ids": [], "all_areas": True})
    pub = TestClient(app.app)
    # --- basic signup
    ok("short password refused", pub.post("/api/signup", json={"username": "newbie", "password": "short"}).status_code == 422)
    ok("taken username refused", pub.post("/api/signup", json={"username": "guard", "password": "newpass123"}).status_code == 409)
    r = pub.post("/api/signup", json={"username": "newbie", "password": "newpass123"})
    ok("signup created", r.status_code == 200)
    tok = r.json()["token"]
    ok("status pending", pub.get("/api/signup/status", params={"token": tok}).json()["status"] == "pending")
    ok("password never exposed in status", "password" not in pub.get("/api/signup/status", params={"token": tok}).json())
    ok("unknown token", pub.get("/api/signup/status", params={"token": "bogus"}).json()["status"] == "unknown")
    # --- resubmitting with the same username replaces the old pending one
    r2 = pub.post("/api/signup", json={"username": "newbie", "password": "anotherpass123"})
    ok("re-signup with same username allowed (replaces old pending)", r2.status_code == 200)
    tok2 = r2.json()["token"]
    ok("old token now replaced, not pending", pub.get("/api/signup/status", params={"token": tok}).json()["status"] == "replaced")
    # --- access control
    ok("anonymous cannot list", pub.get("/api/signup-requests").status_code == 401)
    g = TestClient(app.app); g.post("/api/login", json={"username": "guard", "password": "oldpass123"})
    ok("normal user cannot review", g.get("/api/signup-requests").status_code == 403)
    sup = TestClient(app.app); sup.post("/api/login", json={"username": "sup", "password": "oldpass123"})
    lst = sup.get("/api/signup-requests").json()
    pend = [x for x in lst if x["status"] == "pending"]
    ok("IT Support sees 1 pending request (replaced one excluded)", len(pend) == 1 and pend[0]["username"] == "newbie")
    rid = pend[0]["id"]
    # --- decline needs a reason
    ok("decline needs reason", sup.post(f"/api/signup-requests/{rid}/decision", json={"status": "declined"}).status_code == 400)
    # --- normal user cannot decide
    ok("normal user cannot decide", g.post(f"/api/signup-requests/{rid}/decision", json={"status": "declined", "reason": "no"}).status_code == 403)
    # --- approve with a role
    ok("bad role refused", sup.post(f"/api/signup-requests/{rid}/decision", json={"status": "approved", "role": "superadmin"}).status_code == 400)
    ok("approve as it_support", sup.post(f"/api/signup-requests/{rid}/decision", json={"status": "approved", "role": "it_support"}).status_code == 200)
    ok("status now approved with role", dict(pub.get("/api/signup/status", params={"token": tok2}).json()) == {"status": "approved", "username": "newbie", "role": "it_support", "decision_reason": "", "decided_by": "sup"})
    nb = TestClient(app.app)
    ok("new account can log in", nb.post("/api/login", json={"username": "newbie", "password": "anotherpass123"}).status_code == 200)
    ok("new account starts with all_locations/all_areas", dict(app.q("SELECT all_locations,all_areas FROM users WHERE username='newbie'", one=True)) == {"all_locations": 1, "all_areas": 1})
    # --- re-approving the same (already decided) request is rejected
    ok("already-decided request cannot be decided again", sup.post(f"/api/signup-requests/{rid}/decision", json={"status": "approved", "role": "user"}).status_code == 400)
    # --- decline flow
    r3 = pub.post("/api/signup", json={"username": "rejectme", "password": "whatever123"})
    tok3 = r3.json()["token"]
    rid3 = [x for x in sup.get("/api/signup-requests").json() if x["username"] == "rejectme"][0]["id"]
    ok("decline with short reason refused", sup.post(f"/api/signup-requests/{rid3}/decision", json={"status": "declined", "reason": "x"}).status_code == 400)
    ok("decline ok", sup.post(f"/api/signup-requests/{rid3}/decision", json={"status": "declined", "reason": "Not a hospital employee."}).status_code == 200)
    st3 = pub.get("/api/signup/status", params={"token": tok3}).json()
    ok("declined status + reason visible to requester", st3["status"] == "declined" and st3["decision_reason"] == "Not a hospital employee.")
    ok("declined username stays free", app.q("SELECT 1 FROM users WHERE username='rejectme'", one=True) is None)
    # --- username taken at approval time (race) is handled
    r4 = pub.post("/api/signup", json={"username": "raceuser", "password": "whatever123"})
    tok4 = r4.json()["token"]
    rid4 = [x for x in sup.get("/api/signup-requests").json() if x["username"] == "raceuser"][0]["id"]
    c.post("/api/admin/users", json={"username": "raceuser", "password": "someoneelse123", "role": "user", "all_locations": True, "location_ids": [], "all_areas": True})
    ok("username taken at approval time is declined, not 500", sup.post(f"/api/signup-requests/{rid4}/decision", json={"status": "approved", "role": "user"}).status_code == 409)
    ok("that request auto-declined", pub.get("/api/signup/status", params={"token": tok4}).json()["status"] == "declined")
    # --- rate limiting
    for i in range(10):
        pub.post("/api/signup", json={"username": f"flood{i}", "password": "whatever123"})
    ok("rate limited after repeated signups", pub.post("/api/signup", json={"username": "flood-last", "password": "whatever123"}).status_code == 429)
    # --- audit log written
    lg = app.q("SELECT action FROM audit_log WHERE action IN ('signup_request','approve_signup','deny_signup')")
    ok("audit log has signup actions", {"signup_request", "approve_signup", "deny_signup"}.issubset({x["action"] for x in lg}))
    # --- clear/hide integration (review scope)
    sup2 = TestClient(app.app); sup2.post("/api/login", json={"username": "sup", "password": "oldpass123"})
    before = [x for x in sup2.get("/api/signup-requests").json() if x["status"] != "pending"]
    ok("some decided signups visible before clear", len(before) > 0 and not before[0]["hidden"])
    sup2.post("/api/requests/clear", json={"scope": "review"})
    after = {x["id"]: x["hidden"] for x in sup2.get("/api/signup-requests").json()}
    ok("decided signups hidden after clear", all(after.get(x["id"], False) for x in before))
print("done")
