"""Check an NVR from this PC without the dashboard. Read-only; makes about 5 requests.
Usage:  python probe_nvr.py 10.20.1.15 --user viewer [--vendor hikvision|cpplus|dahua|generic] [--web-port 80] [--port 554] [--raw]
The password is asked at the prompt (not stored, not shown). --raw also prints what the NVR replied (logins hidden) so it can be shared for debugging."""
import argparse, asyncio, getpass, json, re
import httpx
import discover

ap = argparse.ArgumentParser()
ap.add_argument("ip"); ap.add_argument("--user", required=True); ap.add_argument("--vendor", default="hikvision")
ap.add_argument("--web-port", type=int, default=80); ap.add_argument("--port", type=int, default=554); ap.add_argument("--raw", action="store_true")
a = ap.parse_args(); pw = getpass.getpass("NVR password: ")

PATHS = {"hikvision": ["/ISAPI/System/deviceInfo", "/ISAPI/ContentMgmt/InputProxy/channels", "/ISAPI/ContentMgmt/InputProxy/channels/status", "/ISAPI/System/Video/inputs/channels"],
         "dahua": ["/cgi-bin/magicBox.cgi?action=getSystemInfo", "/cgi-bin/configManager.cgi?action=getConfig&name=ChannelTitle", "/cgi-bin/configManager.cgi?action=getConfig&name=RemoteDevice"]}
PATHS["cpplus"] = PATHS["dahua"]
HIDE = re.compile(r"(?i)(<(userName|password|serialNumber)>.*?</\2>|(password|serialNumber|userName)=.*)")

async def raw():
    ip = discover.clean_host(a.ip)
    async with httpx.AsyncClient(timeout=6) as c:
        for p in PATHS.get(a.vendor, []):
            try:
                r = await c.get(f"http://{ip}:{a.web_port}{p}", auth=httpx.DigestAuth(a.user, pw))
                if r.status_code == 401 and "basic" in r.headers.get("www-authenticate", "").lower():
                    r = await c.get(f"http://{ip}:{a.web_port}{p}", auth=httpx.BasicAuth(a.user, pw))
                print(f"\n--- {p} -> HTTP {r.status_code}\n{HIDE.sub('[hidden]', r.text[:1800])}")
            except httpx.HTTPError as e:
                print(f"\n--- {p} -> failed: {type(e).__name__}")

async def main():
    try:
        res = await discover.discover_nvr(a.vendor, a.ip, a.web_port, a.port, a.user, pw)
        print(f"\nFound {res['count']} cameras ({res['online']} online) via {res['method']}. Model: {res['model'] or '-'}")
        for n in res["notes"]: print("Note:", n)
        for c in res["channels"]:
            print(f"  ch{c['channel']:>3}  {c['name'][:28]:<28} {(c['src_ip'] + (':' + str(c['src_port']) if c['src_port'] else '')) or '-':<22} {'online' if c['online'] else 'OFFLINE'}")
    except discover.DiscoveryError as e:
        print("\nFAILED:", e)
    if a.raw:
        await raw()
asyncio.run(main())
