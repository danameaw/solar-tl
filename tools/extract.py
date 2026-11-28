"""Extract T/L step plans from the four partner trackers into data.json.

Usage: python3 -I extract.py <raw_dir> <out_json> [today YYYY-MM-DD]
"""
import sys, json, re, datetime as dt
import openpyxl
from openpyxl.utils import column_index_from_string as ci

RAW = sys.argv[1]
OUT = sys.argv[2]
TODAY = dt.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else dt.date.today()

def cell(ws, col, row):
    return ws.cell(row=row, column=ci(col)).value

def as_date(v):
    if isinstance(v, dt.datetime):
        v = v.date()
    if isinstance(v, dt.date):
        return v if v.year >= 2000 else None
    if isinstance(v, str):
        s = v.strip()
        for f in ("%d/%b/%y", "%d-%b-%y", "%d/%b/%Y", "%Y-%m-%d"):
            try:
                return dt.datetime.strptime(s, f).date()
            except ValueError:
                pass
    return None

def as_text(v):
    if v is None:
        return ""
    return re.sub(r"\s+", " ", str(v)).strip()

def flag(v):
    t = as_text(v).lower()
    if t in ("done",):
        return "done"
    if t in ("n/a", "na"):
        return "na"
    if "process" in t:
        return "wip"
    return None

WHO_PAT = [("PEA กสผ", "PEA กสผ."), ("PEA กรพ", "PEA กรพ."), ("PEA กบศ", "PEA กบศ."), ("กรพ", "PEA กรพ."),
           ("ENCOM", "ENCOM"), ("บริษัทฯ", "บริษัทฯ"), ("PEA", "PEA")]

def who_from(desc):
    for k, v in WHO_PAT:
        if desc.startswith(k) or desc.startswith("บริษัทฯ และ PEA") and v == "บริษัทฯ":
            return "บริษัทฯ + PEA" if desc.startswith("บริษัทฯ และ PEA") else v
    if "Kick Off" in desc:
        return "PEA + Gulf + EPC"
    if "Preparation" in desc:
        return "EPC"
    if any(x in desc for x in ("AC withstand", "Back Feed")):
        return "PEA + EPC"
    if "Sync" in desc:
        return "บริษัทฯ"
    return ""

def read_steps(ws, rows, step_col, desc_cols, days_col, gulf_col=None, pea_col=None):
    out = []
    for r in rows:
        n = cell(ws, step_col, r)
        try:
            n = int(str(n).strip())
        except (TypeError, ValueError):
            continue
        desc = " · ".join(t for t in (as_text(cell(ws, c, r)) for c in desc_cols) if t)
        if not desc:
            continue
        days = as_text(cell(ws, days_col, r)) if days_col else ""
        gulf = as_text(cell(ws, gulf_col, r)) if gulf_col else ""
        pea = as_text(cell(ws, pea_col, r)).lstrip("- ").strip() if pea_col else ""
        out.append({"row": r, "n": n, "name": desc, "days": days, "gulf": gulf, "pea": pea})
    return out

def project_steps(ws, steps, cols):
    res = []
    for s in steps:
        r = s["row"]
        raw = {k: cell(ws, c, r) for k, c in cols.items() if c}
        base = as_date(raw.get("baseline"))
        p1, p2 = as_date(raw.get("plan")), as_date(raw.get("alt"))
        plan = max(p1, p2) if (p1 and p2) else (p1 or p2)
        if p1 and p2 and p1 != p2:
            base = base or min(p1, p2)
        act_raw = raw.get("actual")
        act = as_date(act_raw)
        f = flag(act_raw)
        pf = flag(raw.get("plan")) or flag(raw.get("baseline")) or flag(raw.get("alt"))
        note = as_text(raw.get("note"))
        if note.startswith("#"):
            note = ""
        # status
        forecast = None
        if act and act > TODAY:
            forecast, act = act, None
        if f == "done" or act:
            status = "done"
        elif f == "na" or pf == "na":
            status = "na"
        elif f == "wip":
            status = "wip"
        elif plan is None and not forecast:
            status = "tbc"
        else:
            due = forecast or plan
            status = "late" if due and due < TODAY else ("due" if due == TODAY else "todo")
        delay = None
        if status == "done" and act and plan:
            delay = (act - plan).days
        elif status in ("late",):
            delay = (TODAY - (forecast or plan)).days
        elif status == "wip" and plan and plan < TODAY:
            delay = (TODAY - plan).days
        slip = (plan - base).days if (plan and base and plan != base) else None
        res.append({
            "n": s["n"], "name": s["name"], "days": s["days"],
            "who": s["gulf"] and ("Gulf: " + s["gulf"]) or who_from(s["name"]),
            "pea": s["pea"],
            "baseline": base.isoformat() if base else None,
            "plan": plan.isoformat() if plan else None,
            "forecast": forecast.isoformat() if forecast else None,
            "actual": act.isoformat() if act else ("DONE" if f == "done" else None),
            "status": status, "delay": delay, "slip": slip, "note": note,
        })
    last_done = max((i for i, x in enumerate(res) if x["status"] == "done"), default=-1)
    for x in (res[:last_done] if last_done > 0 else []):
        if x["status"] in ("late", "todo", "tbc", "due", "wip"):
            x["status"] = "done"; x["implied"] = True; x["delay"] = None
    return res

def kickoff_n(steps):
    for s in steps:
        if "kick off" in s["name"].lower():
            return s["n"]
    return None

projects = []

def add(partner, code, title, header, track, ws, steps, cols, extra=None):
    st = project_steps(ws, steps, cols)
    p = {"partner": partner, "code": code, "title": title, "header": as_text(header), "track": track,
         "ntp_step": kickoff_n(steps), "steps": st}
    if extra:
        p.update(extra)
    projects.append(p)

# ---------- G100 (ENCOM + กบศ.) ----------
wb = openpyxl.load_workbook(f"{RAW}/g100.xlsx", data_only=True)
ws = wb["(ENCOM) Transmission Line"]
steps = read_steps(ws, range(6, 30), "B", ["C"], "H", "F", "G")
for code, h, c in [("AGP", "I1", ("I", "J", "K", "L")), ("BWP", "M1", (None, "M", "N", "O")), ("PSE", "P1", (None, "P", "Q", "R")),
                   ("SFA", "S1", (None, "S", "T", "U")), ("RUS", "V1", (None, "V", "W", "X")), ("DCE", "Y1", (None, "Y", "Z", "AA"))]:
    add("G100", code, code, ws[h].value, "ENCOM", ws, steps, {"baseline": c[0], "plan": c[1], "actual": c[2], "note": c[3]})
ws = wb["(กบศ.) Transmission Line"]
steps = read_steps(ws, range(7, 27), "B", ["C"], "G", "E", "F")
for code, h, c in [("SSY", "H2", ("I", "H", "J", "K")), ("SACE", "L2", (None, "L", "M", "N")),
                   ("SRE", "O2", (None, "O", "P", "Q")), ("SCP", "R2", (None, "R", "S", "T"))]:
    add("G100", code, code, ws[h].value, "PEA กบศ.", ws, steps, {"baseline": c[0], "plan": c[1], "actual": c[2], "note": c[3]})

# ---------- Gunkul ----------
wb = openpyxl.load_workbook(f"{RAW}/gunkul.xlsx", data_only=True)
ws = wb.worksheets[0]
steps = read_steps(ws, range(6, 28), "A", ["B"], "C")
for col in ["D", "F", "H", "J", "L", "N", "P", "R", "T", "V", "X"]:
    h = as_text(cell(ws, col, 3))
    m = re.search(r"โครงการ\s*(\S+)", h)
    code = m.group(1) if m else h
    nxt = openpyxl.utils.get_column_letter(ci(col) + 1)
    add("Gunkul", code, code, h, "PEA กบศ.", ws, steps, {"plan": col, "actual": nxt})

# ---------- Ratch (RPE) ----------
NAME_TH = {"บ้านเอื้อม": ("SOL-BU", "Solarist บ้านเอื้อม"), "หนองยวง": ("SOL-NY", "Solarist หนองยวง"), "แม่ปุ": ("SOL-MP", "Solarist แม่ปุ"),
           "น้ำพุ": ("SOL-NP", "Solarist น้ำพุ"), "นาแก้ว": ("SOL-NK", "Solarist นาแก้ว"), "ทุ่งฝาย": ("SOL-TF", "Solarist ทุ่งฝาย")}
wb = openpyxl.load_workbook(f"{RAW}/ratch.xlsx", data_only=True)
ws = wb.worksheets[0]
steps = read_steps(ws, range(3, 26), "A", ["B"], "C")
for col, cols in [("D", ("D", "E", "F")), ("G", ("G", "H", "I")), ("J", ("J", "K", "L")), ("M", ("M", "N", "O")), ("P", ("P", "Q", "R")), ("S", ("S", None, "T"))]:
    h = as_text(cell(ws, col, 1))
    code, title = next(((v[0], v[1]) for k, v in NAME_TH.items() if k in h), (h, h))
    add("Ratch", code, title, h, "PEA กบศ.", ws, steps, {"plan": cols[0], "alt": cols[1], "actual": cols[2]})

# ---------- EGCO ----------
wb = openpyxl.load_workbook(f"{RAW}/egco.xlsx", data_only=True)
ws = wb.worksheets[0]
steps = read_steps(ws, range(3, 26), "A", ["B"], "C")
for code, title, col, cols in [("CB1", "Cleantech จอมบึง 1", "D", ("D", "E", "F")), ("CB2", "Cleantech จอมบึง 2", "G", ("G", "H", "I")),
                               ("SKR", "Cleanergy ไทรเขียว รุ่งอิทธิ์", "J", ("J", None, None)), ("SD1", "Cleanergy ไทรเดี่ยว 1", "K", ("K", "L", "M")),
                               ("SP", "Cleanergy ไทรพลอย", "N", ("N", "O", "P"))]:
    add("EGCO", code, title, cell(ws, col, 1), "PEA กบศ.", ws, steps, {"plan": cols[0], "alt": cols[1], "actual": cols[2]})

json.dump({"as_of": TODAY.isoformat(), "projects": projects}, open(OUT, "w"), ensure_ascii=False, indent=1)
print(len(projects), "projects")
for p in projects:
    c = {}
    for s in p["steps"]:
        c[s["status"]] = c.get(s["status"], 0) + 1
    print(p["partner"], p["code"], p["track"], "ntp", p["ntp_step"], c)
