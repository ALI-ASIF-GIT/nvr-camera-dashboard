"""Run: python tests/test_feedback.py"""
import os, sys, tempfile
from pathlib import Path
os.environ.update(NVR_DATA=tempfile.mkdtemp(), ADMIN_PASSWORD="test-only-admin-password", GO2RTC_URL="http://127.0.0.1:1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
import app
ok = lambda n, c: print(("PASS " if c else "FAIL ") + n)
with TestClient(app.app) as c:
    c.post("/api/login", json={"username": "admin", "password": "test-only-admin-password"})
    c.post("/api/admin/users", json={"username": "guard1", "password": "guardpass123", "role": "user", "all_locations": True, "location_ids": [], "all_areas": True})
    guard = TestClient(app.app)
    guard.post("/api/login", json={"username": "guard1", "password": "guardpass123"})

    ok("anonymous cannot send feedback", TestClient(app.app).post("/api/feedback", json={"message": "hi"}).status_code == 401)
    ok("too-short message rejected", guard.post("/api/feedback", json={"message": "hi"}).status_code == 422)
    r = guard.post("/api/feedback", json={"message": "The snapshot refresh feels slow on the OPD page."})
    ok("normal user can send feedback", r.status_code == 200)
    guard.post("/api/feedback", json={"message": "Please add dark mode to the TV view too."})

    ok("normal user cannot read feedback", guard.get("/api/admin/feedback").status_code == 403)
    lst = c.get("/api/admin/feedback").json()
    ok("admin sees both feedback items", len(lst) == 2)
    ok("newest first", lst[0]["message"].startswith("Please add dark mode"))
    ok("sender identity recorded", lst[0]["username"] == "guard1" and lst[0]["role"] == "user")

    fid = lst[1]["id"]
    ok("normal user cannot delete feedback", guard.delete(f"/api/admin/feedback/{fid}").status_code == 403)
    ok("admin can delete a feedback item", c.delete(f"/api/admin/feedback/{fid}").status_code == 200)
    ok("deleted item is gone", len(c.get("/api/admin/feedback").json()) == 1)

    # --- unseen-count / mark-seen (badge on the Feedback nav tab)
    ok("normal user cannot read unseen count", guard.get("/api/admin/feedback/unseen-count").status_code == 403)
    ok("one unseen item left", c.get("/api/admin/feedback/unseen-count").json()["n"] == 1)
    ok("admin marks all seen", c.post("/api/admin/feedback/mark-seen").status_code == 200)
    ok("unseen count now zero", c.get("/api/admin/feedback/unseen-count").json()["n"] == 0)
    guard.post("/api/feedback", json={"message": "One more note after marking seen."})
    ok("new feedback bumps unseen count back up", c.get("/api/admin/feedback/unseen-count").json()["n"] == 1)

print("done")
