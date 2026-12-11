"""Run: python tests/test_forgot_password.py"""
import os, sys, tempfile
from pathlib import Path
os.environ.update(NVR_DATA=tempfile.mkdtemp(), ADMIN_PASSWORD="test-only-admin-password", GO2RTC_URL="http://127.0.0.1:1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
import app
ok = lambda n, c: print(("PASS " if c else "FAIL ") + n)
with TestClient(app.app) as c:
    app.RESET_REQ.clear()
    ok("recovery code file created", (app.DATA / "recovery_code.txt").exists())
    code = (app.DATA / "recovery_code.txt").read_text().strip()
    c.post("/api/login", json={"username": "admin", "password": "test-only-admin-password"})
    for u, r in (("mgr", "manager"), ("sup", "it_support"), ("guard", "user"), ("guard2", "user")):
        c.post("/api/admin/users", json={"username": u, "password": "oldpass123", "role": r, "all_locations": True, "location_ids": [], "all_areas": True})
    pub = TestClient(app.app)
    # --- privileged direct reset
    ok("wrong code refused", pub.post("/api/password-reset/direct", json={"username": "admin", "code": "WRONG-CODE", "new": "newadmin123"}).status_code == 400)
    ok("user role cannot use direct reset", pub.post("/api/password-reset/direct", json={"username": "guard", "code": code, "new": "hackedpass1"}).status_code == 400)
    ok("admin direct reset", pub.post("/api/password-reset/direct", json={"username": "admin", "code": code.lower(), "new": "newadmin123"}).status_code == 200)
    ok("admin logs in with new password", TestClient(app.app).post("/api/login", json={"username": "admin", "password": "newadmin123"}).status_code == 200)
    ok("old password refused as new (direct)", pub.post("/api/password-reset/direct", json={"username": "mgr", "code": code, "new": "oldpass123"}).status_code == 400)
    ok("manager direct reset", pub.post("/api/password-reset/direct", json={"username": "mgr", "code": code, "new": "newmgr12345"}).status_code == 200)
    lg = app.q("SELECT username,detail FROM audit_log WHERE action='password_reset' ORDER BY id")
    ok("log has username + role", [(x["username"], "Role: admin" in x["detail"]) for x in lg][0] == ("admin", True) and any("Role: manager" in x["detail"] for x in lg))
    # --- user request flow
    ok("privileged cannot use request flow", pub.post("/api/password-reset/request", json={"username": "admin", "reason": "forgot it"}).status_code == 400)
    ok("unknown user", pub.post("/api/password-reset/request", json={"username": "nobody", "reason": "forgot it"}).status_code == 404)
    ok("short reason refused", pub.post("/api/password-reset/request", json={"username": "guard", "reason": "x"}).status_code == 422)
    r = pub.post("/api/password-reset/request", json={"username": "guard", "reason": "I forgot my password"}); tok = r.json()["token"]
    ok("request created", r.status_code == 200)
    ok("status pending", pub.get("/api/password-reset/status", params={"token": tok}).json()["status"] == "pending")
    ok("cannot complete while pending", pub.post("/api/password-reset/complete", json={"token": tok, "new": "brandnew123"}).status_code == 400)
    ok("anonymous cannot list", pub.get("/api/password-requests").status_code == 401)
    g = TestClient(app.app); g.post("/api/login", json={"username": "guard2", "password": "oldpass123"})
    ok("normal user cannot review", g.get("/api/password-requests").status_code == 403)
    sup = TestClient(app.app); sup.post("/api/login", json={"username": "sup", "password": "oldpass123"})
    lst = sup.get("/api/password-requests").json(); rid = lst[0]["id"]
    ok("IT Support sees pending request with reason", lst[0]["username"] == "guard" and lst[0]["reason"] == "I forgot my password")
    ok("decline needs reason", sup.post(f"/api/password-requests/{rid}/decision", json={"status": "declined"}).status_code == 400)
    ok("IT Support approves", sup.post(f"/api/password-requests/{rid}/decision", json={"status": "approved"}).status_code == 200)
    app.RESET_REQ.clear()
    ok("status approved", pub.get("/api/password-reset/status", params={"token": tok}).json()["status"] == "approved")
    ok("second decision refused", sup.post(f"/api/password-requests/{rid}/decision", json={"status": "approved"}).status_code == 400)
    app.RESET_REQ.clear()
    ok("wrong token cannot complete", pub.post("/api/password-reset/complete", json={"token": "x" * 20, "new": "brandnew123"}).status_code == 400)
    ok("short password refused", pub.post("/api/password-reset/complete", json={"token": tok, "new": "short"}).status_code == 422)
    app.RESET_REQ.clear()
    rs = pub.post("/api/password-reset/complete", json={"token": tok, "new": "oldpass123"})
    ok("old password refused as new (complete)", rs.status_code == 400 and "same as your old" in rs.json()["detail"])
    ok("complete", pub.post("/api/password-reset/complete", json={"token": tok, "new": "brandnew123"}).status_code == 200)
    ok("login with new password", TestClient(app.app).post("/api/login", json={"username": "guard", "password": "brandnew123"}).status_code == 200)
    ok("old password dead", TestClient(app.app).post("/api/login", json={"username": "guard", "password": "oldpass123"}).status_code == 401)
    ok("token single-use", pub.post("/api/password-reset/complete", json={"token": tok, "new": "another12345"}).status_code == 400)
    app.RESET_REQ.clear()
    # decline path
    t2 = pub.post("/api/password-reset/request", json={"username": "guard2", "reason": "lost it again"}).json()["token"]
    rid2 = c.get("/api/password-requests").json()[0]["id"]
    ok("admin declines with reason", c.post(f"/api/password-requests/{rid2}/decision", json={"status": "declined", "reason": "Not verified"}).status_code == 200)
    s2 = pub.get("/api/password-reset/status", params={"token": t2}).json()
    ok("user sees declined + reason", s2["status"] == "declined" and s2["decision_reason"] == "Not verified")
    acts = {x["action"] for x in app.q("SELECT action FROM audit_log")}
    ok("all events logged", {"pw_reset_request", "approve_pw_reset", "deny_pw_reset", "pw_reset_done", "password_reset", "pw_reset_failed"} <= acts)
    d = app.q("SELECT detail FROM audit_log WHERE action='approve_pw_reset'", one=True)["detail"]
    ok("approval log names approver role + requester", "sup (it_support)" in d and "guard (user)" in d)
    app.RESET_REQ.clear()
    for _ in range(11): x = pub.get("/api/password-reset/status", params={"token": "zz"})
    ok("rate limited", x.status_code == 429)
