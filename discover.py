"""Finds the cameras behind an NVR, or tests one camera, without saving anything.

Order for an NVR: brand web API (Hikvision ISAPI / Dahua-CP Plus CGI) -> fallback: try every channel's RTSP stream.
A camera that answers the RTSP DESCRIBE with 200 is known to be viewable, whatever the brand.
"""

import asyncio, hashlib, ipaddress, re, secrets
import xml.etree.ElementTree as ET
from urllib.parse import quote

import httpx

RTSP_PATHS = {  # {ch} = channel number; sub-stream (light on the network)
    "hikvision": "/Streaming/Channels/{ch}02",
    "cpplus": "/cam/realmonitor?channel={ch}&subtype=1",
    "dahua": "/cam/realmonitor?channel={ch}&subtype=1",
    "generic": "/{ch}",
}
_HOST = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")


class DiscoveryError(Exception):
    def __init__(self, message, code="error"):
        super().__init__(message)
        self.code = code  # auth | unreachable | error


def clean_host(h: str) -> str:
    h = (h or "").strip()
    try:
        a = ipaddress.ip_address(h)
        if a.is_link_local or a.is_multicast or a.is_unspecified:
            raise DiscoveryError("That address cannot be used.")
        return h
    except ValueError:
        pass
    if not _HOST.match(h):
        raise DiscoveryError("That IP address does not look right. Use something like 10.20.1.15.")
    return h


# ---------------- RTSP check ----------------
def _kv(header: str) -> dict:
    return dict(re.findall(r'(\w+)="?([^",]*)"?', header))


def _digest(user, pw, method, uri, h):
    ha1 = hashlib.md5(f"{user}:{h['realm']}:{pw}".encode()).hexdigest()
    ha2 = hashlib.md5(f"{method}:{uri}".encode()).hexdigest()
    if "auth" in h.get("qop", ""):
        cn, nc = secrets.token_hex(8), "00000001"
        r = hashlib.md5(f"{ha1}:{h['nonce']}:{nc}:{cn}:auth:{ha2}".encode()).hexdigest()
        extra = f', qop=auth, nc={nc}, cnonce="{cn}"'
    else:
        r = hashlib.md5(f"{ha1}:{h['nonce']}:{ha2}".encode()).hexdigest()
        extra = ""
    return f'Digest username="{user}", realm="{h["realm"]}", nonce="{h["nonce"]}", uri="{uri}", response="{r}"{extra}'


async def _describe(ip, port, uri, auth=None, timeout=4):
    r, w = await asyncio.wait_for(asyncio.open_connection(ip, port), timeout)
    try:
        msg = f"DESCRIBE {uri} RTSP/1.0\r\nCSeq: 1\r\nAccept: application/sdp\r\nUser-Agent: camera-dashboard\r\n"
        if auth:
            msg += f"Authorization: {auth}\r\n"
        w.write((msg + "\r\n").encode())
        await w.drain()
        data = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), timeout)
        return data.decode(errors="replace")
    finally:
        w.close()


async def rtsp_check(ip, port, path, user, pw) -> str:
    """Returns ok | auth | missing | unreachable."""
    uri = f"rtsp://{ip}:{port}{path}"
    try:
        resp = await _describe(ip, port, uri)
        code = int(resp.split(None, 2)[1])
        if code == 401:
            m = re.search(r"WWW-Authenticate:\s*(.+)", resp, re.I)
            hdr = m.group(1).strip() if m else ""
            if hdr.lower().startswith("digest"):
                auth = _digest(user, pw, "DESCRIBE", uri, _kv(hdr))
            else:
                import base64

                auth = "Basic " + base64.b64encode(f"{user}:{pw}".encode()).decode()
            resp = await _describe(ip, port, uri, auth)
            code = int(resp.split(None, 2)[1])
        if code == 200:
            return "ok"
        if code in (401, 403):
            return "auth"
        return "missing"
    except (OSError, asyncio.TimeoutError, ValueError, IndexError, asyncio.IncompleteReadError):
        return "unreachable"


async def test_camera(vendor, ip, port, user, pw):
    ip = clean_host(ip)
    path = RTSP_PATHS.get(vendor, RTSP_PATHS["generic"]).format(ch=1)
    s = await rtsp_check(ip, port, path, user, pw)
    msg = {
        "ok": "Connected. The camera video is reachable.",
        "auth": "The camera rejected the username or password.",
        "missing": "The camera answered, but not at the expected video address. Check the brand.",
        "unreachable": f"Cannot reach {ip}:{port}. Check the IP, the port and the network.",
    }[s]
    return {"ok": s == "ok", "status": s, "message": msg}


async def _probe(vendor, ip, rtsp_port, user, pw, max_channels):
    path = RTSP_PATHS.get(vendor, RTSP_PATHS["generic"])
    sem = asyncio.Semaphore(12)

    async def one(ch):
        async with sem:
            return ch, await rtsp_check(ip, rtsp_port, path.format(ch=ch), user, pw)

    first = await one(1)  # one login attempt first: a wrong password must not be repeated on every channel
    if first[1] == "auth":
        raise DiscoveryError("The NVR rejected the username or password.", "auth")
    res = [first] + list(await asyncio.gather(*(one(c) for c in range(2, max_channels + 1))))
    states = {s for _, s in res}
    if states == {"unreachable"}:
        raise DiscoveryError(
            f"Cannot reach {ip}:{rtsp_port}. Check the IP, the port and the network.", "unreachable"
        )
    if states <= {"auth"}:
        raise DiscoveryError("The NVR rejected the username or password.", "auth")
    return [
        {"channel": c, "name": f"Camera {c}", "src_ip": "", "src_port": None, "online": True}
        for c, s in res
        if s == "ok"
    ]


# ---------------- web API helpers ----------------
def _xml(text: str):
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise DiscoveryError("The NVR sent a reply that cannot be read.")
    root = ET.fromstring(text)
    for el in root.iter():
        el.tag = el.tag.split("}", 1)[-1]
    return root


def _t(el, path, default=""):
    x = el.find(path)
    return (x.text or "").strip() if x is not None and x.text else default


def _int(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


async def _get(c: httpx.AsyncClient, url, user, pw):
    """GET with Digest then Basic auth. Returns text, or None when the path does not exist."""
    try:
        r = await c.get(url, auth=httpx.DigestAuth(user, pw))
        if r.status_code == 401 and "basic" in r.headers.get("www-authenticate", "").lower():
            r = await c.get(url, auth=httpx.BasicAuth(user, pw))
    except httpx.HTTPError:
        raise DiscoveryError("Cannot open the NVR web page. Check the IP and the web port.", "unreachable")
    if r.status_code == 401:
        raise DiscoveryError("The NVR rejected the username or password.", "auth")
    if r.status_code == 403:
        raise DiscoveryError(
            "This login is not allowed to read the camera list. Use a login with remote settings permission.",
            "auth",
        )
    if r.status_code >= 400:
        return None
    return r.text[:2_000_000]


# ---------------- Hikvision ----------------
async def hikvision(ip, web_port, user, pw):
    base = f"http://{ip}:{web_port}/ISAPI"
    async with httpx.AsyncClient(timeout=6) as c:
        info = await _get(c, f"{base}/System/deviceInfo", user, pw)
        model = ""
        if info:
            r = _xml(info)
            model = " ".join(x for x in (_t(r, "model"), _t(r, "deviceName")) if x)
        chans = await _get(c, f"{base}/ContentMgmt/InputProxy/channels", user, pw)
        out = {}
        if chans:
            for ch in _xml(chans).iter("InputProxyChannel"):
                n = _int(_t(ch, "id"))
                if n:
                    out[n] = {
                        "channel": n,
                        "name": _t(ch, "name") or f"Camera {n}",
                        "src_ip": _t(ch, "sourceInputPortDescriptor/ipAddress"),
                        "src_port": _int(_t(ch, "sourceInputPortDescriptor/managePortNo")),
                        "online": None,
                    }
        if out:
            st = await _get(c, f"{base}/ContentMgmt/InputProxy/channels/status", user, pw)
            if st:
                for s in _xml(st).iter("InputProxyChannelStatus"):
                    n = _int(_t(s, "id"))
                    if n in out:
                        out[n]["online"] = _t(s, "online").lower() == "true"
        else:  # analog / hybrid recorder: plain video inputs
            vin = await _get(c, f"{base}/System/Video/inputs/channels", user, pw)
            if vin:
                for ch in _xml(vin).iter("VideoInputChannel"):
                    n = _int(_t(ch, "id"))
                    if n:
                        out[n] = {
                            "channel": n,
                            "name": _t(ch, "name") or f"Camera {n}",
                            "src_ip": "",
                            "src_port": None,
                            "online": None,
                        }
    return model, [out[k] for k in sorted(out)]


async def hikvision_status(ip, web_port, user, pw):
    async with httpx.AsyncClient(timeout=6) as c:
        st = await _get(c, f"http://{ip}:{web_port}/ISAPI/ContentMgmt/InputProxy/channels/status", user, pw)
    if not st:
        return None
    return {
        _int(_t(s, "id")): _t(s, "online").lower() == "true" for s in _xml(st).iter("InputProxyChannelStatus")
    }


# ---------------- Dahua / CP Plus ----------------
def _cgi(text):
    return dict(l.split("=", 1) for l in text.replace("\r", "").split("\n") if "=" in l)


async def dahua(ip, web_port, user, pw):
    base = f"http://{ip}:{web_port}/cgi-bin"
    async with httpx.AsyncClient(timeout=6) as c:
        sysinfo = await _get(c, f"{base}/magicBox.cgi?action=getSystemInfo", user, pw)
        model = _cgi(sysinfo).get("deviceType", "").strip() if sysinfo else ""
        if model.isdigit():
            model = ""  # some firmware returns a bare code, which means nothing to a person
        titles = await _get(c, f"{base}/configManager.cgi?action=getConfig&name=ChannelTitle", user, pw)
        remote = await _get(c, f"{base}/configManager.cgi?action=getConfig&name=RemoteDevice", user, pw)
    names = {}
    for k, v in _cgi(titles or "").items():
        m = re.match(r"table\.ChannelTitle\[(\d+)\]\.Name$", k)
        if m:
            names[int(m.group(1)) + 1] = v.strip()
    devs = {}
    for k, v in _cgi(remote or "").items():
        m = re.match(r"table\.RemoteDevice\.?(\[\d+\]|[^.=\s]+)\.(Address|Port|Enable)$", k)
        if m:
            devs.setdefault(m.group(1), {})[m.group(2)] = v.strip()
    devs = [d for d in devs.values() if d.get("Address")]
    channels = []
    for n in sorted(names):
        d = devs[n - 1] if len(devs) == len(names) else {}  # only trust the pairing when the counts agree
        channels.append(
            {
                "channel": n,
                "name": names[n] or f"Camera {n}",
                "src_ip": d.get("Address", ""),
                "src_port": _int(d.get("Port")),
                "online": None,
            }
        )
    return model, channels


# ---------------- public entry points ----------------
async def discover_nvr(vendor, ip, web_port, rtsp_port, user, pw, max_channels=32):
    ip = clean_host(ip)
    notes, model, channels, method = [], "", [], "probe"
    api = {"hikvision": hikvision, "dahua": dahua, "cpplus": dahua}.get(vendor)
    if api:
        try:
            model, channels = await api(ip, web_port, user, pw)
            method = "api"
        except DiscoveryError as e:
            if e.code == "auth":
                raise
            notes.append(f"{e} Trying each camera stream instead.")
        except (ET.ParseError, ValueError):
            notes.append("The NVR camera list could not be read. Trying each camera stream instead.")
        if api and not channels and method == "api":
            notes.append("The NVR did not list any cameras. Trying each camera stream instead.")
            method = "probe"
    if not channels:
        channels = await _probe(vendor, ip, rtsp_port, user, pw, max_channels)
        method = "probe"
        if vendor == "generic":
            notes.append(f"Brand is not listed, so channels 1 to {max_channels} were tried one by one.")
    if not channels:
        raise DiscoveryError(
            "The NVR is reachable, but no camera video was found. Check the brand and the login."
        )
    return {
        "model": model,
        "method": method,
        "count": len(channels),
        "online": sum(1 for c in channels if c["online"]),
        "status_known": all(c["online"] is not None for c in channels),
        "channels": channels,
        "notes": notes,
    }


async def channel_status(vendor, ip, web_port, user, pw):
    """{channel: online} straight from the NVR, or None if this brand cannot tell cheaply."""
    if vendor == "hikvision":
        return await hikvision_status(ip, web_port, user, pw)
    return None
