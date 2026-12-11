"""Run: python tests/test_recording_playback.py
Checks real playback/export flow with a fake go2rtc and a local test clip (needs ffmpeg on PATH).
One approval = one use: after playback or download the request is 'done' and a new request is needed."""
import os, sys, tempfile, time, threading, subprocess, hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
tmp = Path(tempfile.mkdtemp())
clip = tmp / "clip.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=10", "-t", "4", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip)], check=True)
calls = []
class G(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_PUT(self): calls.append(("PUT", self.path)); self.send_response(200); self.end_headers()
    def do_DELETE(self): calls.append(("DEL", self.path)); self.send_response(200); self.end_headers()
    def do_GET(self):
        calls.append(("GET", self.path))
        if "nofootage" in open(os.environ["MODE_FILE"]).read(): self.send_response(500); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", "multipart/x-mixed-replace;boundary=frame"); self.end_headers()
        for _ in range(3): self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n\r\nJPEGDATA\r\n"); self.wfile.flush(); time.sleep(0.05)
srv = ThreadingHTTPServer(("127.0.0.1", 0), G); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ.update(NVR_DATA=tempfile.mkdtemp(), ADMIN_PASSWORD="test-only-admin-password", GO2RTC_URL=f"http://127.0.0.1:{srv.server_port}",
                  PLAYBACK_TEST_SOURCE=str(clip), MODE_FILE=str(tmp / "mode"))
Path(os.environ["MODE_FILE"]).write_text("ok")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
import app
ok = lambda n, c: print(("PASS " if c else "FAIL ") + n)
with TestClient(app.app) as c:
    c.post("/api/login", json={"username": "admin", "password": "test-only-admin-password"})
    app.q("INSERT INTO locations(name) VALUES('North Campus')", commit=True); lid = app.q("SELECT id FROM locations", one=True)["id"]
    enc = app.FERNET.encrypt(b"u\np").decode()
    app.q("INSERT INTO nvrs(location_id,name,ip,cred_enc,vendor) VALUES(?,?,?,?,'cpplus')", (lid, "N", "10.0.0.1", enc), commit=True); nid = app.q("SELECT id FROM nvrs", one=True)["id"]
    app.q("INSERT INTO cameras(nvr_id,name,channel) VALUES(?,?,1)", (nid, "IT Department"), commit=True); cid = app.q("SELECT id FROM cameras", one=True)["id"]
    c.post("/api/admin/users", json={"username": "guard1", "password": "guardpass123", "role": "user", "all_locations": True})
    g = TestClient(app.app); g.post("/api/login", json={"username": "guard1", "password": "guardpass123"})
    now = time.time(); body = lambda k: {"camera_id": cid, "kind": k, "start_ts": now - 7200, "end_ts": now - 7080, "reason": "Incident check"}
    def approved(kind):
        r = g.post("/api/recording-requests", json=body(kind)).json()
        c.post(f"/api/recording-requests/{r['id']}/decision", json={"status": "approved"}); return r["id"]
    # ---- playback ----
    pid = approved("view")
    r = g.get(f"/api/recording-requests/{pid}/play-stream")
    ok("playback streams footage", r.status_code == 200 and b"JPEGDATA" in r.content and "multipart" in r.headers["content-type"])
    ok("go2rtc stream created with ffmpeg mjpeg + deleted after", any(m == "PUT" and "ffmpeg%3A" in p and "video%3Dmjpeg" in p and "play" in p for m, p in calls) and (time.sleep(0.3) or any(m == "DEL" for m, p in calls)))
    row = [x for x in g.get("/api/recording-requests").json() if x["id"] == pid][0]
    ok("playback marks request done (used_ts)", row["used_ts"] is not None)
    r = g.get(f"/api/recording-requests/{pid}/play-stream"); ok("second view blocked (needs new request)", r.status_code == 403)
    # ---- no footage: nothing used ----
    Path(os.environ["MODE_FILE"]).write_text("nofootage"); nid2 = approved("view")
    r = g.get(f"/api/recording-requests/{nid2}/play-stream"); ok("no footage -> 502 and NOT marked done", r.status_code == 502 and [x for x in g.get("/api/recording-requests").json() if x["id"] == nid2][0]["used_ts"] is None)
    Path(os.environ["MODE_FILE"]).write_text("ok")
    # ---- download ----
    did = approved("download"); item = [x for x in g.get("/api/recording-requests").json() if x["id"] == did][0]
    ok("export starts", g.post(f"/api/recording-requests/{did}/export").json()["state"] in ("running", "ready"))
    for _ in range(60):
        st = g.get(f"/api/recording-requests/{did}/export").json()
        if st["state"] != "running": break
        time.sleep(0.5)
    ok("export ready (mp4 name keeps Camera_Location_Date_HASH format)", st["state"] == "ready" and st["filename"] == f"IT_Department_North_Campus_{time.strftime('%d-%m-%Y', time.localtime(item['start_ts']))}_{item['hash_id']}.mp4")
    r = g.get(f"/api/recording-requests/{did}/file")
    ok("file is a real mp4 with correct filename", r.status_code == 200 and r.content[4:8] == b"ftyp" and st["filename"] in r.headers["content-disposition"])
    saved = tmp / "dl.mp4"; saved.write_bytes(r.content)
    info = g.get(f"/api/recording-requests/{did}/info.txt")
    ok("txt companion has Export ID + matching SHA-256", info.status_code == 200 and item["hash_id"] in info.text and hashlib.sha256(r.content).hexdigest() in info.text)
    time.sleep(0.5)
    row = [x for x in g.get("/api/recording-requests").json() if x["id"] == did][0]
    ok("download marks request done", row["used_ts"] is not None)
    ok("second download blocked", g.get(f"/api/recording-requests/{did}/file").status_code == 403 and g.post(f"/api/recording-requests/{did}/export").status_code == 403)
    ok("temp mp4 removed after sending", not Path(app.EXPORT_DIR / str(did)).exists())
    ok("someone else cannot use my approval", c.get(f"/api/recording-requests/{approved('view')}/play-stream").status_code == 404)
    ok("audit has playback + download", app.q("SELECT COUNT(*) n FROM audit_log WHERE action IN ('recording_playback','recording_download')", one=True)["n"] == 2)
