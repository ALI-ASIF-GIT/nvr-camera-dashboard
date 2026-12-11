"""Run: python tests/test_recording_admin.py  (admin recording requests auto-approve; others stay pending)"""
import os, sys, tempfile, time
os.environ["NVR_DATA"]=tempfile.mkdtemp(); os.environ["ADMIN_PASSWORD"]="test-only-admin-password"; os.environ["GO2RTC_URL"]="http://127.0.0.1:1"
from pathlib import Path; sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
import app
ok=lambda n,c: print(("PASS " if c else "FAIL ")+n)
with TestClient(app.app) as c:
    c.post("/api/login",json={"username":"admin","password":"test-only-admin-password"})
    app.q("INSERT INTO locations(name) VALUES('L')",commit=True); lid=app.q("SELECT id FROM locations",one=True)["id"]
    enc=app.FERNET.encrypt(b"u\np").decode()
    app.q("INSERT INTO nvrs(location_id,name,ip,cred_enc) VALUES(?,?,?,?)",(lid,"N","10.0.0.1",enc),commit=True); nid=app.q("SELECT id FROM nvrs",one=True)["id"]
    app.q("INSERT INTO cameras(nvr_id,name,channel) VALUES(?,?,1)",(nid,"Cam"),commit=True); cid=app.q("SELECT id FROM cameras",one=True)["id"]
    now=time.time(); body=lambda k:{"camera_id":cid,"kind":k,"start_ts":now-7200,"end_ts":now-3600}
    r=c.post("/api/recording-requests",json=body("view")); ok("admin view auto-approved",r.status_code==200 and r.json()["status"]=="approved" and r.json()["hash_id"]=="")
    r=c.post("/api/recording-requests",json=body("download")); j=r.json(); ok("admin download auto-approved + export id",j["status"]=="approved" and len(j["hash_id"])==20 and j["filename"])
    r=c.get(f"/api/recording-requests/{j['id']}/download"); ok("approved gate passes (501 = archive not connected, not 403)",r.status_code==501)
    ok("audit has auto-approve",app.q("SELECT COUNT(*) n FROM audit_log WHERE detail LIKE 'Auto-approved%'",one=True)["n"]==2)
    # non-admin must still need approval
    r=c.post("/api/admin/users",json={"username":"viewer1","password":"viewerpass1","role":"user","all_locations":True}); print("mkuser",r.status_code,r.text[:120])
    c2=TestClient(app.app); c2.post("/api/login",json={"username":"viewer1","password":"viewerpass1"})
    r=c2.post("/api/recording-requests",json=body("view")); ok("non-admin without reason is rejected (400)",r.status_code==400)
    r=c2.post("/api/recording-requests",json={**body("view"),"reason":"Incident check at gate"}); j=r.json(); ok("non-admin stays pending, reason saved",r.status_code==200 and j["status"]=="pending" and j["reason"]=="Incident check at gate")
    r=c.post(f"/api/recording-requests/{j['id']}/decision",json={"status":"denied"}); ok("decline without reason is rejected (400)",r.status_code==400)
    r=c.post(f"/api/recording-requests/{j['id']}/decision",json={"status":"denied","reason":"Not related to your area"}); ok("decline with reason saved",r.status_code==200 and r.json()["decision_reason"]=="Not related to your area" and r.json()["status"]=="denied")
    mine=c2.get("/api/recording-requests").json(); ok("requester sees decline reason",mine[0]["decision_reason"]=="Not related to your area")
    r=c2.post("/api/recording-requests",json={**body("download"),"reason":"Need clip for HR case"}); k=r.json()
    r=c.post(f"/api/recording-requests/{k['id']}/decision",json={"status":"approved"}); ok("approve needs no reason",r.status_code==200 and r.json()["status"]=="approved")
