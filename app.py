"""NVR Camera Dashboard v1 — FastAPI. Users log in to the dashboard only; NVR creds stay server-side."""

import asyncio, hashlib, io, math, os, re, secrets, shutil, socket, sqlite3, subprocess, tempfile, threading, time
from contextlib import asynccontextmanager, closing
from pathlib import Path
from typing import Literal
from urllib.parse import quote

import httpx

import bulk
import discover
from cryptography.fernet import Fernet
from fastapi import Body, Depends, FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from starlette.background import BackgroundTask
from fastapi.staticfiles import StaticFiles
from itsdangerous import BadSignature, URLSafeTimedSerializer
from pydantic import BaseModel, Field

BASE = Path(__file__).parent
DATA = Path(os.environ.get("NVR_DATA", BASE / "data"))
DATA.mkdir(exist_ok=True)
DB_PATH = DATA / "nvr.db"
GO2RTC = os.environ.get("GO2RTC_URL", "http://127.0.0.1:1984")
SESSION_HOURS = int(os.environ.get("SESSION_HOURS", "8"))
OFFICE_SESSION_HOURS = int(os.environ.get("OFFICE_SESSION_HOURS", "720"))  # office TV logins: ~30 days, no repeated login
SECURE_COOKIE = os.environ.get("SECURE_COOKIE", "0") == "1"  # set 1 behind HTTPS


def _secret(name, env):
    if os.environ.get(env):
        return os.environ[env].encode()
    p = DATA / name
    if not p.exists():
        p.write_bytes(Fernet.generate_key())
        p.chmod(0o600)
    return p.read_bytes()


FERNET = Fernet(_secret(".key", "NVR_KEY"))
SIGNER = URLSafeTimedSerializer(_secret(".secret", "NVR_SECRET").decode())

# RTSP path templates per vendor ({ch} = channel number). Sub-stream for light load.
RTSP = {
    "hikvision": "/Streaming/Channels/{ch}02",
    "cpplus": "/cam/realmonitor?channel={ch}&subtype=1",
    "dahua": "/cam/realmonitor?channel={ch}&subtype=1",
    "generic": "/{ch}",
}
# Main-stream (full resolution) paths, used only for a single camera's own full-screen/live-preview
# page (never the multi-camera grid - that stays on the light sub-stream above).
RTSP_HD = {
    "hikvision": "/Streaming/Channels/{ch}01",
    "cpplus": "/cam/realmonitor?channel={ch}&subtype=0",
    "dahua": "/cam/realmonitor?channel={ch}&subtype=0",
    "generic": "/{ch}",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS locations(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS areas(id INTEGER PRIMARY KEY, location_id INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
  name TEXT NOT NULL, UNIQUE(location_id, name));
CREATE TABLE IF NOT EXISTS nvrs(id INTEGER PRIMARY KEY, location_id INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
  name TEXT NOT NULL, ip TEXT NOT NULL, port INTEGER NOT NULL DEFAULT 554, vendor TEXT NOT NULL DEFAULT 'hikvision',
  cred_enc TEXT NOT NULL, online INTEGER NOT NULL DEFAULT 0, last_check REAL,
  kind TEXT NOT NULL DEFAULT 'nvr', web_port INTEGER NOT NULL DEFAULT 80, retention_days INTEGER);
CREATE TABLE IF NOT EXISTS cameras(id INTEGER PRIMARY KEY, nvr_id INTEGER NOT NULL REFERENCES nvrs(id) ON DELETE CASCADE,
  name TEXT NOT NULL, channel INTEGER NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, active INTEGER NOT NULL DEFAULT 0,
  area_id INTEGER REFERENCES areas(id) ON DELETE SET NULL, src_ip TEXT, src_port INTEGER, src_online INTEGER);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, pw_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'user', all_locations INTEGER NOT NULL DEFAULT 1, disabled INTEGER NOT NULL DEFAULT 0,
  all_areas INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS user_locations(user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
  location_id INTEGER REFERENCES locations(id) ON DELETE CASCADE, PRIMARY KEY(user_id, location_id));
CREATE TABLE IF NOT EXISTS user_areas(user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
  area_id INTEGER REFERENCES areas(id) ON DELETE CASCADE, PRIMARY KEY(user_id, area_id));
CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY, ts REAL NOT NULL, username TEXT, action TEXT, detail TEXT, ip TEXT, location TEXT);
CREATE TABLE IF NOT EXISTS recording_requests(
  id INTEGER PRIMARY KEY, request_key TEXT UNIQUE NOT NULL, requester TEXT NOT NULL,
  camera_id INTEGER, camera_name TEXT NOT NULL, location TEXT NOT NULL, area TEXT NOT NULL DEFAULT '',
  kind TEXT NOT NULL CHECK(kind IN ('view','download')), start_ts REAL NOT NULL, end_ts REAL NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','denied')),
  requested_ts REAL NOT NULL, decided_by TEXT NOT NULL DEFAULT '', decided_ts REAL,
  hash_id TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS password_resets(id INTEGER PRIMARY KEY, username TEXT NOT NULL, role TEXT NOT NULL DEFAULT '', reason TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'pending', token_hash TEXT NOT NULL, created_ts REAL NOT NULL, decided_by TEXT, decided_role TEXT, decided_ts REAL, decision_reason TEXT, used_ts REAL);
CREATE INDEX IF NOT EXISTS password_resets_token ON password_resets(token_hash);
CREATE TABLE IF NOT EXISTS hidden_items(username TEXT NOT NULL, kind TEXT NOT NULL, item_id INTEGER NOT NULL, PRIMARY KEY(username, kind, item_id));
CREATE TABLE IF NOT EXISTS signup_requests(id INTEGER PRIMARY KEY, username TEXT NOT NULL, pw_hash TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', token_hash TEXT NOT NULL, created_ts REAL NOT NULL, decided_by TEXT, decided_ts REAL, role TEXT, decision_reason TEXT);
CREATE INDEX IF NOT EXISTS signup_requests_token ON signup_requests(token_hash);
CREATE TABLE IF NOT EXISTS office_view_cameras(username TEXT NOT NULL, camera_id INTEGER NOT NULL REFERENCES cameras(id) ON DELETE CASCADE,
  sort_order INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(username, camera_id));
CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY, username TEXT NOT NULL, role TEXT NOT NULL,
  message TEXT NOT NULL, ts REAL NOT NULL, seen INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS keyword_rules(id INTEGER PRIMARY KEY, keyword TEXT NOT NULL, location TEXT NOT NULL DEFAULT '', area TEXT NOT NULL DEFAULT '');
CREATE UNIQUE INDEX IF NOT EXISTS keyword_rules_keyword ON keyword_rules(lower(keyword));
CREATE INDEX IF NOT EXISTS recording_requests_status_time ON recording_requests(status, requested_ts DESC);
CREATE INDEX IF NOT EXISTS recording_requests_requester_time ON recording_requests(requester, requested_ts DESC);
CREATE UNIQUE INDEX IF NOT EXISTS recording_requests_hash_id ON recording_requests(hash_id) WHERE hash_id != '';
"""


def db():
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def q(sql, args=(), one=False, commit=False):
    with closing(db()) as c:
        cur = c.execute(sql, args)
        rows = cur.fetchone() if one else cur.fetchall()
        if commit:
            c.commit()
            return cur.lastrowid
        return rows


def hash_pw(pw, salt=None):
    salt = salt or secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt.hex() + "$" + h.hex()


def check_pw(pw, stored):
    salt, h = stored.split("$")
    return secrets.compare_digest(
        hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex(), h
    )


def audit(user, action, detail="", ip="", location=""):
    q(
        "INSERT INTO audit_log(ts,username,action,detail,ip,location) VALUES(?,?,?,?,?,?)",
        (time.time(), user, action, detail, ip, location),
        commit=True,
    )


# ---------- auth ----------
FAILS: dict = {}  # key -> (count, first_ts)
MAX_FAILS, LOCK_SECS = 5, 300


def locked(key):
    n, ts = FAILS.get(key, (0, 0))
    if n >= MAX_FAILS and time.time() - ts < LOCK_SECS:
        return True
    if n >= MAX_FAILS:
        FAILS.pop(key, None)
    return False


def current_user(request: Request):
    tok = request.cookies.get("sid")
    if not tok:
        raise HTTPException(401, "Not logged in")
    try:
        payload = SIGNER.loads(tok)
        uid = payload["uid"]
    except BadSignature:
        raise HTTPException(401, "Session expired")
    u = q("SELECT * FROM users WHERE id=? AND disabled=0", (uid,), one=True)
    if not u:
        raise HTTPException(401, "Invalid user")
    allowed_hours = OFFICE_SESSION_HOURS if u["role"] == "office" else SESSION_HOURS
    if time.time() - payload.get("iat", 0) > allowed_hours * 3600:
        raise HTTPException(401, "Session expired")
    return u


def admin_user(u=Depends(current_user)):
    if u["role"] != "admin":
        raise HTTPException(403, "Admin only")
    return u


def access_manager(u=Depends(current_user)):
    if u["role"] not in ("admin", "manager"):
        raise HTTPException(403, "Admin or manager access required")
    return u


def recording_reviewer(u=Depends(current_user)):
    if u["role"] not in ("admin", "manager", "it_support"):
        raise HTTPException(403, "Admin, manager or IT Support access required")
    return u


class DeleteConfirm(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)


class FeedbackIn(BaseModel):
    message: str = Field(min_length=3, max_length=2000)


class ClearAuditRequest(BaseModel):
    password: str = Field(min_length=1, max_length=256)
    mode: Literal["all", "duration", "range", "selected"]
    start_ts: float | None = None
    end_ts: float | None = None
    days: int = Field(default=0, ge=0, le=36500)
    hours: int = Field(default=0, ge=0, le=23)
    minutes: int = Field(default=0, ge=0, le=59)
    ids: list[int] = Field(default_factory=list, max_length=1000)


class RecordingRequestIn(BaseModel):
    camera_id: int
    kind: Literal["view", "download"]
    start_ts: float
    end_ts: float
    reason: str = Field("", max_length=300)


class RecordingDecision(BaseModel):
    status: Literal["approved", "denied"]
    reason: str = Field("", max_length=300)


def confirm_delete_actor(u, b: DeleteConfirm, target: str, location: str = ""):
    # Bind the destructive action to the currently authenticated account and re-check its password.
    if b.username != u["username"] or not check_pw(b.password, u["pw_hash"]):
        audit(
            u["username"],
            "delete_denied",
            f"Deletion confirmation failed for {target}; username_match={b.username == u['username']}",
            location=location,
        )
        raise HTTPException(403, "Confirmation must match the signed-in admin account and password")


def allowed_ids(u):
    if u["role"] == "admin" or u["all_locations"]:
        return [r["id"] for r in q("SELECT id FROM locations")]
    return [r["location_id"] for r in q("SELECT location_id FROM user_locations WHERE user_id=?", (u["id"],))]


def need_location(u, loc_id):
    if loc_id not in allowed_ids(u):
        raise HTTPException(403, "No access to this location")


def allowed_area_ids(u):
    if u["role"] not in ("user", "it_support") or u["all_areas"]:
        return None
    return {r["area_id"] for r in q("SELECT area_id FROM user_areas WHERE user_id=?", (u["id"],))}


def need_camera_area(u, area_id):
    allowed = allowed_area_ids(u)
    if allowed is not None and area_id not in allowed:
        raise HTTPException(403, "No access to this camera area")


# ---------- go2rtc ----------
REGISTERED: set = set()
PREVIEW_AUDIT: dict[tuple[int, int], float] = {}


def nvr_creds(enc):
    user, pw = FERNET.decrypt(enc.encode()).decode().split("\n", 1)
    return user, pw


def rtsp_url(cam_id, hd=False):
    r = q(
        """SELECT c.channel, n.ip, n.port, n.vendor, n.cred_enc FROM cameras c JOIN nvrs n ON n.id=c.nvr_id WHERE c.id=?""",
        (cam_id,),
        one=True,
    )
    if not r:
        raise HTTPException(404, "Camera not found")
    user, pw = FERNET.decrypt(r["cred_enc"].encode()).decode().split("\n", 1)
    table = RTSP_HD if hd else RTSP
    path = table.get(r["vendor"], table["generic"]).format(ch=r["channel"])
    # ffmpeg: converts H265/H264 camera video to MJPEG for the browser
    return (
        f"ffmpeg:rtsp://{quote(user, safe='')}:{quote(pw, safe='')}@{r['ip']}:{r['port']}{path}#video=mjpeg"
    )


async def ensure_stream(cam_id, hd=False):
    key = (cam_id, hd)
    if key in REGISTERED:
        return
    name = f"cam{cam_id}_hd" if hd else f"cam{cam_id}"
    async with httpx.AsyncClient(timeout=5) as c:
        try:
            r = await c.put(f"{GO2RTC}/api/streams", params={"name": name, "src": rtsp_url(cam_id, hd)})
        except httpx.HTTPError:
            raise HTTPException(503, "Stream gateway (go2rtc) not reachable")
        if r.status_code >= 400:
            raise HTTPException(502, "Gateway rejected stream")
    REGISTERED.add(key)


# ---------- health check ----------
def tcp_ok(ip, port):
    try:
        with socket.create_connection((ip, port), timeout=3):
            return True
    except OSError:
        return False


def health_once():
    for n in q("SELECT id, ip, port FROM nvrs"):
        ok = int(tcp_ok(n["ip"], n["port"]))
        q("UPDATE nvrs SET online=?, last_check=? WHERE id=?", (ok, time.time(), n["id"]), commit=True)
        q(
            f"UPDATE cameras SET active = ? * enabled * {cam_factor()} WHERE nvr_id=?",
            (ok, n["id"]),
            commit=True,
        )


# Per-camera online status from the NVR is OFF unless PER_CAMERA_STATUS=1 (Hikvision only). Off = behaviour exactly as before.
PER_CAMERA = os.environ.get("PER_CAMERA_STATUS", "0") == "1"


def cam_factor():
    return "COALESCE(src_online,1)" if PER_CAMERA else "1"


STATUS_BLOCK: dict[
    int, float
] = {}  # nvr id -> don't ask again until (after a rejected login, so the NVR never locks the account)


async def status_sync():
    """Asks each online Hikvision NVR which of its cameras are really connected (not just whether the NVR is up)."""
    rows = [
        n
        for n in q(
            "SELECT id, ip, web_port, vendor, cred_enc FROM nvrs WHERE kind='nvr' AND online=1 AND vendor='hikvision'"
        )
        if STATUS_BLOCK.get(n["id"], 0) <= time.time()
    ]

    async def one(n):
        try:
            user, pw = nvr_creds(n["cred_enc"])
            st = await asyncio.wait_for(
                discover.channel_status(n["vendor"], n["ip"], n["web_port"], user, pw), 10
            )
        except discover.DiscoveryError as e:
            if e.code == "auth":
                STATUS_BLOCK[n["id"]] = (
                    time.time() + 3600
                )  # wrong/old login or no permission: stop for an hour
            return
        except Exception:
            return  # old firmware etc.: the NVR-level check still applies

        def apply():
            for ch, on in (st or {}).items():
                q(
                    "UPDATE cameras SET src_online=? WHERE nvr_id=? AND channel=?",
                    (int(on), n["id"], ch),
                    commit=True,
                )
            q(f"UPDATE cameras SET active = enabled * {cam_factor()} WHERE nvr_id=?", (n["id"],), commit=True)

        if st:
            await asyncio.to_thread(apply)

    await asyncio.gather(*(one(n) for n in rows))


async def health_loop():
    while True:
        try:
            await asyncio.to_thread(health_once)
            if PER_CAMERA:
                await status_sync()
        except Exception as e:  # keep loop alive
            print("health error:", e)
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app):
    with closing(db()) as c:
        first_rules = not c.execute("SELECT 1 FROM sqlite_master WHERE name='keyword_rules'").fetchone()
        c.executescript(SCHEMA)
        c.commit()
        if first_rules:  # starter keyword rules for bulk import (editable in Manage > Bulk import)
            c.executemany(
                "INSERT OR IGNORE INTO keyword_rules(keyword,location,area) VALUES(?,?,?)",
                [("O.B.", "Old Block-A", ""), ("N.B.", "New Block-B", "")],
            )
            c.commit()
        user_cols = {r["name"] for r in c.execute("PRAGMA table_info(users)")}
        if "all_areas" not in user_cols:
            c.execute("ALTER TABLE users ADD COLUMN all_areas INTEGER NOT NULL DEFAULT 1")
            c.commit()
        c.execute("UPDATE users SET role='user' WHERE role='viewer'")
        c.commit()
        camera_cols = {r["name"] for r in c.execute("PRAGMA table_info(cameras)")}
        if "area_id" not in camera_cols:
            c.execute(
                "ALTER TABLE cameras ADD COLUMN area_id INTEGER REFERENCES areas(id) ON DELETE SET NULL"
            )
            c.commit()
        for table, cols in (
            (
                "nvrs",
                (
                    ("kind", "TEXT NOT NULL DEFAULT 'nvr'"),
                    ("web_port", "INTEGER NOT NULL DEFAULT 80"),
                    ("retention_days", "INTEGER"),
                ),
            ),
            (
                "cameras",
                (
                    ("src_ip", "TEXT"),
                    ("src_port", "INTEGER"),
                    ("src_online", "INTEGER"),
                    ("location_id", "INTEGER"),
                ),
            ),
            (
                "recording_requests",
                (
                    ("reason", "TEXT NOT NULL DEFAULT ''"),
                    ("decision_reason", "TEXT NOT NULL DEFAULT ''"),
                    ("used_ts", "REAL"),
                ),
            ),
            ("feedback", (("seen", "INTEGER NOT NULL DEFAULT 0"),)),
        ):
            have = {r["name"] for r in c.execute(f"PRAGMA table_info({table})")}
            for col, ddl in cols:
                if col not in have:
                    c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
            c.commit()
        audit_cols = {r["name"] for r in c.execute("PRAGMA table_info(audit_log)")}
        if "location" not in audit_cols:
            c.execute("ALTER TABLE audit_log ADD COLUMN location TEXT")
            c.commit()
        c.execute("""UPDATE audit_log SET location=(SELECT name FROM locations WHERE id=CAST(audit_log.detail AS INTEGER))
                     WHERE action='view_location' AND location IS NULL AND detail GLOB '[0-9]*'""")
        c.execute("""UPDATE audit_log SET detail='Opened location cameras'
                     WHERE action='view_location' AND detail GLOB '[0-9]*'""")
        c.execute("""UPDATE audit_log SET location=(SELECT l.name FROM nvrs n JOIN locations l ON l.id=n.location_id
                     WHERE instr(audit_log.detail,n.ip)>0 LIMIT 1)
                     WHERE action='add_nvr' AND location IS NULL""")
        c.commit()
    if not q("SELECT 1 FROM users WHERE role='admin'", one=True):
        # Fail closed on a new database; never create an account with a known default.
        pw = os.environ.get("ADMIN_PASSWORD")
        if not pw or len(pw) < 12:
            raise RuntimeError(
                "Set ADMIN_PASSWORD to a unique password of at least 12 characters before first startup."
            )
        q("INSERT INTO users(username,pw_hash,role) VALUES('admin',?,'admin')", (hash_pw(pw),), commit=True)
        print("First run: admin account created from ADMIN_PASSWORD; the password is not logged.")
    _new_rc = not (DATA / "recovery_code.txt").exists()
    _recovery_code()
    if _new_rc:
        print(
            f"\n*** Recovery code for 'forgot password' (admin/manager/IT Support) saved in {DATA / 'recovery_code.txt'} - keep this file safe ***\n"
        )
    t = asyncio.create_task(health_loop())
    yield
    t.cancel()


app = FastAPI(title="NVR Dashboard", lifespan=lifespan, docs_url=None, redoc_url=None)


@app.middleware("http")
async def sec_headers(request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data: blob:; connect-src 'self' ws: wss:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' data: https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'"
    )
    return resp


# ---------- public/auth routes ----------
class Login(BaseModel):
    username: str
    password: str


@app.post("/api/login")
def login(body: Login, request: Request, response: Response):
    ip = request.client.host if request.client else ""
    key = f"{body.username.lower()}|{ip}"
    if locked(key):
        raise HTTPException(429, "Too many attempts. Try again in a few minutes.")
    u = q("SELECT * FROM users WHERE username=? AND disabled=0", (body.username,), one=True)
    if not u or not check_pw(body.password, u["pw_hash"]):
        n, ts = FAILS.get(key, (0, time.time()))
        FAILS[key] = (n + 1, ts)
        audit(body.username, "login_failed", "", ip)
        raise HTTPException(401, "Wrong username or password")
    FAILS.pop(key, None)
    session_hours = OFFICE_SESSION_HOURS if u["role"] == "office" else SESSION_HOURS
    response.set_cookie(
        "sid",
        SIGNER.dumps({"uid": u["id"], "iat": time.time()}),
        httponly=True,
        samesite="strict",
        secure=SECURE_COOKIE,
        max_age=session_hours * 3600,
    )
    audit(u["username"], "login", "", ip)
    return {"username": u["username"], "role": u["role"]}


@app.post("/api/logout")
def logout(response: Response, u=Depends(current_user)):
    response.delete_cookie("sid")
    audit(u["username"], "logout")
    return {"ok": True}


@app.get("/api/me")
def me(u=Depends(current_user)):
    return {"username": u["username"], "role": u["role"]}


class PwChange(BaseModel):
    old: str
    new: str = Field(min_length=8)


@app.post("/api/me/password")
def change_pw(b: PwChange, u=Depends(current_user)):
    if not check_pw(b.old, u["pw_hash"]):
        raise HTTPException(400, "Old password wrong")
    q("UPDATE users SET pw_hash=? WHERE id=?", (hash_pw(b.new), u["id"]), commit=True)
    audit(u["username"], "password_changed")
    return {"ok": True}


# ---------- signup (new user asks for an account) ----------
SIGNUP_REQ: dict = {}  # ip -> (count, first_ts): limits POST /api/signup (account creation attempts)
SIGNUP_STATUS_REQ: dict = {}  # ip -> (count, first_ts): a separate, looser limit for status polling
SIGNUP_VALID_SECS = 24 * 3600


def _ip_gate(store: dict, request: Request, limit: int = 10, window: int = 600) -> str:
    ip = request.client.host if request.client else ""
    n, ts = store.get(ip, (0, time.time()))
    if time.time() - ts > window:
        n, ts = 0, time.time()
    if n >= limit:
        raise HTTPException(429, "Too many attempts. Try again in a few minutes.")
    store[ip] = (n + 1, ts)
    return ip


class SignupIn(BaseModel):
    username: str = Field(min_length=3, max_length=40)
    password: str = Field(min_length=8, max_length=256)


@app.post("/api/signup")
def signup_request(b: SignupIn, request: Request):
    ip = _ip_gate(SIGNUP_REQ, request)
    username = b.username.strip()
    if q("SELECT 1 FROM users WHERE lower(username)=lower(?)", (username,), one=True):
        raise HTTPException(409, "That username is already taken.")
    tok = secrets.token_urlsafe(24)
    q(
        "UPDATE signup_requests SET status='replaced' WHERE lower(username)=lower(?) AND status='pending'",
        (username,),
        commit=True,
    )
    i = q(
        "INSERT INTO signup_requests(username,pw_hash,status,token_hash,created_ts) VALUES(?,?,'pending',?,?)",
        (username, hash_pw(b.password), _th(tok), time.time()),
        commit=True,
    )
    audit(username, "signup_request", f"Asked for a dashboard account (username: {username})", ip)
    return {"id": i, "token": tok}


@app.get("/api/signup/status")
def signup_status(token: str, request: Request):
    _ip_gate(SIGNUP_STATUS_REQ, request, limit=200, window=600)  # the login page polls this every 5s
    r = q("SELECT * FROM signup_requests WHERE token_hash=?", (_th(token),), one=True)
    if not r:
        return {"status": "unknown"}
    st = r["status"]
    if st == "approved" and time.time() - (r["decided_ts"] or 0) > SIGNUP_VALID_SECS:
        st = "expired"
    return {
        "status": st,
        "username": r["username"],
        "role": r["role"] or "",
        "decision_reason": r["decision_reason"] or "",
        "decided_by": r["decided_by"] or "",
    }


@app.get("/api/signup-requests")
def signup_requests_list(u=Depends(recording_reviewer)):
    rows = q(
        "SELECT id,username,status,created_ts,decided_by,decided_ts,role,decision_reason FROM signup_requests WHERE status!='replaced' ORDER BY (status='pending') DESC, created_ts DESC LIMIT 100"
    )
    hid = _hidden_set(u["username"])
    return [dict(r) | {"hidden": ("signup_review", r["id"]) in hid} for r in rows]


class SignupDecision(BaseModel):
    status: Literal["approved", "declined"]
    role: str = Field(default="user")
    reason: str = Field(default="", max_length=300)


@app.post("/api/signup-requests/{i}/decision")
def signup_decide(i: int, b: SignupDecision, u=Depends(recording_reviewer)):
    r = q("SELECT * FROM signup_requests WHERE id=?", (i,), one=True)
    if not r or r["status"] != "pending":
        raise HTTPException(400, "This request is no longer waiting.")
    if b.status == "declined":
        if len(b.reason.strip()) < 3:
            raise HTTPException(400, "Please write why you are declining.")
        q(
            "UPDATE signup_requests SET status='declined', decided_by=?, decided_ts=?, decision_reason=? WHERE id=?",
            (u["username"], time.time(), b.reason.strip(), i),
            commit=True,
        )
        audit(
            u["username"],
            "deny_signup",
            f"{u['username']} ({u['role']}) declined the signup request of {r['username']}. Reason: {b.reason.strip()}",
        )
        return {"ok": True}
    if b.role not in ("admin", "manager", "it_support", "user"):
        raise HTTPException(400, "role must be admin, manager, it_support or user")
    if q("SELECT 1 FROM users WHERE lower(username)=lower(?)", (r["username"],), one=True):
        q(
            "UPDATE signup_requests SET status='declined', decided_by=?, decided_ts=?, decision_reason=? WHERE id=?",
            (u["username"], time.time(), "That username was taken in the meantime.", i),
            commit=True,
        )
        raise HTTPException(409, "That username was taken in the meantime; the request was declined.")
    try:
        q(
            "INSERT INTO users(username,pw_hash,role,all_locations,all_areas) VALUES(?,?,?,1,1)",
            (r["username"], r["pw_hash"], b.role),
            commit=True,
        )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Username exists")
    q(
        "UPDATE signup_requests SET status='approved', decided_by=?, decided_ts=?, role=? WHERE id=?",
        (u["username"], time.time(), b.role, i),
        commit=True,
    )
    audit(
        u["username"],
        "approve_signup",
        f"{u['username']} ({u['role']}) approved the signup request of {r['username']} as role '{b.role}'. New account starts with access to all locations; restrict it from Manage > People if needed.",
    )
    return {"ok": True}


# ---------- forgot password ----------
# Admin / Manager / IT Support: reset directly with the server's recovery code (data/recovery_code.txt), logged with username + role.
# Normal users: send a request with a reason; any admin / manager / IT Support approves; the user then sets a new password on the login page.
RESET_PRIV = ("admin", "manager", "it_support")
RESET_VALID_SECS = 24 * 3600
SAME_PW_MSG = "New password cannot be the same as your old password. Choose a different one."
RESET_REQ: dict = {}  # ip -> (count, first_ts): at most 10 public reset calls per 10 minutes


def _recovery_code() -> str:
    f = DATA / "recovery_code.txt"
    if not f.exists():
        c = secrets.token_hex(8).upper()
        f.write_text("-".join(c[i : i + 4] for i in range(0, 16, 4)) + "\n", encoding="utf-8")
    return f.read_text(encoding="utf-8").strip()


def _reset_gate(request: Request):
    ip = request.client.host if request.client else ""
    n, ts = RESET_REQ.get(ip, (0, time.time()))
    if time.time() - ts > 600:
        n, ts = 0, time.time()
    if n >= 10:
        raise HTTPException(429, "Too many attempts. Try again in a few minutes.")
    RESET_REQ[ip] = (n + 1, ts)
    return ip


def _th(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


class PwResetAsk(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    reason: str = Field(min_length=5, max_length=300)


@app.post("/api/password-reset/request")
def pw_reset_request(b: PwResetAsk, request: Request):
    ip = _reset_gate(request)
    u = q("SELECT * FROM users WHERE username=? AND disabled=0", (b.username.strip(),), one=True)
    if not u:
        raise HTTPException(404, "This username was not found. Check the spelling.")
    if u["role"] in RESET_PRIV:
        raise HTTPException(
            400,
            "Admin, Manager and IT Support reset their own password with the recovery code (use the other tab).",
        )
    tok = secrets.token_urlsafe(24)
    q(
        "UPDATE password_resets SET status='replaced' WHERE username=? AND status IN ('pending','approved')",
        (u["username"],),
        commit=True,
    )
    i = q(
        "INSERT INTO password_resets(username,role,reason,status,token_hash,created_ts) VALUES(?,?,?,'pending',?,?)",
        (u["username"], u["role"], b.reason.strip(), _th(tok), time.time()),
        commit=True,
    )
    audit(
        u["username"],
        "pw_reset_request",
        f"Role: {u['role']}. Asked to reset password. Reason: {b.reason.strip()}",
        ip,
    )
    return {"id": i, "token": tok}


@app.get("/api/password-reset/status")
def pw_reset_status(token: str, request: Request):
    _reset_gate(request)
    r = q("SELECT * FROM password_resets WHERE token_hash=?", (_th(token),), one=True)
    if not r:
        return {"status": "unknown"}
    st = r["status"]
    if st == "approved" and time.time() - (r["decided_ts"] or 0) > RESET_VALID_SECS:
        st = "expired"
    return {
        "status": st,
        "username": r["username"],
        "decision_reason": r["decision_reason"] or "",
        "decided_by": r["decided_by"] or "",
    }


class PwResetDone(BaseModel):
    token: str
    new: str = Field(min_length=8, max_length=256)


@app.post("/api/password-reset/complete")
def pw_reset_complete(b: PwResetDone, request: Request):
    ip = _reset_gate(request)
    r = q("SELECT * FROM password_resets WHERE token_hash=?", (_th(b.token),), one=True)
    if not r or r["status"] != "approved" or time.time() - (r["decided_ts"] or 0) > RESET_VALID_SECS:
        raise HTTPException(400, "This request is not approved (or it expired). Send a new request.")
    u = q("SELECT * FROM users WHERE username=? AND disabled=0", (r["username"],), one=True)
    if not u:
        raise HTTPException(400, "This user is not active.")
    if check_pw(b.new, u["pw_hash"]):
        raise HTTPException(400, SAME_PW_MSG)
    q("UPDATE users SET pw_hash=? WHERE id=?", (hash_pw(b.new), u["id"]), commit=True)
    q("UPDATE password_resets SET status='done', used_ts=? WHERE id=?", (time.time(), r["id"]), commit=True)
    for k in [k for k in FAILS if k.startswith(u["username"].lower() + "|")]:
        FAILS.pop(k, None)
    audit(
        u["username"],
        "pw_reset_done",
        f"Role: {u['role']}. Set a new password after approval by {r['decided_by']} ({r['decided_role']}).",
        ip,
    )
    return {"ok": True}


class PwResetDirect(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    code: str = Field(min_length=4, max_length=64)
    new: str = Field(min_length=8, max_length=256)


@app.post("/api/password-reset/direct")
def pw_reset_direct(b: PwResetDirect, request: Request):
    ip = _reset_gate(request)
    key = f"pwdirect|{ip}"
    if locked(key):
        raise HTTPException(429, "Too many attempts. Try again in a few minutes.")
    u = q("SELECT * FROM users WHERE username=? AND disabled=0", (b.username.strip(),), one=True)
    if (
        not u
        or u["role"] not in RESET_PRIV
        or not secrets.compare_digest(b.code.strip().upper().encode(), _recovery_code().upper().encode())
    ):
        n, ts = FAILS.get(key, (0, time.time()))
        FAILS[key] = (n + 1, ts)
        audit(
            b.username.strip()[:80],
            "pw_reset_failed",
            "Direct password reset failed (wrong username or recovery code)",
            ip,
        )
        raise HTTPException(400, "Username or recovery code is wrong.")
    FAILS.pop(key, None)
    if check_pw(b.new, u["pw_hash"]):
        raise HTTPException(400, SAME_PW_MSG)
    q("UPDATE users SET pw_hash=? WHERE id=?", (hash_pw(b.new), u["id"]), commit=True)
    for k in [k for k in FAILS if k.startswith(u["username"].lower() + "|")]:
        FAILS.pop(k, None)
    audit(
        u["username"],
        "password_reset",
        f"Role: {u['role']}. Reset own password from the login page (forgot password).",
        ip,
    )
    return {"ok": True}


@app.get("/api/password-requests")
def pw_requests_list(u=Depends(recording_reviewer)):
    rows = q(
        "SELECT id,username,role,reason,status,created_ts,decided_by,decided_role,decided_ts,decision_reason FROM password_resets WHERE status!='replaced' ORDER BY (status='pending') DESC, created_ts DESC LIMIT 100"
    )
    hid = _hidden_set(u["username"])
    return [dict(r) | {"hidden": ("pw_review", r["id"]) in hid} for r in rows]


class PwDecision(BaseModel):
    status: Literal["approved", "declined"]
    reason: str = Field(default="", max_length=300)


@app.post("/api/password-requests/{i}/decision")
def pw_request_decide(i: int, b: PwDecision, u=Depends(recording_reviewer)):
    r = q("SELECT * FROM password_resets WHERE id=?", (i,), one=True)
    if not r or r["status"] != "pending":
        raise HTTPException(400, "This request is no longer waiting.")
    if b.status == "declined" and len(b.reason.strip()) < 3:
        raise HTTPException(400, "Please write why you are declining.")
    q(
        "UPDATE password_resets SET status=?, decided_by=?, decided_role=?, decided_ts=?, decision_reason=? WHERE id=?",
        (b.status, u["username"], u["role"], time.time(), b.reason.strip(), i),
        commit=True,
    )
    audit(
        u["username"],
        "approve_pw_reset" if b.status == "approved" else "deny_pw_reset",
        f"{u['username']} ({u['role']}) {b.status} the password reset request of {r['username']} ({r['role']})."
        + (f" Reason: {b.reason.strip()}" if b.reason.strip() else ""),
    )
    return {"ok": True}


# ---------- viewing ----------
@app.get("/api/locations")
def locations(u=Depends(current_user)):
    ids = allowed_ids(u)
    area_ids = allowed_area_ids(u)
    if area_ids is not None:
        area_locations = (
            {
                r["location_id"]
                for r in q(
                    "SELECT DISTINCT location_id FROM areas WHERE id IN ("
                    + ",".join("?" for _ in area_ids)
                    + ")",
                    tuple(sorted(area_ids)),
                )
            }
            if area_ids
            else set()
        )
        ids = set(ids) & area_locations
    out = []
    for r in q("SELECT id, name FROM locations ORDER BY name"):
        if r["id"] in ids:
            area_filter = (
                " AND c.area_id IN (" + ",".join("?" for _ in area_ids) + ")" if area_ids else " AND 0"
            )
            params = (r["id"], *sorted(area_ids)) if area_ids is not None and area_ids else (r["id"],)
            if area_ids is None:
                area_filter = ""
            c = q(
                """SELECT COUNT(*) t, COALESCE(SUM(c.active),0) a FROM cameras c JOIN nvrs n ON n.id=c.nvr_id
                     WHERE COALESCE(c.location_id,n.location_id)=? AND c.enabled=1"""
                + area_filter,
                params,
                one=True,
            )
            out.append({"id": r["id"], "name": r["name"], "total": c["t"], "active": c["a"]})
    return out


@app.get("/api/locations/{loc_id}/cameras")
def loc_cameras(loc_id: int, u=Depends(current_user)):
    need_location(u, loc_id)
    area_ids = allowed_area_ids(u)
    area_filter = " AND c.area_id IN (" + ",".join("?" for _ in area_ids) + ")" if area_ids else " AND 0"
    params = (loc_id, *sorted(area_ids)) if area_ids is not None and area_ids else (loc_id,)
    if area_ids is None:
        area_filter = ""
    rows = q(
        """SELECT c.id, c.name, c.active, c.area_id, a.name area, n.retention_days FROM cameras c JOIN nvrs n ON n.id=c.nvr_id
                LEFT JOIN areas a ON a.id=c.area_id WHERE COALESCE(c.location_id,n.location_id)=? AND c.enabled=1
                """
        + area_filter
        + " ORDER BY CASE WHEN a.name IS NULL THEN 1 ELSE 0 END, a.name, c.name",
        params,
    )
    loc = q("SELECT name FROM locations WHERE id=?", (loc_id,), one=True)
    audit(u["username"], "view_location", "Opened location cameras", location=loc["name"] if loc else "")
    return [dict(r) for r in rows]


@app.get("/api/locations/{loc_id}/areas")
def loc_areas(loc_id: int, u=Depends(current_user)):
    need_location(u, loc_id)
    area_ids = allowed_area_ids(u)
    area_filter = " AND a.id IN (" + ",".join("?" for _ in area_ids) + ")" if area_ids else " AND 0"
    params = (loc_id, *sorted(area_ids)) if area_ids is not None and area_ids else (loc_id,)
    if area_ids is None:
        area_filter = ""
    return [
        dict(r)
        for r in q(
            """SELECT a.id,a.name,COUNT(c.id) total,COALESCE(SUM(c.active),0) active
                                FROM areas a LEFT JOIN cameras c ON c.area_id=a.id AND c.enabled=1
                                WHERE a.location_id=?"""
            + area_filter
            + " GROUP BY a.id ORDER BY a.name",
            params,
        )
    ]


def cam_for(cid, u):
    r = q(
        """SELECT c.id, c.name, c.active, c.area_id, COALESCE(c.location_id,n.location_id) location_id, n.retention_days
           FROM cameras c JOIN nvrs n ON n.id=c.nvr_id WHERE c.id=? AND c.enabled=1""",
        (cid,),
        one=True,
    )
    if not r:
        raise HTTPException(404, "Camera not found")
    if u["role"] == "office":
        # Office/TV accounts are not granted by location/area - their access IS whatever an
        # admin/manager/IT Support explicitly put in their "Configure TV view" grid, regardless of
        # that account's own location_ids/all_locations value.
        in_view = q(
            "SELECT 1 FROM office_view_cameras WHERE username=? AND camera_id=?",
            (u["username"], cid),
            one=True,
        )
        if not in_view:
            raise HTTPException(403, "This camera isn't part of your TV view")
        return r
    need_location(u, r["location_id"])
    need_camera_area(u, r["area_id"])
    return r


@app.get("/api/snapshot/{cid}")
async def snapshot(cid: int, u=Depends(current_user)):
    cam_for(cid, u)
    await ensure_stream(cid)
    async with httpx.AsyncClient(timeout=10) as c:
        try:
            r = await c.get(f"{GO2RTC}/api/frame.jpeg", params={"src": f"cam{cid}"})
        except httpx.HTTPError:
            raise HTTPException(503, "Gateway unreachable")
    if r.status_code != 200:
        raise HTTPException(502, "No frame from camera")
    return Response(r.content, media_type="image/jpeg")


@app.get("/api/stream/{cid}")
async def stream(cid: int, request: Request, preview: bool = False, hd: bool = False, u=Depends(current_user)):
    cam = cam_for(cid, u)
    await ensure_stream(cid, hd)
    loc = q("SELECT name FROM locations WHERE id=?", (cam["location_id"],), one=True)
    audit_key = (u["id"], cid)
    if not preview or time.time() - PREVIEW_AUDIT.get(audit_key, 0) > 300:
        audit(
            u["username"],
            "view_camera",
            f"Viewed camera: {cam['name']}",
            request.client.host if request.client else "",
            loc["name"] if loc else "",
        )
        if preview:
            PREVIEW_AUDIT[audit_key] = time.time()
    client = httpx.AsyncClient(timeout=None)
    try:
        r = await client.send(
            client.build_request(
                "GET", f"{GO2RTC}/api/stream.mjpeg", params={"src": f"cam{cid}_hd" if hd else f"cam{cid}"}
            ),
            stream=True,
        )
    except httpx.HTTPError:
        await client.aclose()
        raise HTTPException(503, "Gateway unreachable")
    if r.status_code != 200:
        await r.aclose()
        await client.aclose()
        raise HTTPException(502, "Camera stream failed")

    async def gen():
        try:
            async for chunk in r.aiter_raw():
                yield chunk
        finally:
            await r.aclose()
            await client.aclose()

    return StreamingResponse(
        gen(), media_type=r.headers.get("content-type", "multipart/x-mixed-replace; boundary=frame")
    )


def _jpeg_frames(buf: bytearray):
    """Pull complete JPEG frames out of go2rtc's multipart MJPEG stream."""
    while True:
        i = buf.find(b"\r\n\r\n")
        if i < 0:
            return
        m = re.search(rb"content-length:\s*(\d+)", bytes(buf[:i]).lower())
        if m:
            n, start = int(m.group(1)), i + 4
            if len(buf) < start + n:
                return
            frame = bytes(buf[start : start + n])
            del buf[: start + n]
            if frame[:2] == b"\xff\xd8":
                yield frame
            continue
        a = buf.find(b"\xff\xd8", i)  # no Content-Length: cut on JPEG start/end markers
        if a < 0:
            return
        b = buf.find(b"\xff\xd9", a + 2)
        if b < 0:
            return
        frame = bytes(buf[a : b + 2])
        del buf[: b + 2]
        yield frame


@app.websocket("/api/ws/preview/{cid}")
async def ws_preview(ws: WebSocket, cid: int):
    """Grid previews over WebSocket: browsers allow only ~6 plain HTTP streams per host, WebSockets are not capped that way."""
    hd = ws.query_params.get("hd") in ("1", "true")
    try:
        u = current_user(ws)  # reads the same session cookie
        cam = cam_for(cid, u)
    except HTTPException:
        await ws.close(code=4401)
        return
    await ws.accept()
    try:
        await ensure_stream(cid, hd)
    except HTTPException:
        await ws.close(code=4503)
        return
    audit_key = (u["id"], cid)
    if time.time() - PREVIEW_AUDIT.get(audit_key, 0) > 300:
        loc = q("SELECT name FROM locations WHERE id=?", (cam["location_id"],), one=True)
        audit(
            u["username"],
            "view_camera",
            f"Viewed camera: {cam['name']}",
            ws.client.host if ws.client else "",
            loc["name"] if loc else "",
        )
        PREVIEW_AUDIT[audit_key] = time.time()
    client = httpx.AsyncClient(timeout=None)
    r = None
    try:
        r = await client.send(
            client.build_request(
                "GET", f"{GO2RTC}/api/stream.mjpeg", params={"src": f"cam{cid}_hd" if hd else f"cam{cid}"}
            ),
            stream=True,
        )
        if r.status_code != 200:
            await ws.close(code=4502)
            return
        buf = bytearray()
        async for chunk in r.aiter_raw():
            buf += chunk
            for frame in _jpeg_frames(buf):
                await ws.send_bytes(frame)
    except Exception:  # client left, gateway dropped, etc.
        pass
    finally:
        try:
            if r is not None:
                await r.aclose()
            await client.aclose()
            await ws.close()
        except Exception:
            pass


# ---------- approved archive access ----------
def recording_request_row(row):
    item = dict(row)
    item["filename"] = recording_filename(item) if item["kind"] == "download" and item["hash_id"] else ""
    loc = q(
        "SELECT COALESCE(c.location_id,n.location_id) location_id FROM cameras c JOIN nvrs n ON n.id=c.nvr_id WHERE c.id=?",
        (item["camera_id"],),
        one=True,
    )
    item["location_id"] = (
        loc["location_id"] if loc else None
    )  # lets the UI open the camera from a notification
    return item


def recording_filename(item):
    safe = lambda value: (
        "_".join("".join(ch for ch in str(value) if ch.isalnum() or ch in " _-").split())[:64] or "Camera"
    )
    date = time.strftime("%d-%m-%Y", time.localtime(item["start_ts"]))
    return f"{safe(item['camera_name'])}_{safe(item['location'])}_{date}_{item['hash_id']}"


@app.get("/api/recording-requests")
def list_recording_requests(camera_id: int | None = None, u=Depends(current_user)):
    if u["role"] in ("admin", "manager", "it_support"):
        rows = q(
            "SELECT * FROM recording_requests"
            + (" WHERE camera_id=?" if camera_id else "")
            + " ORDER BY requested_ts DESC LIMIT 500",
            (camera_id,) if camera_id else (),
        )
    else:
        rows = q(
            "SELECT * FROM recording_requests WHERE requester=?"
            + (" AND camera_id=?" if camera_id else "")
            + " ORDER BY requested_ts DESC LIMIT 100",
            (u["username"], camera_id) if camera_id else (u["username"],),
        )
    hid = _hidden_set(u["username"])
    out = []
    for row in rows:
        item = recording_request_row(row)
        item["hidden_mine"] = ("rec_mine", item["id"]) in hid
        item["hidden_review"] = ("rec_review", item["id"]) in hid
        out.append(item)
    return out


# ---------- "Clear" finished requests from a person's own view (nothing is deleted; logs keep the record) ----------
def _hidden_set(username):
    return {
        (r["kind"], r["item_id"])
        for r in q("SELECT kind,item_id FROM hidden_items WHERE username=?", (username,))
    }


def _hide(username, kind, ids):
    with closing(db()) as c:
        c.executemany(
            "INSERT OR IGNORE INTO hidden_items(username,kind,item_id) VALUES(?,?,?)",
            [(username, kind, i) for i in ids],
        )
        c.commit()
    return len(ids)


class ClearIn(BaseModel):
    scope: Literal["mine", "review"]


@app.post("/api/requests/clear")
def clear_requests(b: ClearIn, u=Depends(current_user)):
    """mine = every decided request of the person (declined, approved, used) -> bell list only; an approved request can still be opened from its camera page.
    review = every decided request + password request on the Requests page (admin / manager / IT Support).
    Pending requests always stay."""
    if b.scope == "mine":
        ids = [
            r["id"]
            for r in q(
                "SELECT id FROM recording_requests WHERE requester=? AND status!='pending'",
                (u["username"],),
            )
        ]
        n = _hide(u["username"], "rec_mine", ids)
    else:
        if u["role"] not in ("admin", "manager", "it_support"):
            raise HTTPException(403, "Admin, manager or IT Support access required")
        rec = [r["id"] for r in q("SELECT id FROM recording_requests WHERE status!='pending'")]
        pw = [r["id"] for r in q("SELECT id FROM password_resets WHERE status NOT IN ('pending','approved')")]
        su = [r["id"] for r in q("SELECT id FROM signup_requests WHERE status!='pending'")]
        n = (
            _hide(u["username"], "rec_review", rec)
            + _hide(u["username"], "pw_review", pw)
            + _hide(u["username"], "signup_review", su)
        )
    audit(u["username"], "clear_requests", f"Cleared {n} finished request(s) from their own list ({b.scope})")
    return {"cleared": n}


@app.post("/api/recording-requests")
def create_recording_request(b: RecordingRequestIn, request: Request, u=Depends(current_user)):
    now = time.time()
    if (
        not all(math.isfinite(ts) for ts in (b.start_ts, b.end_ts))
        or b.start_ts >= b.end_ts
        or b.end_ts > now + 5
    ):
        raise HTTPException(400, "Choose a valid past date and time range.")
    if b.end_ts - b.start_ts > 6 * 3600:
        raise HTTPException(400, "A single recording request can cover up to 6 hours.")
    cam = cam_for(b.camera_id, u)
    if cam["retention_days"]:
        oldest = now - cam["retention_days"] * 86400
        if b.start_ts < oldest:
            raise HTTPException(
                400,
                f"This NVR only keeps the last {cam['retention_days']} day(s) of recordings. "
                f"Please choose a date on or after {time.strftime('%d-%b-%Y', time.localtime(oldest))}.",
            )
    reason = b.reason.strip()
    if u["role"] != "admin" and len(reason) < 5:
        raise HTTPException(400, "Please write why you need this recording (at least a few words).")
    if (
        q(
            "SELECT COUNT(*) n FROM recording_requests WHERE requester=? AND status='pending'",
            (u["username"],),
            one=True,
        )["n"]
        >= 20
    ):
        raise HTTPException(
            429,
            "You already have 20 pending recording requests. Wait for an admin, manager or IT Support to review them.",
        )
    nvr = q(
        "SELECT n.name nvr_name,l.name location FROM cameras c JOIN nvrs n ON n.id=c.nvr_id JOIN locations l ON l.id=COALESCE(c.location_id,n.location_id) WHERE c.id=?",
        (b.camera_id,),
        one=True,
    )
    area = q("SELECT name FROM areas WHERE id=?", (cam["area_id"],), one=True) if cam["area_id"] else None
    key = secrets.token_urlsafe(12)
    q(
        """INSERT INTO recording_requests(request_key,requester,camera_id,camera_name,location,area,kind,start_ts,end_ts,requested_ts,reason)
         VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
        (
            key,
            u["username"],
            b.camera_id,
            cam["name"],
            nvr["location"],
            area["name"] if area else "",
            b.kind,
            b.start_ts,
            b.end_ts,
            now,
            reason,
        ),
        commit=True,
    )
    if u["role"] == "admin":  # admin needs no second approver; auto-approved and audited
        hid = hashlib.sha256(secrets.token_bytes(32)).hexdigest()[:20].upper() if b.kind == "download" else ""
        q(
            "UPDATE recording_requests SET status='approved',decided_by=?,decided_ts=?,hash_id=? WHERE request_key=?",
            (u["username"], now, hid, key),
            commit=True,
        )
        audit(
            u["username"],
            "approve_recording_request",
            f"Auto-approved (admin) {b.kind} request {key}: {cam['name']}",
            request.client.host if request.client else "",
            nvr["location"],
        )
    label = "playback" if b.kind == "view" else "download"
    audit(
        u["username"],
        "recording_request",
        f"Requested recording {label}: {cam['name']} ({time.strftime('%Y-%m-%d %H:%M', time.localtime(b.start_ts))}–{time.strftime('%Y-%m-%d %H:%M', time.localtime(b.end_ts))})"
        + (f" - reason: {reason}" if reason else ""),
        request.client.host if request.client else "",
        nvr["location"],
    )
    return recording_request_row(q("SELECT * FROM recording_requests WHERE request_key=?", (key,), one=True))


@app.post("/api/recording-requests/{request_id}/decision")
def decide_recording_request(
    request_id: int, b: RecordingDecision, request: Request, u=Depends(recording_reviewer)
):
    item = q("SELECT * FROM recording_requests WHERE id=?", (request_id,), one=True)
    if not item:
        raise HTTPException(404, "Recording request not found.")
    if item["requester"] == u["username"] and u["role"] != "admin":  # admin may self-approve (audited)
        raise HTTPException(403, "You cannot approve your own recording request.")
    why = b.reason.strip()
    if b.status == "denied" and len(why) < 3:
        raise HTTPException(400, "Please write a reason for declining.")
    with closing(db()) as c:
        c.execute("BEGIN IMMEDIATE")
        current = c.execute("SELECT status FROM recording_requests WHERE id=?", (request_id,)).fetchone()
        if not current or current["status"] != "pending":
            c.rollback()
            raise HTTPException(409, "This request has already been reviewed.")
        hash_id = (
            hashlib.sha256(secrets.token_bytes(32)).hexdigest()[:20].upper()
            if b.status == "approved" and item["kind"] == "download"
            else ""
        )
        c.execute(
            "UPDATE recording_requests SET status=?,decided_by=?,decided_ts=?,hash_id=?,decision_reason=? WHERE id=?",
            (b.status, u["username"], time.time(), hash_id, why, request_id),
        )
        c.commit()
    action = "approve_recording_request" if b.status == "approved" else "deny_recording_request"
    audit(
        u["username"],
        action,
        f"{b.status.title()} {item['kind']} request {item['request_key']} for {item['requester']}: {item['camera_name']}"
        + (f" - reason: {why}" if why else ""),
        request.client.host if request.client else "",
        item["location"],
    )
    return recording_request_row(q("SELECT * FROM recording_requests WHERE id=?", (request_id,), one=True))


def approved_recording(request_id: int, kind: str, u):
    item = q("SELECT * FROM recording_requests WHERE id=?", (request_id,), one=True)
    if not item or item["requester"] != u["username"]:
        raise HTTPException(404, "Approved recording request not found.")
    if item["kind"] != kind or item["status"] != "approved":
        raise HTTPException(
            403, "A separate approval from an admin, manager or IT Support is required for this action."
        )
    if item["used_ts"]:
        raise HTTPException(
            403, "This approval is already used (done). Send a new request to view or download it again."
        )
    cam_for(
        item["camera_id"], u
    )  # Re-check current location and area access at the moment footage is requested.
    return item


@app.get("/api/recording-requests/{request_id}/play")
def play_approved_recording(request_id: int, u=Depends(current_user)):
    item = approved_recording(request_id, "view", u)
    audit(
        u["username"],
        "recording_playback_unavailable",
        f"Approved playback requested but archive adapter is not configured for {item['camera_name']}",
        location=item["location"],
    )
    raise HTTPException(
        501,
        "Administrator, manager or IT Support approval is valid, but recorded playback is not connected to this NVR yet. No footage was served.",
    )


@app.get("/api/recording-requests/{request_id}/download")
def download_approved_recording(request_id: int, u=Depends(current_user)):
    item = approved_recording(request_id, "download", u)
    base = recording_filename({**dict(item), "hash_id": item["hash_id"]})
    audit(
        u["username"],
        "recording_export_unavailable",
        f"Approved export requested but archive adapter is not configured; expected filename {base}.mp4 and companion {base}.txt",
        location=item["location"],
    )
    raise HTTPException(
        501,
        "Administrator, manager or IT Support approval is valid, but clip export is not connected to this NVR yet. No file was created.",
    )


# ---------- real recorded footage (CP Plus / Dahua / Hikvision RTSP playback) ----------
# One approval = one use. After the clip was played (first frame delivered) or downloaded (file fully sent)
# the request is marked done (used_ts) and the user must send a new request to see it again.
PLAYBACK = {
    "hikvision": "/Streaming/tracks/{ch}01?starttime={hs}&endtime={he}",
    "cpplus": "/cam/playback?channel={ch}&subtype=0&starttime={ds}&endtime={de}",
    "dahua": "/cam/playback?channel={ch}&subtype=0&starttime={ds}&endtime={de}",
    "generic": "/cam/playback?channel={ch}&subtype=0&starttime={ds}&endtime={de}",
}
PLAYING: set = set()  # request ids currently being played
JOBS: dict = {}  # request id -> export job state (in memory)
EXPORT_DIR = DATA / "exports"
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")


def playback_src(item) -> str:
    """RTSP playback URL for the footage window (credentials stay server-side)."""
    override = os.environ.get("PLAYBACK_TEST_SOURCE")  # used only by automated tests
    if override:
        return override
    r = q(
        """SELECT c.channel, n.ip, n.port, n.vendor, n.cred_enc FROM cameras c JOIN nvrs n ON n.id=c.nvr_id WHERE c.id=?""",
        (item["camera_id"],),
        one=True,
    )
    if not r:
        raise HTTPException(404, "Camera not found")
    user, pw = FERNET.decrypt(r["cred_enc"].encode()).decode().split("\n", 1)
    t0, t1 = time.localtime(item["start_ts"]), time.localtime(item["end_ts"])
    path = PLAYBACK.get(r["vendor"], PLAYBACK["generic"]).format(
        ch=r["channel"],
        ds=time.strftime("%Y_%m_%d_%H_%M_%S", t0),
        de=time.strftime("%Y_%m_%d_%H_%M_%S", t1),
        hs=time.strftime("%Y%m%dT%H%M%SZ", t0),
        he=time.strftime("%Y%m%dT%H%M%SZ", t1),
    )
    return f"rtsp://{quote(user, safe='')}:{quote(pw, safe='')}@{r['ip']}:{r['port']}{path}"


def _mask(text: str) -> str:
    return re.sub(r"rtsp://[^@\s]+@", "rtsp://***@", text or "")


def mark_used(item, u, what: str):
    q(
        "UPDATE recording_requests SET used_ts=? WHERE id=? AND used_ts IS NULL",
        (time.time(), item["id"]),
        commit=True,
    )
    audit(
        u["username"],
        "recording_" + what,
        f"Approved recording {what}: {item['camera_name']} ({time.strftime('%Y-%m-%d %H:%M', time.localtime(item['start_ts']))} - {time.strftime('%H:%M', time.localtime(item['end_ts']))}) request {item['request_key']} - marked done",
        location=item["location"],
    )


@app.get("/api/recording-requests/{request_id}/play-stream")
async def play_recording_stream(request_id: int, u=Depends(current_user)):
    item = approved_recording(request_id, "view", u)
    if request_id in PLAYING:
        raise HTTPException(409, "This recording is already open in another window.")
    name = f"play{request_id}"
    src = "ffmpeg:" + playback_src(item) + "#video=mjpeg"
    PLAYING.add(request_id)
    client = httpx.AsyncClient(timeout=httpx.Timeout(10.0, read=None))
    resp = None

    async def cleanup():
        PLAYING.discard(request_id)
        try:
            if resp is not None:
                await resp.aclose()
            await client.delete(f"{GO2RTC}/api/streams", params={"src": name})
        except Exception:
            pass
        await client.aclose()

    try:
        put = await client.put(f"{GO2RTC}/api/streams", params={"name": name, "src": src})
        if put.status_code >= 400:
            raise HTTPException(502, "Recording gateway rejected the playback.")
        resp = await client.send(
            client.build_request("GET", f"{GO2RTC}/api/stream.mjpeg", params={"src": name}), stream=True
        )
        if resp.status_code != 200:
            raise HTTPException(502, "No footage found for that time on the NVR. Nothing was used.")
        it = resp.aiter_raw().__aiter__()
        first = await asyncio.wait_for(it.__anext__(), 35)
    except HTTPException:
        await cleanup()
        raise
    except (httpx.HTTPError, asyncio.TimeoutError, StopAsyncIteration):
        await cleanup()
        raise HTTPException(
            502, "Could not get footage for that time from the NVR. Nothing was used, you can try again."
        )
    mark_used(item, u, "playback")

    async def body():
        try:
            yield first
            async for chunk in it:
                yield chunk
        finally:
            await cleanup()

    return StreamingResponse(
        body(),
        media_type=resp.headers.get("content-type", "multipart/x-mixed-replace;boundary=frame"),
        headers={"Cache-Control": "no-store"},
    )


def _export_job(item, u):
    base = recording_filename({**dict(item), "hash_id": item["hash_id"]})
    d = EXPORT_DIR / f"{item['id']}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"{base}.mp4"
    job = {
        "state": "running",
        "started": time.time(),
        "base": base,
        "path": str(out),
        "dir": str(d),
        "error": "",
        "info": "",
        "user": u["username"],
    }
    JOBS[item["id"]] = job
    src = playback_src(item)
    span = max(1, int(item["end_ts"] - item["start_ts"]))
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
    if src.startswith("rtsp"):
        cmd += ["-rtsp_transport", "tcp"]
    cmd += [
        "-i",
        src,
        "-t",
        str(span + 30),
        "-map",
        "0:v:0",
        "-c:v",
        "copy",
        "-an",
        "-movflags",
        "+faststart",
        "-metadata",
        f"comment=Export ID {item['hash_id']}",
        str(out),
    ]

    def run():
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=span * 2 + 300)
            if proc.returncode != 0 or not out.exists() or out.stat().st_size < 1024:
                job.update(
                    state="error",
                    error="The NVR returned no footage for that time (or the recording is missing). "
                    + _mask(proc.stderr)[-200:],
                )
                return
            sha = hashlib.sha256()
            with open(out, "rb") as f:
                for blk in iter(lambda: f.read(1 << 20), b""):
                    sha.update(blk)
            fmt = lambda ts: time.strftime("%d-%m-%Y %H:%M:%S", time.localtime(ts))
            job["info"] = "\n".join(
                [
                    "RECORDING EXPORT",
                    "",
                    f"Export ID : {item['hash_id']}",
                    f"File      : {base}.mp4",
                    f"SHA-256   : {sha.hexdigest()}",
                    "",
                    f"Camera    : {item['camera_name']}",
                    f"Location  : {item['location']}" + (f" / {item['area']}" if item["area"] else ""),
                    f"Footage   : {fmt(item['start_ts'])}  to  {fmt(item['end_ts'])}",
                    "",
                    f"Requested by : {item['requester']} on {fmt(item['requested_ts'])}",
                    f"Reason       : {item['reason'] or '-'}",
                    f"Approved by  : {item['decided_by']} on {fmt(item['decided_ts'])}",
                    f"Exported at  : {fmt(time.time())}",
                    "",
                ]
            )
            job["state"] = "ready"
        except subprocess.TimeoutExpired:
            job.update(
                state="error", error="Export took too long and was stopped. Try a shorter time window."
            )
        except Exception as e:  # never leak credentials
            job.update(state="error", error=_mask(str(e))[:200])

    threading.Thread(target=run, daemon=True).start()
    return job


@app.post("/api/recording-requests/{request_id}/export")
def start_recording_export(request_id: int, u=Depends(current_user)):
    item = approved_recording(request_id, "download", u)
    job = JOBS.get(request_id)
    if not job or job["state"] == "error":
        job = _export_job(item, u)
    return {"state": job["state"]}


@app.get("/api/recording-requests/{request_id}/export")
def recording_export_status(request_id: int, u=Depends(current_user)):
    job = JOBS.get(request_id)
    if not job or job["user"] != u["username"]:
        raise HTTPException(404, "No export in progress.")
    p = Path(job["path"])
    return {
        "state": job["state"],
        "error": job["error"],
        "seconds": int(time.time() - job["started"]),
        "bytes": p.stat().st_size if p.exists() else 0,
        "filename": job["base"] + ".mp4",
    }


@app.get("/api/recording-requests/{request_id}/file")
def recording_export_file(request_id: int, u=Depends(current_user)):
    item = approved_recording(request_id, "download", u)
    job = JOBS.get(request_id)
    if not job or job["state"] != "ready" or job["user"] != u["username"]:
        raise HTTPException(409, "The clip is not ready yet.")

    def finish():
        mark_used(item, u, "download")
        job["state"] = "done"
        shutil.rmtree(job["dir"], ignore_errors=True)

    return FileResponse(
        job["path"], media_type="video/mp4", filename=job["base"] + ".mp4", background=BackgroundTask(finish)
    )


@app.get("/api/recording-requests/{request_id}/info.txt")
def recording_export_info(request_id: int, u=Depends(current_user)):
    job = JOBS.get(request_id)
    if not job or job["user"] != u["username"] or not job["info"]:
        raise HTTPException(404, "No details available.")
    return PlainTextResponse(
        job["info"], headers={"Content-Disposition": f'attachment; filename="{job["base"]}.txt"'}
    )


# ---------- admin ----------
class LocIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class AreaIn(BaseModel):
    location_id: int
    name: str = Field(min_length=1, max_length=80)


class FoundCam(BaseModel):
    channel: int = Field(ge=1, le=128)
    name: str = Field(default="", max_length=60)
    src_ip: str = Field(default="", max_length=255)
    src_port: int | None = Field(default=None, ge=1, le=65535)
    online: bool | None = True  # None = the NVR did not say


class NvrIn(BaseModel):
    kind: str = "nvr"  # nvr = recorder with many cameras, camera = one camera connected directly
    web_port: int = Field(default=80, ge=1, le=65535)
    cameras: list[FoundCam] | None = Field(default=None, max_length=128)
    location_id: int
    area_id: int | None = None
    name: str
    ip: str
    port: int = Field(default=554, ge=1, le=65535)
    vendor: str = "hikvision"
    username: str
    password: str
    channels: int = Field(default=0, ge=0, le=128, description="auto-create Cam 1..N")
    retention_days: int | None = Field(default=None, ge=1, le=3650)


class NvrCreds(BaseModel):
    username: str
    password: str


class CamIn(BaseModel):
    nvr_id: int
    name: str
    channel: int = Field(ge=1, le=128)


class UserIn(BaseModel):
    username: str = Field(min_length=3)
    password: str = Field(min_length=8)
    role: str = "user"
    all_locations: bool = True
    location_ids: list[int] = Field(default_factory=list, max_length=1000)
    all_areas: bool = True
    area_ids: list[int] = Field(default_factory=list, max_length=1000)


@app.get("/api/admin/overview")
def overview(a=Depends(admin_user)):
    nvrs = [
        dict(r)
        for r in q("""SELECT n.id, n.name, n.ip, n.port, n.web_port, n.kind, n.vendor, n.online, n.location_id, n.retention_days, l.name loc
                                  FROM nvrs n JOIN locations l ON l.id=n.location_id ORDER BY l.name, n.name""")
    ]
    return {
        "locations": [dict(r) for r in q("SELECT * FROM locations ORDER BY name")],
        "areas": [
            dict(r)
            for r in q(
                "SELECT a.*,l.name location FROM areas a JOIN locations l ON l.id=a.location_id ORDER BY l.name,a.name"
            )
        ],
        "nvrs": nvrs,
        "cameras": [
            dict(r)
            for r in q(
                "SELECT c.id, c.nvr_id, c.name, c.channel, c.enabled, c.active, c.area_id, c.src_ip, c.src_port, COALESCE(c.location_id,n.location_id) loc_id FROM cameras c JOIN nvrs n ON n.id=c.nvr_id ORDER BY c.nvr_id, c.channel"
            )
        ],
        "users": [
            dict(r)
            | {
                "location_ids": [
                    x["location_id"]
                    for x in q("SELECT location_id FROM user_locations WHERE user_id=?", (r["id"],))
                ],
                "area_ids": [
                    x["area_id"] for x in q("SELECT area_id FROM user_areas WHERE user_id=?", (r["id"],))
                ],
            }
            for r in q(
                "SELECT id, username, role, all_locations, all_areas, disabled FROM users ORDER BY username"
            )
        ],
    }


@app.post("/api/admin/locations")
def add_loc(b: LocIn, a=Depends(admin_user)):
    name = b.name.strip()
    if not name:
        raise HTTPException(400, "Location name is required")
    try:
        i = q("INSERT INTO locations(name) VALUES(?)", (name,), commit=True)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Location exists")
    audit(a["username"], "add_location", f"Created location: {name}", location=name)
    return {"id": i}


@app.put("/api/admin/locations/{i}")
def edit_loc(i: int, b: LocIn, a=Depends(admin_user)):
    loc = q("SELECT name FROM locations WHERE id=?", (i,), one=True)
    if not loc:
        raise HTTPException(404, "Location not found")
    name = b.name.strip()
    if not name:
        raise HTTPException(400, "Location name is required")
    if name != loc["name"]:
        try:
            q("UPDATE locations SET name=? WHERE id=?", (name, i), commit=True)
        except sqlite3.IntegrityError:
            raise HTTPException(409, "A location with this name already exists")
        audit(a["username"], "edit_location", f"Renamed location from {loc['name']} to {name}", location=name)
    return {"ok": True}


@app.delete("/api/admin/locations/{i}")
def del_loc(i: int, b: DeleteConfirm, a=Depends(admin_user)):
    loc = q("SELECT name FROM locations WHERE id=?", (i,), one=True)
    name = loc["name"] if loc else f"Location {i}"
    confirm_delete_actor(a, b, f"location {name}", name)
    q("UPDATE cameras SET location_id=NULL, area_id=NULL WHERE location_id=?", (i,), commit=True)
    q("DELETE FROM locations WHERE id=?", (i,), commit=True)
    REGISTERED.clear()
    audit(
        a["username"],
        "delete_location",
        f"Deleted location: {name}; confirmed by signed-in admin {a['username']}",
        location=name,
    )
    return {"ok": True}


@app.post("/api/admin/areas")
def add_area(b: AreaIn, a=Depends(admin_user)):
    name = b.name.strip()
    loc = q("SELECT name FROM locations WHERE id=?", (b.location_id,), one=True)
    if not loc:
        raise HTTPException(404, "Location not found")
    if not name:
        raise HTTPException(400, "Area name is required")
    try:
        i = q("INSERT INTO areas(location_id,name) VALUES(?,?)", (b.location_id, name), commit=True)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "An area with this name already exists at that location")
    audit(a["username"], "add_area", f"Created area: {name}", location=loc["name"])
    return {"id": i}


@app.put("/api/admin/areas/{i}")
def edit_area(i: int, b: AreaIn, a=Depends(admin_user)):
    area = q(
        "SELECT a.name,l.name location FROM areas a JOIN locations l ON l.id=a.location_id WHERE a.id=?",
        (i,),
        one=True,
    )
    if not area:
        raise HTTPException(404, "Area not found")
    loc = q("SELECT name FROM locations WHERE id=?", (b.location_id,), one=True)
    if not loc:
        raise HTTPException(404, "Location not found")
    name = b.name.strip()
    if not name:
        raise HTTPException(400, "Area name is required")
    duplicate = q(
        "SELECT 1 FROM areas WHERE location_id=? AND lower(name)=lower(?) AND id<>?",
        (b.location_id, name, i),
        one=True,
    )
    if duplicate:
        raise HTTPException(409, "An area with this name already exists at that location")
    if area["location"] != loc["name"]:
        q("UPDATE cameras SET area_id=NULL WHERE area_id=?", (i,), commit=True)
    try:
        q("UPDATE areas SET location_id=?,name=? WHERE id=?", (b.location_id, name, i), commit=True)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "An area with this name already exists at that location")
    if area["name"] != name or area["location"] != loc["name"]:
        audit(
            a["username"],
            "edit_area",
            f"Updated area {area['name']} to {name}"
            + (
                f"; moved from {area['location']} and cleared camera assignments"
                if area["location"] != loc["name"]
                else ""
            ),
            location=loc["name"],
        )
    return {"ok": True}


@app.delete("/api/admin/areas/{i}")
def del_area(i: int, b: DeleteConfirm, a=Depends(admin_user)):
    area = q(
        "SELECT a.name,l.name location FROM areas a JOIN locations l ON l.id=a.location_id WHERE a.id=?",
        (i,),
        one=True,
    )
    name = area["name"] if area else f"Area {i}"
    location = area["location"] if area else ""
    confirm_delete_actor(a, b, f"area {name}", location)
    q("DELETE FROM areas WHERE id=?", (i,), commit=True)
    if area:
        audit(
            a["username"],
            "delete_area",
            f"Deleted area: {name}; cameras remain connected as unassigned",
            location=location,
        )
    return {"ok": True}


@app.post("/api/admin/nvrs")
def add_nvr(b: NvrIn, a=Depends(admin_user)):
    if b.vendor not in RTSP:
        raise HTTPException(400, f"vendor must be one of {list(RTSP)}")
    if b.kind not in ("nvr", "camera"):
        raise HTTPException(400, "Unknown device type")
    try:
        ip = discover.clean_host(b.ip)
    except discover.DiscoveryError as e:
        raise HTTPException(400, str(e))
    if not q("SELECT 1 FROM locations WHERE id=?", (b.location_id,), one=True):
        raise HTTPException(404, "Location not found")
    area = None
    if b.area_id is not None:
        area = q("SELECT name,location_id FROM areas WHERE id=?", (b.area_id,), one=True)
        if not area:
            raise HTTPException(404, "Area not found")
        if area["location_id"] != b.location_id:
            raise HTTPException(400, "NVR area must belong to the selected location")
    if b.kind == "camera":
        cams = [FoundCam(channel=1, name=b.name.strip() or "Camera 1")]
    elif b.cameras is not None:
        cams = b.cameras
    else:
        cams = [FoundCam(channel=ch) for ch in range(1, b.channels + 1)]
    up = int(tcp_ok(ip, b.port))
    enc = FERNET.encrypt(f"{b.username}\n{b.password}".encode()).decode()
    i = q(
        "INSERT INTO nvrs(location_id,name,ip,port,vendor,cred_enc,kind,web_port,online,last_check,retention_days) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (b.location_id, b.name, ip, b.port, b.vendor, enc, b.kind, b.web_port, up, time.time(), b.retention_days),
        commit=True,
    )
    seen = set()
    for c in cams:
        if c.channel in seen:
            continue
        seen.add(c.channel)
        q(
            "INSERT INTO cameras(nvr_id,name,channel,area_id,src_ip,src_port,src_online,active) VALUES(?,?,?,?,?,?,?,?)",
            (
                i,
                c.name.strip() or f"Camera {c.channel}",
                c.channel,
                b.area_id,
                c.src_ip or None,
                c.src_port,
                None if c.online is None else int(c.online),
                up * (int(c.online) if PER_CAMERA and c.online is not None else 1),
            ),
            commit=True,
        )
    loc = q("SELECT name FROM locations WHERE id=?", (b.location_id,), one=True)
    what = "camera " if b.kind == "camera" else ""
    audit(
        a["username"],
        "add_nvr",
        f"Added {what}{b.name} at {ip}:{b.port}; {len(seen)} camera(s) configured"
        + (
            f"; default area: {area['name']}"
            if area
            else ("; cameras left unassigned" if seen else "; no default area selected")
        ),
        location=loc["name"] if loc else "",
    )
    return {"id": i, "cameras": len(seen)}


class DiscoverIn(BaseModel):
    vendor: str = "hikvision"
    ip: str = Field(min_length=1, max_length=255)
    web_port: int = Field(default=80, ge=1, le=65535)
    port: int = Field(default=554, ge=1, le=65535)
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)
    max_channels: int = Field(default=32, ge=1, le=128)


@app.post("/api/admin/discover")
async def discover_cameras(b: DiscoverIn, request: Request, a=Depends(admin_user)):
    """Finds the cameras behind an NVR. Nothing is saved and the login is not stored."""
    if b.vendor not in RTSP:
        raise HTTPException(400, f"vendor must be one of {list(RTSP)}")
    try:
        res = await discover.discover_nvr(
            b.vendor, b.ip, b.web_port, b.port, b.username, b.password, b.max_channels
        )
    except discover.DiscoveryError as e:
        raise HTTPException(400, str(e))  # 400, not 401: the browser must not treat it as a sign-out
    audit(
        a["username"],
        "discover_nvr",
        f"Searched {b.ip.strip()} for cameras: found {res['count']}"
        + (f" ({res['online']} online)" if res["status_known"] else " (status not checked)"),
        request.client.host if request.client else "",
    )
    return res


@app.post("/api/admin/test-camera")
async def test_one_camera(b: DiscoverIn, a=Depends(admin_user)):
    if b.vendor not in RTSP:
        raise HTTPException(400, f"vendor must be one of {list(RTSP)}")
    try:
        return await discover.test_camera(b.vendor, b.ip, b.port, b.username, b.password)
    except discover.DiscoveryError as e:
        raise HTTPException(400, str(e))


# ---------- bulk import: Excel/CSV of many NVRs -> cameras, locations and areas in one go ----------
BULK: dict = {}  # preview token -> parsed rows incl. logins (memory only, 30 minutes)
BULK_TTL = 1800


def _bulk_purge():
    now = time.time()
    for k in [k for k, v in BULK.items() if now - v["ts"] > BULK_TTL]:
        BULK.pop(k, None)


def _rules():
    return [dict(r) for r in q("SELECT id,keyword,location,area FROM keyword_rules ORDER BY lower(keyword)")]


def _save_rule(keyword: str, location: str, area: str):
    keyword, location, area = keyword.strip(), location.strip(), area.strip()
    if not keyword or not (location or area):
        raise HTTPException(400, "Give a keyword and a location or an area.")
    old = q("SELECT id FROM keyword_rules WHERE lower(keyword)=lower(?)", (keyword,), one=True)
    if old:
        q(
            "UPDATE keyword_rules SET keyword=?,location=?,area=? WHERE id=?",
            (keyword, location, area, old["id"]),
            commit=True,
        )
        return old["id"]
    return q(
        "INSERT INTO keyword_rules(keyword,location,area) VALUES(?,?,?)",
        (keyword, location, area),
        commit=True,
    )


class BulkRule(BaseModel):
    keyword: str = Field(min_length=1, max_length=40)
    location: str = Field(default="", max_length=60)
    area: str = Field(default="", max_length=60)


@app.get("/api/admin/bulk/rules")
def bulk_rules(a=Depends(admin_user)):
    return _rules()


@app.post("/api/admin/bulk/rules")
def bulk_rule_add(b: BulkRule, a=Depends(admin_user)):
    i = _save_rule(b.keyword, b.location, b.area)
    audit(
        a["username"],
        "bulk_rule",
        f"Keyword rule: '{b.keyword.strip()}' -> {b.location.strip() or '-'} / {b.area.strip() or '-'}",
    )
    return {"id": i}


@app.delete("/api/admin/bulk/rules/{i}")
def bulk_rule_delete(i: int, a=Depends(admin_user)):
    r = q("SELECT keyword FROM keyword_rules WHERE id=?", (i,), one=True)
    q("DELETE FROM keyword_rules WHERE id=?", (i,), commit=True)
    if r:
        audit(a["username"], "bulk_rule", f"Removed keyword rule '{r['keyword']}'")
    return {"ok": True}


@app.get("/api/admin/bulk/template.xlsx")
def bulk_template_xlsx(a=Depends(admin_user)):
    try:
        data = bulk.template_xlsx()
    except ImportError:
        raise HTTPException(
            400,
            "Excel support is not installed on the server (pip install openpyxl). Use the CSV template instead.",
        )
    return Response(
        data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="nvr-bulk-template.xlsx"'},
    )


@app.get("/api/admin/bulk/template.csv")
def bulk_template_csv(a=Depends(admin_user)):
    return Response(
        bulk.template_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="nvr-bulk-template.csv"'},
    )


@app.post("/api/admin/bulk/preview")
async def bulk_preview(
    request: Request,
    filename: str = "",
    vendor: str = "cpplus",
    location: str = "",
    guess_areas: int = 1,
    a=Depends(admin_user),
):
    """Reads the uploaded list, logs in to each NVR ONCE to find its cameras and shows where every camera would go. Saves nothing."""
    _bulk_purge()
    parsed = bulk.parse_file(filename, await request.body())
    if parsed["error"]:
        raise HTTPException(400, parsed["error"])
    for r in parsed["rules"]:
        _save_rule(r["keyword"], r["location"], r["area"])
    rules, default_loc = _rules(), location.strip()
    default_vendor = vendor if vendor in RTSP else "cpplus"
    taken = {(r["ip"], r["port"]) for r in q("SELECT ip,port FROM nvrs")}
    sem = asyncio.Semaphore(3)
    known_locs = {r["name"].lower() for r in q("SELECT name FROM locations")}
    known_areas = {
        (r["loc"].lower(), r["name"].lower())
        for r in q("SELECT a.name,l.name loc FROM areas a JOIN locations l ON l.id=a.location_id")
    }
    rows = [
        r
        for r in parsed["rows"]
        if (r.get("ip") or r.get("username") or r.get("password")) and r.get("password") != "change-me"
    ]
    seen_now: set = set()

    async def one(row):
        item = {
            "row": row["row"],
            "name": row.get("name", "").strip(),
            "ip": row.get("ip", "").strip(),
            "status": "ok",
            "message": "",
            "model": "",
            "cameras": [],
            "location": "",
        }
        item["name"] = item["name"] or f"NVR {item['ip']}"
        user, pw = row.get("username", ""), row.get("password", "")
        kind, v = (
            bulk.clean_kind(row.get("kind", "")),
            bulk.clean_vendor(row.get("vendor", ""), default_vendor),
        )
        port, web = bulk.ports(row)
        try:
            ip = discover.clean_host(item["ip"])
        except discover.DiscoveryError as e:
            return item | {"status": "invalid", "message": str(e)}, None
        if not user or not pw:
            return item | {"status": "invalid", "message": "Username and password are needed."}, None
        if not v:
            return item | {
                "status": "invalid",
                "message": "Brand not recognised. Use Hikvision, CP Plus, Dahua or Other.",
            }, None
        if port is None or web is None:
            return item | {"status": "invalid", "message": "A port number is not valid."}, None
        if (ip, port) in taken or (ip, port) in seen_now:
            return item | {
                "status": "duplicate",
                "message": "Already in the dashboard (or repeated in this file).",
            }, None
        seen_now.add((ip, port))
        creds = {
            "ip": ip,
            "port": port,
            "web_port": web,
            "vendor": v,
            "kind": kind,
            "user": user,
            "pw": pw,
            "name": item["name"],
        }
        try:
            async with sem:
                if kind == "camera":
                    t = await discover.test_camera(v, ip, port, user, pw)
                    if not t["ok"]:
                        return item | {
                            "status": "auth"
                            if t["status"] == "auth"
                            else "unreachable"
                            if t["status"] == "unreachable"
                            else "error",
                            "message": t["message"],
                        }, None
                    found, model = (
                        [
                            {
                                "channel": 1,
                                "name": item["name"],
                                "src_ip": "",
                                "src_port": None,
                                "online": True,
                            }
                        ],
                        "",
                    )
                else:
                    res = await discover.discover_nvr(v, ip, web, port, user, pw)
                    found, model = res["channels"], res.get("model", "")
        except discover.DiscoveryError as e:
            return item | {
                "status": e.code if e.code in ("auth", "unreachable") else "error",
                "message": str(e),
            }, None
        item["model"] = model
        cams = []
        for c in found:
            nm = (c.get("name") or f"Camera {c['channel']}").strip()
            loc, area = bulk.match_rules(nm, rules)
            if not area and guess_areas:
                area = bulk.guess_area(nm)
            cams.append(
                {
                    "channel": c["channel"],
                    "name": nm,
                    "src_ip": c.get("src_ip") or "",
                    "src_port": c.get("src_port"),
                    "online": c.get("online"),
                    "location": loc,
                    "area": area,
                }
            )
        home = (row.get("location") or "").strip() or default_loc
        if not home:  # no default given: use the block most cameras matched
            counts: dict = {}
            for c in cams:
                if c["location"]:
                    counts[c["location"]] = counts.get(c["location"], 0) + 1
            home = max(counts, key=counts.get) if counts else ""
        if not home:
            return item | {
                "status": "needs_location",
                "message": "No location: fill 'Default location' in the file or on this page, or add a keyword rule for these camera names.",
            }, None
        for c in cams:
            c["location"] = c["location"] or home
            c["new_location"] = c["location"].lower() not in known_locs
            c["new_area"] = bool(c["area"]) and (c["location"].lower(), c["area"].lower()) not in known_areas
        item["location"], item["cameras"] = home, cams
        if not cams:
            item["status"], item["message"] = "empty", "Logged in, but the NVR reported no cameras."
        return item, creds

    results = await asyncio.gather(*(one(r) for r in rows))
    token = secrets.token_urlsafe(16)
    BULK[token] = {
        "user": a["username"],
        "ts": time.time(),
        "items": [{**it, "_creds": cr} for it, cr in results],
    }
    items = [it for it, _ in results]
    new_locs = sorted(
        {c["location"] for it in items if it["status"] == "ok" for c in it["cameras"] if c["new_location"]}
        | {
            it["location"]
            for it in items
            if it["status"] == "ok" and it["location"].lower() not in known_locs
        }
    )
    new_areas = sorted(
        {
            f"{c['location']} / {c['area']}"
            for it in items
            if it["status"] == "ok"
            for c in it["cameras"]
            if c["new_area"]
        }
    )
    audit(
        a["username"],
        "bulk_preview",
        f"Bulk import preview: {len(items)} row(s), {sum(1 for i in items if i['status'] == 'ok')} NVR(s) ready, {sum(len(i['cameras']) for i in items if i['status'] == 'ok')} camera(s)",
    )
    return {
        "token": token,
        "items": items,
        "new_locations": new_locs,
        "new_areas": new_areas,
        "rules": rules,
        "rules_from_file": len(parsed["rules"]),
    }


class BulkCommit(BaseModel):
    token: str
    rows: list[int] = Field(default_factory=list, max_length=200)


@app.post("/api/admin/bulk/commit")
def bulk_commit(b: BulkCommit, a=Depends(admin_user)):
    _bulk_purge()
    s = BULK.get(b.token)
    if not s or s["user"] != a["username"]:
        raise HTTPException(400, "This preview expired. Upload the file again.")
    want = set(b.rows)
    made_locs, made_areas, nvrs, cams_n, skipped = [], [], 0, 0, 0

    def loc_id(name: str) -> int:
        r = q("SELECT id FROM locations WHERE lower(name)=lower(?)", (name,), one=True)
        if r:
            return r["id"]
        i = q("INSERT INTO locations(name) VALUES(?)", (name,), commit=True)
        made_locs.append(name)
        audit(a["username"], "add_location", f"Created location: {name} (bulk import)", location=name)
        return i

    def area_id(lid: int, name: str) -> int:
        r = q("SELECT id FROM areas WHERE location_id=? AND lower(name)=lower(?)", (lid, name), one=True)
        if r:
            return r["id"]
        i = q("INSERT INTO areas(location_id,name) VALUES(?,?)", (lid, name), commit=True)
        lname = q("SELECT name FROM locations WHERE id=?", (lid,), one=True)["name"]
        made_areas.append(f"{lname} / {name}")
        audit(a["username"], "add_area", f"Created area: {name} (bulk import)", location=lname)
        return i

    for it in s["items"]:
        if it["row"] not in want or it["status"] != "ok" or not it.get("_creds"):
            continue
        c = it["_creds"]
        if q("SELECT 1 FROM nvrs WHERE ip=? AND port=?", (c["ip"], c["port"]), one=True):
            skipped += 1
            continue
        home = loc_id(it["location"])
        up = int(tcp_ok(c["ip"], c["port"]))
        enc = FERNET.encrypt(f"{c['user']}\n{c['pw']}".encode()).decode()
        nid = q(
            "INSERT INTO nvrs(location_id,name,ip,port,vendor,cred_enc,kind,web_port,online,last_check) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                home,
                c["name"],
                c["ip"],
                c["port"],
                c["vendor"],
                enc,
                c["kind"],
                c["web_port"],
                up,
                time.time(),
            ),
            commit=True,
        )
        seen = set()
        for cam in it["cameras"]:
            if cam["channel"] in seen:
                continue
            seen.add(cam["channel"])
            cl = loc_id(cam["location"])
            aid = area_id(cl, cam["area"]) if cam["area"] else None
            q(
                "INSERT INTO cameras(nvr_id,name,channel,area_id,location_id,src_ip,src_port,src_online,active) VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    nid,
                    cam["name"][:60] or f"Camera {cam['channel']}",
                    cam["channel"],
                    aid,
                    None if cl == home else cl,
                    cam["src_ip"] or None,
                    cam["src_port"],
                    None if cam["online"] is None else int(cam["online"]),
                    up * (int(cam["online"]) if PER_CAMERA and cam["online"] is not None else 1),
                ),
                commit=True,
            )
        nvrs += 1
        cams_n += len(seen)
        audit(
            a["username"],
            "add_nvr",
            f"Added {c['name']} at {c['ip']}:{c['port']} (bulk import); {len(seen)} camera(s) placed by keyword rules",
            location=it["location"],
        )
    BULK.pop(b.token, None)
    REGISTERED.clear()
    audit(
        a["username"],
        "bulk_import",
        f"Bulk import: {nvrs} NVR(s), {cams_n} camera(s); new locations: {', '.join(made_locs) or 'none'}; new areas: {len(made_areas)}",
    )
    return {
        "nvrs": nvrs,
        "cameras": cams_n,
        "new_locations": made_locs,
        "new_areas": made_areas,
        "skipped": skipped,
    }


@app.post("/api/admin/nvrs/{i}/sync")
async def sync_nvr(i: int, a=Depends(admin_user)):
    """Re-reads the camera list from the NVR with its saved login: adds new cameras, refreshes addresses and status."""
    n = q(
        "SELECT n.*, l.name loc FROM nvrs n JOIN locations l ON l.id=n.location_id WHERE n.id=?",
        (i,),
        one=True,
    )
    if not n:
        raise HTTPException(404, "NVR not found")
    if n["kind"] != "nvr":
        raise HTTPException(400, "A single camera has no camera list to refresh.")
    user, pw = nvr_creds(n["cred_enc"])
    try:
        res = await discover.discover_nvr(n["vendor"], n["ip"], n["web_port"], n["port"], user, pw)
    except discover.DiscoveryError as e:
        raise HTTPException(400, str(e))

    def apply():
        added = 0
        for c in res["channels"]:
            have = q("SELECT id FROM cameras WHERE nvr_id=? AND channel=?", (i, c["channel"]), one=True)
            if have:
                q(
                    "UPDATE cameras SET src_ip=?, src_port=?, src_online=? WHERE id=?",
                    (
                        c["src_ip"] or None,
                        c["src_port"],
                        None if c["online"] is None else int(c["online"]),
                        have["id"],
                    ),
                    commit=True,
                )
            else:
                added += 1
                q(
                    "INSERT INTO cameras(nvr_id,name,channel,src_ip,src_port,src_online) VALUES(?,?,?,?,?,?)",
                    (
                        i,
                        c["name"],
                        c["channel"],
                        c["src_ip"] or None,
                        c["src_port"],
                        None if c["online"] is None else int(c["online"]),
                    ),
                    commit=True,
                )
        q(
            f"UPDATE cameras SET active = ? * enabled * {cam_factor()} WHERE nvr_id=?",
            (n["online"], i),
            commit=True,
        )
        return added

    added = await asyncio.to_thread(apply)
    STATUS_BLOCK.pop(i, None)
    audit(
        a["username"],
        "sync_nvr",
        f"Refreshed cameras of {n['name']}: {res['count']} found, {added} new",
        location=n["loc"],
    )
    return {"found": res["count"], "added": added, "online": res["online"]}


@app.put("/api/admin/nvrs/{i}/credentials")
def set_creds(i: int, b: NvrCreds, a=Depends(admin_user)):
    n = q(
        "SELECT n.name,l.name loc FROM nvrs n JOIN locations l ON l.id=n.location_id WHERE n.id=?",
        (i,),
        one=True,
    )
    if not n:
        raise HTTPException(404, "NVR not found")
    q(
        "UPDATE nvrs SET cred_enc=? WHERE id=?",
        (FERNET.encrypt(f"{b.username}\n{b.password}".encode()).decode(), i),
        commit=True,
    )
    REGISTERED.clear()
    STATUS_BLOCK.pop(i, None)
    audit(a["username"], "update_nvr_creds", f"Updated viewer credentials for {n['name']}", location=n["loc"])
    return {"ok": True}


class NvrNetwork(BaseModel):
    ip: str = Field(min_length=1, max_length=255)
    port: int = Field(ge=1, le=65535)


class NvrEdit(BaseModel):
    location_id: int
    name: str = Field(min_length=1, max_length=100)
    ip: str = Field(min_length=1, max_length=255)
    port: int = Field(ge=1, le=65535)
    vendor: str
    web_port: int | None = Field(default=None, ge=1, le=65535)
    retention_days: int | None = Field(default=None, ge=1, le=3650)


@app.put("/api/admin/nvrs/{i}")
def edit_nvr(i: int, b: NvrEdit, a=Depends(admin_user)):
    n = q(
        "SELECT n.name,n.ip,n.port,n.web_port,n.vendor,n.location_id,n.retention_days,l.name loc FROM nvrs n JOIN locations l ON l.id=n.location_id WHERE n.id=?",
        (i,),
        one=True,
    )
    if not n:
        raise HTTPException(404, "NVR not found")
    loc = q("SELECT name FROM locations WHERE id=?", (b.location_id,), one=True)
    if not loc:
        raise HTTPException(404, "Location not found")
    if b.vendor not in RTSP:
        raise HTTPException(400, "Unsupported NVR brand")
    name, ip = b.name.strip(), b.ip.strip()
    if not name or not ip:
        raise HTTPException(400, "NVR name and IP address are required")
    changes = []
    if n["location_id"] != b.location_id:
        changes.append(f"Moved from {n['loc']} to {loc['name']}")
    if n["name"] != name:
        changes.append(f"Renamed {n['name']} to {name}")
    if n["ip"] != ip or n["port"] != b.port:
        changes.append(f"Address {n['ip']}:{n['port']} → {ip}:{b.port}")
    if n["vendor"] != b.vendor:
        changes.append(f"Brand {n['vendor']} → {b.vendor}")
    web_port = b.web_port if b.web_port is not None else n["web_port"]
    if web_port != n["web_port"]:
        changes.append(f"Web port {n['web_port']} → {web_port}")
    if n["retention_days"] != b.retention_days:
        changes.append(
            f"Recording retention {n['retention_days'] or 'not set'} → {b.retention_days or 'not set'} day(s)"
        )
    if changes:
        if n["location_id"] != b.location_id:
            q(
                "UPDATE cameras SET area_id=NULL WHERE nvr_id=? AND location_id IS NULL", (i,), commit=True
            )  # cameras placed elsewhere keep their own location/area
        q(
            "UPDATE nvrs SET location_id=?,name=?,ip=?,port=?,vendor=?,web_port=?,retention_days=? WHERE id=?",
            (b.location_id, name, ip, b.port, b.vendor, web_port, b.retention_days, i),
            commit=True,
        )
        REGISTERED.clear()
        audit(a["username"], "edit_nvr", "; ".join(changes), location=loc["name"])
    return {"ok": True}


def _retention_report_rows():
    rows = q(
        """SELECT n.id, n.name, n.retention_days, l.name location,
                  COUNT(c.id) cameras
           FROM nvrs n JOIN locations l ON l.id=n.location_id
           LEFT JOIN cameras c ON c.nvr_id=n.id AND c.enabled=1
           GROUP BY n.id ORDER BY l.name, n.name"""
    )
    now = time.time()
    out = []
    for r in rows:
        d = dict(r)
        d["oldest_available"] = (
            time.strftime("%d-%b-%Y", time.localtime(now - d["retention_days"] * 86400))
            if d["retention_days"]
            else None
        )
        out.append(d)
    return out


@app.get("/api/admin/retention-report")
def retention_report(a=Depends(recording_reviewer)):
    return _retention_report_rows()


@app.get("/api/admin/retention-report.xlsx")
def retention_report_xlsx(a=Depends(recording_reviewer)):
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill
    except ImportError:
        raise HTTPException(
            400, "Excel support is not installed on the server (pip install openpyxl)."
        )
    rows = _retention_report_rows()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Recording retention"
    ws.append(["NVR / recorder", "Location", "Cameras", "Retention (days)", "Oldest available recording"])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="235347")
    for r in rows:
        ws.append(
            [
                r["name"],
                r["location"],
                r["cameras"],
                r["retention_days"] if r["retention_days"] else "Not set",
                r["oldest_available"] or "-",
            ]
        )
    for i, w in enumerate((28, 22, 10, 16, 24)):
        ws.column_dimensions[chr(65 + i)].width = w
    buf = io.BytesIO()
    wb.save(buf)
    audit(a["username"], "retention_report", f"Exported recording retention report ({len(rows)} NVR(s))")
    stamp = time.strftime("%d-%m-%Y")
    return Response(
        buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="recording-retention-{stamp}.xlsx"'},
    )


@app.put("/api/admin/nvrs/{i}/network")
def update_nvr_network(i: int, b: NvrNetwork, a=Depends(admin_user)):
    n = q(
        "SELECT n.name,n.ip,n.port,l.name loc FROM nvrs n JOIN locations l ON l.id=n.location_id WHERE n.id=?",
        (i,),
        one=True,
    )
    if not n:
        raise HTTPException(404, "NVR not found")
    q("UPDATE nvrs SET ip=?,port=? WHERE id=?", (b.ip.strip(), b.port, i), commit=True)
    REGISTERED.clear()
    audit(
        a["username"],
        "update_nvr_network",
        f"Updated {n['name']} address: {n['ip']}:{n['port']} → {b.ip.strip()}:{b.port}",
        location=n["loc"],
    )
    return {"ok": True}


@app.delete("/api/admin/nvrs/{i}")
def del_nvr(i: int, b: DeleteConfirm, a=Depends(admin_user)):
    n = q(
        "SELECT n.name,n.ip,n.port,l.name loc FROM nvrs n JOIN locations l ON l.id=n.location_id WHERE n.id=?",
        (i,),
        one=True,
    )
    confirm_delete_actor(a, b, f"NVR {n['name']}" if n else f"NVR {i}", n["loc"] if n else "")
    q("DELETE FROM nvrs WHERE id=?", (i,), commit=True)
    REGISTERED.clear()
    if n:
        audit(
            a["username"],
            "delete_nvr",
            f"Deleted {n['name']} ({n['ip']}:{n['port']}); confirmed by signed-in admin {a['username']}",
            location=n["loc"],
        )
    return {"ok": True}


@app.post("/api/admin/cameras")
def add_cam(b: CamIn, a=Depends(admin_user)):
    n = q(
        "SELECT n.name,l.name loc FROM nvrs n JOIN locations l ON l.id=n.location_id WHERE n.id=?",
        (b.nvr_id,),
        one=True,
    )
    if not n:
        raise HTTPException(404, "NVR not found")
    if q("SELECT 1 FROM cameras WHERE nvr_id=? AND channel=?", (b.nvr_id, b.channel), one=True):
        raise HTTPException(409, "That channel is already assigned to another camera on this NVR")
    i = q(
        "INSERT INTO cameras(nvr_id,name,channel) VALUES(?,?,?)", (b.nvr_id, b.name, b.channel), commit=True
    )
    audit(
        a["username"],
        "add_camera",
        f"Added camera {b.name} (channel {b.channel}) to {n['name']}",
        location=n["loc"],
    )
    return {"id": i}


class CamPatch(BaseModel):
    name: str | None = Field(default=None, max_length=60)
    enabled: bool | None = None
    channel: int | None = Field(default=None, ge=1, le=128)
    area_id: int | None = None
    location_id: int | None = (
        None  # move this camera to another dashboard location (the NVR itself does not move)
    )


@app.patch("/api/admin/cameras/{i}")
def patch_cam(i: int, b: CamPatch, a=Depends(admin_user)):
    cam = q(
        "SELECT c.name,c.enabled,c.channel,c.nvr_id,c.area_id,l.id location_id,l.name loc,n.location_id nvr_location_id,a.name area FROM cameras c JOIN nvrs n ON n.id=c.nvr_id JOIN locations l ON l.id=COALESCE(c.location_id,n.location_id) LEFT JOIN areas a ON a.id=c.area_id WHERE c.id=?",
        (i,),
        one=True,
    )
    if not cam:
        raise HTTPException(404, "Camera not found")
    changes = []
    if b.name is not None:
        name = b.name.strip() or "Camera"
        if name != cam["name"]:
            changes.append(f"Renamed camera {cam['name']} to {name}")
        q("UPDATE cameras SET name=? WHERE id=?", (name, i), commit=True)
    if b.enabled is not None:
        if int(b.enabled) != cam["enabled"]:
            changes.append("Made camera visible" if b.enabled else "Hid camera")
        q(
            "UPDATE cameras SET enabled=?, active=active*? WHERE id=?",
            (int(b.enabled), int(b.enabled), i),
            commit=True,
        )
    if b.channel is not None and b.channel != cam["channel"]:
        if q(
            "SELECT 1 FROM cameras WHERE nvr_id=? AND channel=? AND id<>?",
            (cam["nvr_id"], b.channel, i),
            one=True,
        ):
            raise HTTPException(409, "That channel is already assigned to another camera on this NVR")
        q("UPDATE cameras SET channel=? WHERE id=?", (b.channel, i), commit=True)
        changes.append(f"Changed channel {cam['channel']} to {b.channel}")
    target_loc, target_loc_name = cam["location_id"], cam["loc"]
    if b.location_id is not None and b.location_id != cam["location_id"]:
        newloc = q("SELECT id,name FROM locations WHERE id=?", (b.location_id,), one=True)
        if not newloc:
            raise HTTPException(404, "Location not found")
        target_loc, target_loc_name = newloc["id"], newloc["name"]
        # store an override only when it differs from the NVR's own location
        q(
            "UPDATE cameras SET location_id=? WHERE id=?",
            (None if target_loc == cam["nvr_location_id"] else target_loc, i),
            commit=True,
        )
        changes.append(f"Moved camera to location {target_loc_name}")
    want_area = b.area_id if "area_id" in b.model_fields_set else cam["area_id"]
    if want_area is not None:
        area = q("SELECT name,location_id FROM areas WHERE id=?", (want_area,), one=True)
        if not area:
            raise HTTPException(404, "Area not found")
        if area["location_id"] != target_loc:
            if "area_id" in b.model_fields_set:
                raise HTTPException(400, "Camera area must belong to the camera's location")
            want_area = None  # location changed: the old area does not exist there
    if want_area != cam["area_id"]:
        q("UPDATE cameras SET area_id=? WHERE id=?", (want_area, i), commit=True)
        changes.append(f"Assigned camera to {area['name'] if want_area is not None else 'no area'}")
    if changes:
        audit(a["username"], "edit_camera", f"{cam['name']}: " + "; ".join(changes), location=target_loc_name)
    return {"ok": True}


@app.delete("/api/admin/cameras/{i}")
def del_cam(i: int, b: DeleteConfirm, a=Depends(admin_user)):
    cam = q(
        "SELECT c.name,n.name nvr,l.name loc FROM cameras c JOIN nvrs n ON n.id=c.nvr_id JOIN locations l ON l.id=n.location_id WHERE c.id=?",
        (i,),
        one=True,
    )
    confirm_delete_actor(a, b, f"camera {cam['name']}" if cam else f"camera {i}", cam["loc"] if cam else "")
    q("DELETE FROM cameras WHERE id=?", (i,), commit=True)
    REGISTERED.discard((i, False))
    REGISTERED.discard((i, True))
    if cam:
        audit(
            a["username"],
            "delete_camera",
            f"Deleted camera {cam['name']} from {cam['nvr']}; confirmed by signed-in admin {a['username']}",
            location=cam["loc"],
        )
    return {"ok": True}


@app.post("/api/admin/users")
def add_user(b: UserIn, a=Depends(admin_user)):
    if b.role not in ("admin", "manager", "it_support", "user", "office"):
        raise HTTPException(400, "role must be admin, manager, it_support, office or user")
    # Office/TV accounts' camera access comes entirely from "Configure TV view", never from
    # location/area scope - force all_locations so one can never end up accidentally restricted.
    all_locations = True if b.role == "office" else b.all_locations
    location_ids = [] if b.role == "office" else list(dict.fromkeys(b.location_ids))
    area_ids = list(dict.fromkeys(b.area_ids))
    if not all_locations:
        if not location_ids:
            raise HTTPException(400, "Select at least one location")
        marks = ",".join("?" for _ in location_ids)
        known_locations = {
            r["id"] for r in q(f"SELECT id FROM locations WHERE id IN ({marks})", tuple(location_ids))
        }
        if known_locations != set(location_ids):
            raise HTTPException(400, "One or more locations no longer exist")
    restrict_areas = b.role in ("user", "it_support") and not b.all_areas
    area_names = []
    if restrict_areas:
        if not area_ids:
            raise HTTPException(400, "Select at least one allowed area")
        marks = ",".join("?" for _ in area_ids)
        area_names = q(
            f"SELECT a.id,a.name,a.location_id,l.name location FROM areas a JOIN locations l ON l.id=a.location_id WHERE a.id IN ({marks})",
            tuple(area_ids),
        )
        if {r["id"] for r in area_names} != set(area_ids):
            raise HTTPException(400, "One or more areas no longer exist")
        if not all_locations and any(r["location_id"] not in location_ids for r in area_names):
            raise HTTPException(400, "Each allowed area must belong to a selected location")
    all_areas = not restrict_areas
    try:
        i = q(
            "INSERT INTO users(username,pw_hash,role,all_locations,all_areas) VALUES(?,?,?,?,?)",
            (b.username, hash_pw(b.password), b.role, int(all_locations), int(all_areas)),
            commit=True,
        )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Username exists")
    if not all_locations:
        for l in location_ids:
            q("INSERT OR IGNORE INTO user_locations VALUES(?,?)", (i, l), commit=True)
    if restrict_areas:
        for area_id in area_ids:
            q("INSERT INTO user_areas(user_id,area_id) VALUES(?,?)", (i, area_id), commit=True)
    scope = (
        "all locations"
        if all_locations
        else ", ".join(
            (q("SELECT name FROM locations WHERE id=?", (lid,), one=True) or {"name": f"Location {lid}"})[
                "name"
            ]
            for lid in location_ids
        )
    )
    if restrict_areas:
        scope += "; areas: " + ", ".join(f"{r['location']} · {r['name']}" for r in area_names)
    audit(a["username"], "add_user", f"Created {b.role} account {b.username}; access: {scope}")
    return {"id": i}


class UserEdit(BaseModel):
    role: str | None = None
    all_locations: bool | None = None
    location_ids: list[int] | None = None
    all_areas: bool | None = None
    area_ids: list[int] | None = None
    password: str | None = Field(default=None, min_length=8)


class AccessChange(BaseModel):
    disabled: bool


@app.get("/api/access/users")
def access_users(a=Depends(access_manager)):
    rows = q("SELECT id,username,role,disabled FROM users ORDER BY username")
    rows = [r for r in rows if r["id"] != a["id"]]
    if a["role"] == "manager":
        rows = [r for r in rows if r["role"] == "user"]
    return [dict(r) for r in rows]


@app.patch("/api/access/users/{i}")
def change_user_access(i: int, b: AccessChange, a=Depends(access_manager)):
    target = q("SELECT id,username,role,disabled FROM users WHERE id=?", (i,), one=True)
    if not target:
        raise HTTPException(404, "User not found")
    if i == a["id"]:
        raise HTTPException(400, "You cannot remove your own access")
    if a["role"] == "manager" and target["role"] != "user":
        raise HTTPException(403, "Managers can only change user access")
    q("UPDATE users SET disabled=? WHERE id=?", (int(b.disabled), i), commit=True)
    audit(
        a["username"],
        "disable_user" if b.disabled else "enable_user",
        f"{'Blocked' if b.disabled else 'Restored'} sign-in for {target['username']} (role: {target['role']})",
    )
    return {"ok": True}


# ---------- office TV view (grid picked by IT support/admin/manager, read-only for the office user) ----------
class OfficeViewIn(BaseModel):
    camera_ids: list[int] = Field(default_factory=list, max_length=200)


@app.get("/api/office-view")
def my_office_view(u=Depends(current_user)):
    """The logged-in office user's own grid, in saved order. Any role can call this for itself,
    but it only returns something for an office account (others simply have no rows)."""
    rows = q(
        """SELECT c.id, c.name, c.active, COALESCE(c.location_id,n.location_id) location_id, l.name location,
               n.id nvr_id, n.name nvr
               FROM office_view_cameras o JOIN cameras c ON c.id=o.camera_id JOIN nvrs n ON n.id=c.nvr_id
               JOIN locations l ON l.id=COALESCE(c.location_id,n.location_id)
               WHERE o.username=? AND c.enabled=1 ORDER BY o.sort_order""",
        (u["username"],),
    )
    return [dict(r) for r in rows]


@app.get("/api/office-view/targets")
def office_view_targets(a=Depends(recording_reviewer)):
    """Office-role accounts that IT Support/admin/manager can configure a grid for."""
    return [dict(r) for r in q("SELECT id,username FROM users WHERE role='office' ORDER BY username")]


@app.get("/api/office-view/{username}")
def get_office_view(username: str, a=Depends(recording_reviewer)):
    target = q("SELECT username,role FROM users WHERE lower(username)=lower(?)", (username,), one=True)
    if not target or target["role"] != "office":
        raise HTTPException(404, "No office-role account with that username")
    assigned = [
        r["camera_id"]
        for r in q(
            "SELECT camera_id FROM office_view_cameras WHERE username=? ORDER BY sort_order", (target["username"],)
        )
    ]
    cameras = q(
        """SELECT c.id, c.name, l.name location, n.name nvr FROM cameras c JOIN nvrs n ON n.id=c.nvr_id
               JOIN locations l ON l.id=COALESCE(c.location_id,n.location_id)
               WHERE c.enabled=1 ORDER BY l.name, n.name, c.name""",
    )
    return {"assigned": assigned, "cameras": [dict(r) for r in cameras]}


@app.put("/api/office-view/{username}")
def set_office_view(username: str, b: OfficeViewIn, a=Depends(recording_reviewer)):
    target = q("SELECT username,role FROM users WHERE lower(username)=lower(?)", (username,), one=True)
    if not target or target["role"] != "office":
        raise HTTPException(404, "No office-role account with that username")
    ids = list(dict.fromkeys(b.camera_ids))
    if len(ids) > 24:
        raise HTTPException(400, "Pick at most 24 cameras for one TV view")
    if ids:
        marks = ",".join("?" for _ in ids)
        known = {r["id"] for r in q(f"SELECT id FROM cameras WHERE id IN ({marks})", tuple(ids))}
        if known != set(ids):
            raise HTTPException(400, "One or more cameras no longer exist")
    q("DELETE FROM office_view_cameras WHERE username=?", (target["username"],), commit=True)
    for idx, cid in enumerate(ids):
        q(
            "INSERT INTO office_view_cameras(username,camera_id,sort_order) VALUES(?,?,?)",
            (target["username"], cid, idx),
            commit=True,
        )
    audit(
        a["username"],
        "set_office_view",
        f"{a['username']} ({a['role']}) set the TV grid for {target['username']}: {len(ids)} camera(s)",
    )
    return {"ok": True}


@app.patch("/api/admin/users/{i}")
def edit_user(
    i: int, disabled: bool | None = None, b: UserEdit | None = Body(default=None), a=Depends(admin_user)
):
    target = q("SELECT id,username,role,all_locations,all_areas FROM users WHERE id=?", (i,), one=True)
    if not target:
        raise HTTPException(404, "User not found")
    if disabled is not None:
        if i == a["id"]:
            raise HTTPException(400, "Cannot disable yourself")
        q("UPDATE users SET disabled=? WHERE id=?", (int(disabled), i), commit=True)
        audit(
            a["username"],
            "disable_user" if disabled else "enable_user",
            f"{'Blocked' if disabled else 'Restored'} sign-in for {target['username']}",
        )
    if b is not None:
        role = b.role or target["role"]
        if role not in ("admin", "manager", "it_support", "user", "office"):
            raise HTTPException(400, "Role must be admin, manager, IT Support, Office or user")
        if i == a["id"] and role != "admin":
            raise HTTPException(400, "You cannot remove your own admin access")
        all_locations = target["all_locations"] if b.all_locations is None else int(b.all_locations)
        old_ids = [
            x["location_id"] for x in q("SELECT location_id FROM user_locations WHERE user_id=?", (i,))
        ]
        location_ids = list(dict.fromkeys(b.location_ids if b.location_ids is not None else old_ids))
        old_area_ids = [x["area_id"] for x in q("SELECT area_id FROM user_areas WHERE user_id=?", (i,))]
        area_ids = list(dict.fromkeys(b.area_ids if b.area_ids is not None else old_area_ids))
        all_areas = int(b.all_areas if b.all_areas is not None else target["all_areas"])
        if role not in ("user", "it_support"):
            all_areas, area_ids = 1, []
        if role == "office":
            # Office/TV accounts' camera access comes entirely from "Configure TV view", never
            # from location scope - force all_locations so one can never end up restricted.
            all_locations, location_ids = 1, []
        location_names = []
        if not all_locations:
            if not location_ids:
                raise HTTPException(400, "Select at least one location")
            marks = ",".join("?" for _ in location_ids)
            location_names = q(
                f"SELECT id,name FROM locations WHERE id IN ({marks}) ORDER BY name", tuple(location_ids)
            )
            if {x["id"] for x in location_names} != set(location_ids):
                raise HTTPException(400, "One or more locations no longer exist")
        area_names = []
        if not all_areas:
            if not area_ids:
                raise HTTPException(400, "Select at least one allowed area")
            marks = ",".join("?" for _ in area_ids)
            area_names = q(
                f"SELECT a.id,a.name,a.location_id,l.name location FROM areas a JOIN locations l ON l.id=a.location_id WHERE a.id IN ({marks})",
                tuple(area_ids),
            )
            if {r["id"] for r in area_names} != set(area_ids):
                raise HTTPException(400, "One or more areas no longer exist")
            if not all_locations and any(r["location_id"] not in location_ids for r in area_names):
                raise HTTPException(400, "Each allowed area must belong to a selected location")
        changes = []
        if role != target["role"]:
            changes.append(f"Role {target['role']} to {role}")
        if all_locations != target["all_locations"] or (
            not all_locations and set(location_ids) != set(old_ids)
        ):
            changes.append(
                "Access to all locations"
                if all_locations
                else "Access to: " + ", ".join(x["name"] for x in location_names)
            )
        if all_areas != target["all_areas"] or (not all_areas and set(area_ids) != set(old_area_ids)):
            changes.append(
                "Access to all areas"
                if all_areas
                else "Area access updated: " + ", ".join(f"{r['location']} · {r['name']}" for r in area_names)
            )
        if b.password:
            changes.append("Reset account password")
        if changes:
            if b.password:
                q(
                    "UPDATE users SET role=?,all_locations=?,all_areas=?,pw_hash=? WHERE id=?",
                    (role, all_locations, all_areas, hash_pw(b.password), i),
                    commit=True,
                )
            else:
                q(
                    "UPDATE users SET role=?,all_locations=?,all_areas=? WHERE id=?",
                    (role, all_locations, all_areas, i),
                    commit=True,
                )
            if b.all_locations is not None or b.location_ids is not None or role == "office":
                q("DELETE FROM user_locations WHERE user_id=?", (i,), commit=True)
                if not all_locations:
                    for loc_id in location_ids:
                        q(
                            "INSERT INTO user_locations(user_id,location_id) VALUES(?,?)",
                            (i, loc_id),
                            commit=True,
                        )
            if b.all_areas is not None or b.area_ids is not None or role not in ("user", "it_support"):
                q("DELETE FROM user_areas WHERE user_id=?", (i,), commit=True)
                if not all_areas:
                    for area_id in area_ids:
                        q("INSERT INTO user_areas(user_id,area_id) VALUES(?,?)", (i, area_id), commit=True)
            audit(a["username"], "edit_user", f"Updated {target['username']}: " + "; ".join(changes))
    return {"ok": True}


@app.delete("/api/admin/users/{i}")
def delete_user(i: int, b: DeleteConfirm, a=Depends(admin_user)):
    target = q("SELECT id,username,role FROM users WHERE id=?", (i,), one=True)
    if not target:
        raise HTTPException(404, "User not found")
    if i == a["id"]:
        raise HTTPException(400, "You cannot delete your own account")
    confirm_delete_actor(a, b, f"user {target['username']}", target["username"])
    q("DELETE FROM user_locations WHERE user_id=?", (i,), commit=True)
    q("DELETE FROM user_areas WHERE user_id=?", (i,), commit=True)
    q("DELETE FROM office_view_cameras WHERE username=?", (target["username"],), commit=True)
    q("DELETE FROM users WHERE id=?", (i,), commit=True)
    audit(
        a["username"],
        "delete_user",
        f"Deleted account: {target['username']} ({target['role']}); confirmed by signed-in admin {a['username']}",
    )
    return {"ok": True}


@app.get("/api/admin/audit")
def get_audit(limit: int = 200, a=Depends(access_manager)):
    return [dict(r) for r in q("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (min(limit, 1000),))]


# ---------- feedback (any signed-in user can send one, only admin can read them) ----------
@app.post("/api/feedback")
def send_feedback(b: FeedbackIn, u=Depends(current_user)):
    q(
        "INSERT INTO feedback(username,role,message,ts) VALUES(?,?,?,?)",
        (u["username"], u["role"], b.message.strip(), time.time()),
        commit=True,
    )
    return {"ok": True}


@app.get("/api/admin/feedback")
def list_feedback(a=Depends(admin_user)):
    return [dict(r) for r in q("SELECT * FROM feedback ORDER BY ts DESC")]


@app.get("/api/admin/feedback/unseen-count")
def feedback_unseen_count(a=Depends(admin_user)):
    return {"n": q("SELECT COUNT(*) n FROM feedback WHERE seen=0", one=True)["n"]}


@app.post("/api/admin/feedback/mark-seen")
def feedback_mark_seen(a=Depends(admin_user)):
    q("UPDATE feedback SET seen=1 WHERE seen=0", commit=True)
    return {"ok": True}


@app.delete("/api/admin/feedback/{i}")
def delete_feedback(i: int, a=Depends(admin_user)):
    q("DELETE FROM feedback WHERE id=?", (i,), commit=True)
    return {"ok": True}


@app.post("/api/admin/audit/clear")
def clear_audit(b: ClearAuditRequest, request: Request, u=Depends(current_user)):
    if u["role"] not in ("admin", "manager"):
        audit(
            u["username"],
            "clear_audit_denied",
            "Unauthorized role attempted to clear logs",
            request.client.host if request.client else "",
        )
        raise HTTPException(403, "You are not authorized to clear logs.")
    ip = request.client.host if request.client else ""
    confirm_key = f"audit-clear:{u['username'].lower()}|{ip}"
    if locked(confirm_key):
        raise HTTPException(429, "Too many password checks. Try again in a few minutes.")
    if not check_pw(b.password, u["pw_hash"]):
        n, first_ts = FAILS.get(confirm_key, (0, time.time()))
        FAILS[confirm_key] = (n + 1, first_ts)
        audit(u["username"], "clear_audit_denied", "Password verification failed; no logs were cleared", ip)
        raise HTTPException(403, "Password could not be verified. No logs were cleared.")
    FAILS.pop(confirm_key, None)

    now = time.time()
    if b.mode == "selected":
        ids = sorted(set(b.ids))
        if not ids or any(i < 1 for i in ids):
            raise HTTPException(400, "Select at least one log entry to remove.")
        start_ts = end_ts = None
        detail_range = "individual selection"
    elif b.mode == "all":
        start_ts = end_ts = None
        detail_range = "all time"
    elif b.mode == "duration":
        seconds = b.days * 86400 + b.hours * 3600 + b.minutes * 60
        if seconds <= 0:
            raise HTTPException(400, "Choose at least one minute to clear.")
        start_ts, end_ts = now - seconds, now
        detail_range = f"last {b.days}d {b.hours}h {b.minutes}m"
    else:
        if b.start_ts is None or b.end_ts is None or b.start_ts >= b.end_ts or b.end_ts > now + 5:
            raise HTTPException(400, "Choose a valid date and time range ending no later than now.")
        start_ts, end_ts = b.start_ts, b.end_ts
        detail_range = f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(start_ts))} to {time.strftime('%Y-%m-%d %H:%M', time.localtime(end_ts))}"

    with closing(db()) as c:
        c.execute("BEGIN IMMEDIATE")
        if b.mode == "selected":
            placeholders = ",".join("?" for _ in ids)
            deleted = c.execute(f"DELETE FROM audit_log WHERE id IN ({placeholders})", ids).rowcount
        elif start_ts is None:
            deleted = c.execute("DELETE FROM audit_log").rowcount
        else:
            deleted = c.execute(
                "DELETE FROM audit_log WHERE ts >= ? AND ts <= ?", (start_ts, end_ts)
            ).rowcount
        c.execute(
            "INSERT INTO audit_log(ts,username,action,detail,ip,location) VALUES(?,?,?,?,?,?)",
            (
                time.time(),
                u["username"],
                "clear_audit",
                f"Cleared {deleted} log entr{'y' if deleted == 1 else 'ies'} from {detail_range}; clear event retained",
                ip,
                "",
            ),
        )
        c.commit()
    return {"ok": True, "deleted": deleted}


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
