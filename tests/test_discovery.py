"""Run: python tests/test_discovery.py   (mock Hikvision/Dahua web APIs + mock RTSP; no real hardware needed)"""
import asyncio, hashlib, http.server, os, re, secrets, sqlite3, sys, tempfile, threading
from pathlib import Path

os.environ["NVR_DATA"] = tempfile.mkdtemp(); os.environ["PER_CAMERA_STATUS"] = "1"; os.environ["ADMIN_PASSWORD"] = "test-only-admin-password"
os.environ["GO2RTC_URL"] = "http://127.0.0.1:1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
USER, PW = "viewer", "p@ss word"

# ---------- mock NVR: web API (digest auth like real Hikvision) ----------
HIK = {1: ("Gate 1", "192.168.254.11", 8000, True), 2: ("Lobby", "192.168.254.12", 8000, True), 3: ("Store", "192.168.254.13", 8000, False), 4: ("Lift", "192.168.254.14", 8000, True)}
RTSP_OK = {1, 2, 3, 4}
NS = 'xmlns="http://www.isapi.org/ver20/XMLSchema"'
NONCE = secrets.token_hex(8)
BAD = {"web": 0, "rtsp": 0}  # login attempts with a wrong password that reached the mock NVR

def digest_ok(hdr, method, uri):
    if not hdr or not hdr.startswith("Digest"):
        return False
    d = dict(re.findall(r'(\w+)="?([^",]*)"?', hdr))
    ha1 = hashlib.md5(f"{USER}:isapi:{PW}".encode()).hexdigest(); ha2 = hashlib.md5(f"{method}:{d.get('uri')}".encode()).hexdigest()
    want = hashlib.md5(f"{ha1}:{d.get('nonce')}:{d.get('nc')}:{d.get('cnonce')}:auth:{ha2}".encode()).hexdigest()
    return d.get("username") == USER and d.get("response") == want

class Web(http.server.BaseHTTPRequestHandler):
    kind = "hik"
    def log_message(self, *a): pass
    def send(self, code, body="", ctype="application/xml", extra=None):
        self.send_response(code)
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.send_header("Content-Type", ctype); self.end_headers(); self.wfile.write(body.encode())
    def do_GET(self):
        h = self.headers.get("Authorization")
        if self.kind == "hik" and h and not digest_ok(h, "GET", self.path): BAD["web"] += 1
        if self.kind == "hik" and not digest_ok(h, "GET", self.path):
            return self.send(401, "", extra={"WWW-Authenticate": f'Digest realm="isapi", qop="auth", nonce="{NONCE}", opaque="x"'})
        p = self.path
        if self.kind == "hik":
            if p.endswith("/System/deviceInfo"):
                return self.send(200, f'<DeviceInfo {NS}><deviceName>HIM NVR</deviceName><model>DS-7608NI-K2</model></DeviceInfo>')
            if p.endswith("/InputProxy/channels"):
                items = "".join(f'<InputProxyChannel><id>{n}</id><name>{v[0]}</name><sourceInputPortDescriptor><proxyProtocol>HIKVISION</proxyProtocol><ipAddress>{v[1]}</ipAddress><managePortNo>{v[2]}</managePortNo></sourceInputPortDescriptor></InputProxyChannel>' for n, v in HIK.items())
                return self.send(200, f'<InputProxyChannelList {NS}>{items}</InputProxyChannelList>')
            if p.endswith("/channels/status"):
                items = "".join(f'<InputProxyChannelStatus><id>{n}</id><online>{"true" if v[3] else "false"}</online></InputProxyChannelStatus>' for n, v in HIK.items())
                return self.send(200, f'<InputProxyChannelStatusList {NS}>{items}</InputProxyChannelStatusList>')
            return self.send(404)
        # dahua / cp plus (basic auth)
        import base64
        if h != "Basic " + base64.b64encode(f"{USER}:{PW}".encode()).decode():
            return self.send(401, "", extra={"WWW-Authenticate": 'Basic realm="nvr"'})
        if "getSystemInfo" in p: return self.send(200, "deviceType=NVR4208-8P\r\nserialNumber=X1\r\n", "text/plain")
        if "name=ChannelTitle" in p: return self.send(200, "".join(f"table.ChannelTitle[{i}].Name={n}\r\n" for i, n in enumerate(["Entry", "Parking", "Corridor"])), "text/plain")
        if "name=RemoteDevice" in p: return self.send(200, "".join(f"table.RemoteDevice[{i}].Address=10.1.1.{20+i}\r\ntable.RemoteDevice[{i}].Port=37777\r\ntable.RemoteDevice[{i}].Enable=true\r\n" for i in range(3)), "text/plain")
        return self.send(404)

def serve_web(kind):
    h = type("H", (Web,), {"kind": kind}); s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s.server_address[1]

# ---------- mock RTSP (digest) ----------
async def rtsp_conn(r, w):
    try:
        while True:
            req = (await r.readuntil(b"\r\n\r\n")).decode()
            line = req.split("\r\n")[0]; uri = line.split()[1]
            m = re.search(r"Channels/(\d+)02|channel=(\d+)", uri) or re.search(r"/(\d+)$", uri); ch = int([g for g in m.groups() if g][0]) if m else 0
            auth = re.search(r"Authorization: (.+)", req)
            if not auth:
                w.write(f'RTSP/1.0 401 Unauthorized\r\nCSeq: 1\r\nWWW-Authenticate: Digest realm="rtsp", nonce="{NONCE}"\r\n\r\n'.encode()); await w.drain(); continue
            d = dict(re.findall(r'(\w+)="?([^",]*)"?', auth.group(1)))
            ha1 = hashlib.md5(f"{USER}:rtsp:{PW}".encode()).hexdigest(); ha2 = hashlib.md5(f"DESCRIBE:{d.get('uri')}".encode()).hexdigest()
            good = d.get("response") == hashlib.md5(f"{ha1}:{d.get('nonce')}:{ha2}".encode()).hexdigest() and d.get("username") == USER
            if not good: BAD["rtsp"] += 1
            code = "401 Unauthorized" if not good else ("200 OK" if ch in RTSP_OK else "404 Not Found")
            w.write(f"RTSP/1.0 {code}\r\nCSeq: 1\r\n\r\n".encode()); await w.drain()
    except Exception: pass
    finally: w.close()

def serve_rtsp():
    out = {}; ready = threading.Event()
    def run():
        loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
        srv = loop.run_until_complete(asyncio.start_server(rtsp_conn, "127.0.0.1", 0)); out["port"] = srv.sockets[0].getsockname()[1]; ready.set(); loop.run_forever()
    threading.Thread(target=run, daemon=True).start(); ready.wait(); return out["port"]

def closed_port():
    import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def ok(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c: sys.exit(1)

HW, DW, RP = serve_web("hik"), serve_web("dahua"), serve_rtsp()
import discover
run = asyncio.run

# ---- discovery ----
r = run(discover.discover_nvr("hikvision", "127.0.0.1", HW, RP, USER, PW))
ok(r["method"] == "api" and r["count"] == 4 and r["online"] == 3, "Hikvision: 4 cameras found, 3 online (via ISAPI + digest auth)")
ok(r["model"].startswith("DS-7608NI-K2") and r["channels"][2]["online"] is False, "Hikvision: model read, offline camera flagged")
ok(r["channels"][0]["src_ip"] == "192.168.254.11" and r["channels"][0]["src_port"] == 8000 and r["channels"][0]["name"] == "Gate 1", "Hikvision: camera name, IP and port parsed")
r = run(discover.discover_nvr("cpplus", "127.0.0.1", DW, RP, USER, PW))
ok(r["status_known"] is False and all(c["online"] is None for c in r["channels"]) and r["model"] == "NVR4208-8P", "CP Plus: camera status is reported as unknown, not as online")
ok(r["method"] == "api" and [c["name"] for c in r["channels"]] == ["Entry", "Parking", "Corridor"] and r["channels"][1]["src_ip"] == "10.1.1.21" and r["channels"][1]["src_port"] == 37777, "CP Plus/Dahua: names + camera IP/port parsed")
r = run(discover.discover_nvr("hikvision", "127.0.0.1", closed_port(), RP, USER, PW, 8))
ok(r["method"] == "probe" and r["count"] == 4 and r["notes"], "Web port closed: falls back to RTSP probe and finds 4 cameras")
def err(coro):
    try: run(coro); return None
    except discover.DiscoveryError as e: return e
BAD.update(web=0, rtsp=0); e = err(discover.discover_nvr("hikvision", "127.0.0.1", HW, RP, USER, "wrong")); ok(e and e.code == "auth", "Wrong password -> clear 'rejected' error (no silent fallback)")
ok(BAD == {"web": 1, "rtsp": 0}, f"Wrong password = exactly 1 failed login on the NVR (got {BAD}); no basic retry, no RTSP fallback")
BAD.update(web=0, rtsp=0); e = err(discover.discover_nvr("generic", "127.0.0.1", HW, RP, USER, "wrong", 32)); ok(e and e.code == "auth", "RTSP probe with wrong password -> auth error")
ok(BAD["rtsp"] == 1, f"RTSP probe over 32 channels with a wrong password = 1 failed login (got {BAD['rtsp']})")
e = err(discover.discover_nvr("hikvision", "127.0.0.1", closed_port(), closed_port(), USER, PW)); ok(e and e.code == "unreachable", "Nothing listening -> 'cannot reach' error")
e = err(discover.discover_nvr("hikvision", "169.254.169.254", 80, 554, USER, PW)); ok(e is not None, "Link-local address rejected")
t = run(discover.test_camera("hikvision", "127.0.0.1", RP, USER, PW)); ok(t["ok"], "Single camera test: ok")
t = run(discover.test_camera("hikvision", "127.0.0.1", RP, USER, "bad")); ok(not t["ok"] and t["status"] == "auth", "Single camera test: wrong password")
t = run(discover.test_camera("cpplus", "127.0.0.1", RP, USER, PW)); ok(t["ok"], "Single camera test: CP Plus path (query string) ok")
ok(run(discover.channel_status("hikvision", "127.0.0.1", HW, USER, PW)) == {1: True, 2: True, 3: False, 4: True}, "Live per-camera status read from NVR")

# ---- API ----
from fastapi.testclient import TestClient
import app as A
with TestClient(A.app) as adm:
    adm.post("/api/login", json={"username": "admin", "password": "test-only-admin-password"})
    l1 = adm.post("/api/admin/locations", json={"name": "OPD"}).json()["id"]
    body = dict(vendor="hikvision", ip="127.0.0.1", web_port=HW, port=RP, username=USER, password=PW)
    d = adm.post("/api/admin/discover", json=body); ok(d.status_code == 200 and d.json()["count"] == 4, "API /discover works")
    ok(adm.post("/api/admin/discover", json=body | {"password": "x"}).status_code == 400, "API /discover bad login -> 400 (not 401, so no forced sign-out)")
    ok(adm.post("/api/admin/test-camera", json=body).json()["ok"], "API /test-camera works")
    n = adm.post("/api/admin/nvrs", json=body | {"location_id": l1, "name": "OPD NVR", "cameras": d.json()["channels"]}).json()
    ok(n["cameras"] == 4, "NVR saved with the 4 discovered cameras")
    ov = adm.get("/api/admin/overview").json()
    ok(ov["nvrs"][0]["kind"] == "nvr" and ov["nvrs"][0]["web_port"] == HW and "cred" not in str(ov), "overview shows kind/web_port, no credentials")
    cams = {c["channel"]: c for c in ov["cameras"]}
    ok(cams[1]["src_ip"] == "192.168.254.11" and cams[1]["src_port"] == 8000 and cams[3]["active"] == 0 and cams[1]["active"] == 1, "camera IP/port stored; offline camera inactive, others active")
    loc = adm.get("/api/locations").json()[0]; ok((loc["total"], loc["active"]) == (4, 3), "location shows 3 of 4 online")
    ok(A.rtsp_url(1).endswith("/Streaming/Channels/102#video=mjpeg") and A.rtsp_url(1).startswith("ffmpeg:rtsp://"), "stream URL built from NVR channel")
    # status refresh picks up a camera that came back
    HIK[3] = HIK[3][:3] + (True,)
    run(A.status_sync())
    ok({c["channel"]: c["active"] for c in adm.get("/api/admin/overview").json()["cameras"]}[3] == 1, "status sync: camera 3 back online without re-adding")
    # default (PER_CAMERA_STATUS off) behaves exactly like before: only the NVR being up counts
    A.PER_CAMERA = False; A.q("UPDATE cameras SET src_online=0 WHERE id=1", commit=True); A.health_once()
    ok(A.q("SELECT active FROM cameras WHERE id=1", one=True)["active"] == 1, "status feature OFF: camera still follows NVR-level status only")
    A.PER_CAMERA = True; A.health_once()
    ok(A.q("SELECT active FROM cameras WHERE id=1", one=True)["active"] == 0, "status feature ON: camera reported offline is inactive")
    A.q("UPDATE cameras SET src_online=1 WHERE id=1", commit=True); A.health_once()
    dz = adm.post("/api/admin/discover", json=body | {"vendor": "cpplus", "web_port": DW}).json()
    nd = adm.post("/api/admin/nvrs", json=body | {"vendor": "cpplus", "location_id": l1, "name": "CP NVR", "cameras": dz["channels"]}).json()
    rows = A.q("SELECT src_online, active FROM cameras WHERE nvr_id=?", (nd["id"],))
    ok(len(rows) == 3 and all(r["src_online"] is None and r["active"] == 1 for r in rows), "unknown status saved as NULL, cameras count as online while the NVR is up")
    A.q("DELETE FROM nvrs WHERE id=?", (nd["id"],), commit=True)  # test cleanup (API delete asks for a password)
    # a rejected login must not be retried every minute (would lock the NVR account)
    adm.put(f"/api/admin/nvrs/{n['id']}/credentials", json={"username": USER, "password": "old-password"})
    BAD.update(web=0, rtsp=0); run(A.status_sync()); run(A.status_sync()); run(A.status_sync())
    ok(BAD["web"] == 1 and A.STATUS_BLOCK.get(n["id"]), f"status sync with a bad saved login: 1 failed attempt, then backs off (got {BAD['web']})")
    adm.put(f"/api/admin/nvrs/{n['id']}/credentials", json={"username": USER, "password": PW})
    ok(n["id"] not in A.STATUS_BLOCK, "saving a new login clears the back-off")
    # sync adds new camera
    HIK[5] = ("Roof", "192.168.254.15", 8000, True); RTSP_OK.add(5)
    s = adm.post(f"/api/admin/nvrs/{n['id']}/sync").json(); ok(s["found"] == 5 and s["added"] == 1, "Refresh cameras: 1 new camera added")
    ok(len(adm.get("/api/admin/overview").json()["cameras"]) == 5, "5 cameras after refresh")
    # direct camera
    c = adm.post("/api/admin/nvrs", json={"kind": "camera", "location_id": l1, "name": "Pharmacy Door", "vendor": "cpplus", "ip": "127.0.0.1", "port": RP, "username": USER, "password": PW}).json()
    ok(c["cameras"] == 1, "single camera saved as one device with one camera")
    cid = max(x["id"] for x in adm.get("/api/admin/overview").json()["cameras"]); ok("channel=1&subtype=1" in A.rtsp_url(cid), "single camera stream URL uses its own IP and login")
    ok(adm.post(f"/api/admin/nvrs/{c['id']}/sync").status_code == 400, "single camera has no 'refresh list'")
    ok(adm.post("/api/admin/nvrs", json=body | {"location_id": l1, "name": "x", "ip": "169.254.1.1"}).status_code == 400, "saving a link-local IP is rejected")
    # access control
    adm.post("/api/admin/users", json={"username": "viewer1", "password": "viewerpass1", "role": "user"})
    with TestClient(A.app) as v:
        v.post("/api/login", json={"username": "viewer1", "password": "viewerpass1"})
        ok(v.post("/api/admin/discover", json=body).status_code == 403 and v.post(f"/api/admin/nvrs/{n['id']}/sync").status_code == 403, "normal users cannot discover/refresh")
        ok("src_ip" not in str(v.get(f"/api/locations/{l1}/cameras").json()), "viewers never receive camera IPs")

# ---- migration of an existing database ----
d2 = tempfile.mkdtemp(); db = sqlite3.connect(Path(d2) / "nvr.db")
db.executescript("""CREATE TABLE locations(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE nvrs(id INTEGER PRIMARY KEY, location_id INTEGER NOT NULL, name TEXT NOT NULL, ip TEXT NOT NULL, port INTEGER NOT NULL DEFAULT 554, vendor TEXT NOT NULL DEFAULT 'hikvision', cred_enc TEXT NOT NULL, online INTEGER NOT NULL DEFAULT 0, last_check REAL);
CREATE TABLE cameras(id INTEGER PRIMARY KEY, nvr_id INTEGER NOT NULL, name TEXT NOT NULL, channel INTEGER NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, active INTEGER NOT NULL DEFAULT 0);
INSERT INTO locations VALUES(1,'Old'); INSERT INTO nvrs(id,location_id,name,ip,cred_enc) VALUES(1,1,'Old NVR','10.0.0.1','x'); INSERT INTO cameras(nvr_id,name,channel) VALUES(1,'Old cam',1);""")
db.commit(); db.close()
A.DB_PATH = Path(d2) / "nvr.db"
with TestClient(A.app):
    con = sqlite3.connect(A.DB_PATH); con.row_factory = sqlite3.Row
    nv = con.execute("SELECT kind,web_port FROM nvrs").fetchone(); cm = {r[1] for r in con.execute("PRAGMA table_info(cameras)")}
    ok(tuple(nv) == ("nvr", 80) and {"src_ip", "src_port", "src_online"} <= cm, "old database upgraded in place; existing NVR keeps working")
print("ALL OK")
