"""Bulk NVR import helpers: read an Excel/CSV list of recorders, match keyword rules to camera names,
build the template. Pure functions - no web or database code, so it is easy to test."""

import csv
import io
import re

MAX_ROWS = 200
MAX_BYTES = 2 * 1024 * 1024

# header (lower-case, letters only) -> field
_HEADERS = {
    "name": "name",
    "nvrname": "name",
    "recordername": "name",
    "devicename": "name",
    "nvr": "name",
    "ip": "ip",
    "ipaddress": "ip",
    "nvrip": "ip",
    "address": "ip",
    "host": "ip",
    "username": "username",
    "user": "username",
    "login": "username",
    "userid": "username",
    "loginuser": "username",
    "password": "password",
    "pass": "password",
    "pwd": "password",
    "loginpassword": "password",
    "vendor": "vendor",
    "brand": "vendor",
    "make": "vendor",
    "company": "vendor",
    "port": "port",
    "rtspport": "port",
    "webport": "web_port",
    "httpport": "web_port",
    "location": "location",
    "defaultlocation": "location",
    "block": "location",
    "type": "kind",
    "kind": "kind",
    "devicetype": "kind",
}
_VENDORS = {
    "hikvision": "hikvision",
    "hik": "hikvision",
    "hikvisión": "hikvision",
    "cpplus": "cpplus",
    "cp": "cpplus",
    "cpplusnvr": "cpplus",
    "dahua": "dahua",
    "generic": "generic",
    "other": "generic",
}


def _key(s) -> str:
    return re.sub(r"[^a-z]", "", str(s or "").lower())


def _text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)  # Excel stores 12345 as 12345.0
    return str(v).strip()


def norm(s: str) -> str:
    """'N.B_AMS-Room' -> ' n b ams room ' (so keywords match whole words)."""
    return " " + re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip() + " "


def _rows_from_table(table):
    """table = list of lists (first non-empty row = header). Returns (rows, error)."""
    table = [r for r in table if any(_text(c) for c in r)]
    if not table:
        return [], "The file is empty."
    head = [_HEADERS.get(_key(c)) for c in table[0]]
    if "ip" not in head:
        return (
            [],
            "The first row must have column names. 'IP', 'Username' and 'Password' are needed (download the template).",
        )
    out = []
    for n, r in enumerate(table[1:], start=2):
        d = {"row": n}
        for f, c in zip(head, r):
            if f and f not in d:
                d[f] = _text(c)
        d.setdefault("ip", "")
        out.append(d)
    return out, ""


def parse_file(filename: str, data: bytes):
    """Returns {'rows': [...], 'rules': [...], 'error': str}. Rules come from an optional 'Rules' sheet."""
    if len(data) > MAX_BYTES:
        return {"rows": [], "rules": [], "error": "The file is too large (limit 2 MB)."}
    name = (filename or "").lower()
    rules = []
    try:
        if name.endswith((".xlsx", ".xlsm")):
            import openpyxl  # imported here so the rest of the dashboard works without it

            wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
            sheets = {s.title.lower().strip(): s for s in wb.worksheets}
            main = next(
                (sheets[k] for k in sheets if k in ("nvrs", "nvr", "recorders", "devices")), wb.worksheets[0]
            )
            rows, err = _rows_from_table([list(r) for r in main.iter_rows(values_only=True)])
            rs = next((sheets[k] for k in sheets if k in ("rules", "keywords", "keyword rules")), None)
            if rs is not None:
                for r in list(rs.iter_rows(values_only=True))[1:]:
                    kw, loc, area = (_text(r[i]) if len(r) > i else "" for i in range(3))
                    if kw and (loc or area):
                        rules.append({"keyword": kw, "location": loc, "area": area})
        elif name.endswith((".csv", ".txt")):
            try:
                text = data.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = data.decode("cp1252", errors="replace")
            rows, err = _rows_from_table(list(csv.reader(io.StringIO(text))))
        else:
            return {"rows": [], "rules": [], "error": "Please upload an Excel (.xlsx) or CSV file."}
    except ImportError:
        return {
            "rows": [],
            "rules": [],
            "error": "Excel support is not installed on the server. Run: pip install openpyxl  (or save the sheet as CSV and upload that).",
        }
    except Exception:
        return {
            "rows": [],
            "rules": [],
            "error": "Could not read that file. Save it as .xlsx or .csv and try again.",
        }
    if len(rows) > MAX_ROWS:
        return {"rows": [], "rules": [], "error": f"Too many rows (limit {MAX_ROWS} per upload)."}
    return {"rows": rows, "rules": rules, "error": err}


def clean_vendor(v: str, default: str) -> str:
    k = _key(v)
    return _VENDORS.get(k) or (default if not k else "")


def clean_kind(v: str) -> str:
    k = _key(v)
    return "camera" if k in ("camera", "cam", "ipcamera", "singlecamera") else "nvr"


def _num(v, default, lo=1, hi=65535):
    try:
        n = int(float(v))
        return n if lo <= n <= hi else None
    except (TypeError, ValueError):
        return default if not str(v or "").strip() else None


def ports(row):
    return _num(row.get("port"), 554), _num(row.get("web_port"), 80)


def match_rules(name: str, rules):
    """First (longest keyword) rule with a location -> location; first with an area -> area."""
    n = norm(name)
    loc = area = ""
    for r in sorted(rules, key=lambda r: -len(norm(r["keyword"]))):
        kn = norm(r["keyword"])
        if not kn.strip():
            continue
        kc = " " + kn.replace(" ", "") + " "  # 'O.B.' also matches 'OB_Gate'
        if kn in n or kc in n:
            loc = loc or r["location"]
            area = area or r["area"]
    return loc, area


# Used only when "guess areas" is on and no rule gave an area. Order = priority (specific words first).
GUESS_AREAS = [
    (("icu", "hdu", "nicu", "picu"), "ICU / HDU"),
    (("operation theatre", "operation theater", "ot", "minor ot", "ot complex"), "Operation Theatre"),
    (("mortuary",), "Mortuary"),
    (("emergency", "casualty", "trauma"), "Emergency"),
    (("opd", "ews"), "OPD"),
    (("ward",), "Wards"),
    (("lab", "laboratory", "pathology"), "Laboratory"),
    (("pharmacy", "medical store"), "Pharmacy"),
    (("basement",), "Basement"),
    (("parking",), "Parking"),
    (("gate",), "Gate"),
    (("entrance", "entry", "main door"), "Entrance"),
    (("corridor", "passage", "lobby", "waiting"), "Corridors & Lobby"),
    (("reception", "registration"), "Reception"),
    (("hostel", "mess", "dining", "dinnig", "dinning"), "Hostel"),
    (("data center", "data centre", "server room"), "Data Center"),
    (("it department", "it dept"), "IT Department"),
    (("library",), "Library"),
    (("canteen", "pantry", "kitchen"), "Canteen & Pantry"),
    (("classroom", "lecture hall", "class room"), "Classrooms"),
]


def guess_area(name: str) -> str:
    n = norm(name)
    for words, area in GUESS_AREAS:
        if any(norm(w) in n for w in words):
            return area
    return ""


def template_rows():
    return [
        [
            "NVR name",
            "IP",
            "Username",
            "Password",
            "Brand",
            "RTSP port",
            "Web port",
            "Default location",
            "Type",
        ],
        ["Example NVR 1", "10.0.0.11", "viewer", "change-me", "CP Plus", 554, 80, "New Block-B", "NVR"],
        ["Example NVR 2", "10.0.0.12", "viewer", "change-me", "Hikvision", 554, 80, "", "NVR"],
    ]


def template_rules():
    return [
        ["Keyword (found in camera name)", "Location", "Area (optional)"],
        ["O.B.", "Old Block-A", ""],
        ["N.B.", "New Block-B", ""],
        ["Basement", "", "Basement"],
    ]


def template_xlsx() -> bytes:
    import openpyxl
    from openpyxl.styles import Font, PatternFill

    wb = openpyxl.Workbook()
    for ws, rows, widths in (
        (wb.active, template_rows(), (24, 16, 14, 16, 12, 10, 10, 20, 8)),
        (wb.create_sheet("Rules"), template_rules(), (32, 22, 22)),
    ):
        for r in rows:
            ws.append(r)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="235347")
        for i, w in enumerate(widths):
            ws.column_dimensions[chr(65 + i)].width = w
    wb.worksheets[0].title = "NVRs"
    wb.worksheets[0].append([])
    wb.worksheets[0].append(
        [
            "Rows whose password is 'change-me' are ignored. Replace the examples with your NVRs. Only IP, Username and Password are required."
        ]
    )
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def template_csv() -> str:
    out = io.StringIO()
    w = csv.writer(out)
    for r in template_rows():
        w.writerow(r)
    return out.getvalue()
