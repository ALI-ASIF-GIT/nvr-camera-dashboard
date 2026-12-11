"""Run: python tests/test_bulk_import.py   (needs openpyxl for the xlsx part)"""
import io, os, sys, tempfile
from pathlib import Path
os.environ.update(NVR_DATA=tempfile.mkdtemp(), ADMIN_PASSWORD="test-only-admin-password", GO2RTC_URL="http://127.0.0.1:1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
import app, bulk, discover
ok = lambda n, c: print(("PASS " if c else "FAIL ") + n)

CAMS = {"10.1.1.1": ["O.B._Gate", "OB Ward 1", "N.B_AMS-Room", "N.B Basement", "Random Cam"],
        "10.1.1.2": ["Main Entrance", "Pharmacy"]}
CALLS = []
async def fake_discover(vendor, ip, web, port, user, pw, max_channels=32):
    CALLS.append(ip)
    if pw == "bad": raise discover.DiscoveryError("The NVR rejected the username or password.", "auth")
    if ip not in CAMS: raise discover.DiscoveryError("Cannot reach", "unreachable")
    return {"model": "X", "channels": [{"channel": i + 1, "name": n, "src_ip": "", "src_port": None, "online": True} for i, n in enumerate(CAMS[ip])]}
discover.discover_nvr = fake_discover
app.tcp_ok = lambda *a, **k: True

csvdata = ("NVR name,IP,Username,Password,Brand,Default location\n"
           "Old,10.1.1.1,viewer,pw1,CP Plus,\n"
           "Gate NVR,10.1.1.2,viewer,pw2,Hikvision,Main Gate\n"
           "Bad,10.1.1.3,viewer,bad,cpplus,North Campus\n"
           "Down,10.9.9.9,viewer,pw,cpplus,North Campus\n"
           "Dup,10.1.1.1,viewer,pw1,cpplus,North Campus\n"
           "Example,10.0.0.11,viewer,change-me,cpplus,\n"
           "Weird,10.1.1.5,viewer,pw,Samsung,North Campus\n").encode()

ok("parser: synonyms + limits", bulk.parse_file("a.csv", csvdata)["rows"][0]["ip"] == "10.1.1.1" and bulk.parse_file("a.pdf", b"x")["error"])
ok("match: O.B. also matches OB_Gate", bulk.match_rules("OB_Gate", [{"keyword": "O.B.", "location": "Old Block-A", "area": ""}])[0] == "Old Block-A")
ok("match: N.B. does not match 'Nb' inside words", bulk.match_rules("Unbound", [{"keyword": "N.B.", "location": "X", "area": ""}])[0] == "")
ok("guess area", bulk.guess_area("OPD Corridor 2") == "OPD" and bulk.guess_area("xyz") == "")

with TestClient(app.app) as c:
    ok("anonymous blocked", TestClient(app.app).post("/api/admin/bulk/preview?filename=a.csv", content=b"x").status_code in (401, 403))
    c.post("/api/login", json={"username": "admin", "password": "test-only-admin-password"})
    r = c.get("/api/admin/bulk/rules").json()
    ok("starter rules seeded", {x["keyword"] for x in r} >= {"O.B.", "N.B."})
    ok("template csv", c.get("/api/admin/bulk/template.csv").status_code == 200)
    try:
        import openpyxl
        t = c.get("/api/admin/bulk/template.xlsx"); ok("template xlsx", t.status_code == 200 and bulk.parse_file("t.xlsx", t.content)["rules"])
    except ImportError: print("SKIP xlsx (openpyxl missing)")
    c.post("/api/admin/locations", json={"name": "North Campus"})
    r = c.post("/api/admin/bulk/preview?filename=n.csv&vendor=cpplus&guess_areas=1", content=csvdata)
    ok("preview 200", r.status_code == 200)
    j = r.json(); it = {i["ip"]: i for i in j["items"] if i["status"] == "ok"}
    st = [(i["ip"], i["status"]) for i in j["items"]]
    ok("statuses", st == [("10.1.1.1","ok"),("10.1.1.2","ok"),("10.1.1.3","auth"),("10.9.9.9","unreachable"),("10.1.1.1","duplicate"),("10.1.1.5","invalid")])
    ok("example 'change-me' row ignored", "10.0.0.11" not in it and "10.0.0.11" not in CALLS)
    ok("duplicate in file flagged", sum(1 for i in j["items"] if i["status"] == "duplicate") == 1)
    ok("one login per NVR", CALLS.count("10.1.1.1") == 1)
    cams = {x["name"]: x for x in it["10.1.1.1"]["cameras"]}
    ok("O.B. -> Old Block-A", cams["O.B._Gate"]["location"] == "Old Block-A" and cams["OB Ward 1"]["location"] == "Old Block-A")
    ok("N.B. -> New Block-B", cams["N.B_AMS-Room"]["location"] == "New Block-B")
    ok("areas guessed", cams["O.B._Gate"]["area"] == "Gate" and cams["OB Ward 1"]["area"] == "Wards" and cams["N.B Basement"]["area"] == "Basement")
    ok("unmatched camera takes NVR home block", cams["Random Cam"]["location"] in ("Old Block-A", "New Block-B"))
    ok("new locations listed", "Old Block-A" in j["new_locations"] and "Main Gate" in j["new_locations"] and "North Campus" not in j["new_locations"])
    ok("passwords never returned", "pw1" not in r.text and "_creds" not in r.text)
    tok = j["token"]
    ok("wrong token rejected", c.post("/api/admin/bulk/commit", json={"token": "nope", "rows": [2]}).status_code == 400)
    ok_rows = [i["row"] for i in j["items"] if i["status"] == "ok"]
    r = c.post("/api/admin/bulk/commit", json={"token": tok, "rows": ok_rows}); k = r.json()
    ok("commit counts", r.status_code == 200 and k["nvrs"] == 2 and k["cameras"] == 7)
    locs = {x["name"] for x in app.q("SELECT name FROM locations")}
    ok("locations auto-created", {"Old Block-A", "New Block-B", "Main Gate"} <= locs)
    ok("areas auto-created", app.q("SELECT 1 FROM areas a JOIN locations l ON l.id=a.location_id WHERE l.name='Old Block-A' AND a.name='Gate'", one=True) is not None)
    row = app.q("SELECT cred_enc FROM nvrs WHERE ip='10.1.1.1'", one=True)
    ok("creds encrypted + usable", "pw1" not in row["cred_enc"] and app.FERNET.decrypt(row["cred_enc"].encode()).decode() == "viewer\npw1")
    ok("camera effective location", app.q("SELECT l.name FROM cameras c JOIN nvrs n ON n.id=c.nvr_id JOIN locations l ON l.id=COALESCE(c.location_id,n.location_id) WHERE c.name='N.B_AMS-Room'", one=True)["name"] == "New Block-B")
    ok("token single-use", c.post("/api/admin/bulk/commit", json={"token": tok, "rows": ok_rows}).status_code == 400)
    j2 = c.post("/api/admin/bulk/preview?filename=n.csv&vendor=cpplus", content=csvdata).json()
    ok("re-upload -> already added", sum(1 for i in j2["items"] if i["status"] == "duplicate") >= 2)
    ok("audit written", app.q("SELECT 1 FROM audit_log WHERE action='bulk_import'", one=True) is not None)
    ok("rule add/delete", (lambda i: c.delete(f"/api/admin/bulk/rules/{i}").status_code == 200)(c.post("/api/admin/bulk/rules", json={"keyword": "ICU", "area": "ICU"}).json()["id"]))
    ok("rule needs target", c.post("/api/admin/bulk/rules", json={"keyword": "zz"}).status_code == 400)
    ok("needs_location when nothing known", c.post("/api/admin/bulk/preview?filename=n.csv", content=b"IP,Username,Password\n10.1.1.2,u,p\n").json()["items"][0]["status"] in ("needs_location", "duplicate"))
