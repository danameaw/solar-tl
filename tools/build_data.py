"""Merge steps.json (from trackers) + project meta + risks into site/data.json."""
import json, sys, re

STEPS, RISKS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ROUTES = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}
GONE = [("Waew / Mink", "Mink")]  # Waew resigned (Nov 2026)
def clean(t):
    for a, b in GONE:
        t = (t or "").replace(a, b)
    return t
d = json.load(open(STEPS))

G100_ENCOM_GULF = "P / EARN (Pillar) · Mink (GES)"
G100_ENCOM_PEA = "พี่นก (ENCOM) · พี่อุเทน (งานก่อสร้าง ENCOM) · พี่พิมนต์ (กรพ.)"

META = {
 # code: dict(company, mw, conn, to, km, img, img_ref, gulf, pea, focal)
 "AGP": dict(company="อนุรักษ์ กรีน เพาเวอร์ · ชัยนาท", mw="46", conn="C&T", km="2.4 × 2", to="สาย PEA หันคา – ตะวันแดง 1999", img="AGP", img_ref="AGP-CIV-NKET-DWG-0037", gulf=G100_ENCOM_GULF, pea=G100_ENCOM_PEA, focal="Tawee, Narissa"),
 "BWP": dict(company="บลูเวฟ เพาเวอร์ · สุพรรณบุรี", mw="73.2", conn="Direct", km="2.7", to="PEA SPB2.2 (add bay)", img="BWP", img_ref="BWP-CIV-NKET-DWG-0037", gulf=G100_ENCOM_GULF, pea=G100_ENCOM_PEA, focal="Tawee, Narissa"),
 "PSE": dict(company="ปันโซลาร์ เอ็นเนอร์จี · ราชบุรี", mw="44.6", conn="C&T", km="0.3 × 2", to="สาย PEA ราชบุรี 3 – จอมบึง", img="PSE", img_ref="PSE-CIV-NKET-LAY-0001", gulf=G100_ENCOM_GULF, pea=G100_ENCOM_PEA, focal="Tawee, Narissa"),
 "SFA": dict(company="โซลาร์ ฟอร์ ออล · ราชบุรี", mw="58", conn="Direct", km="12.9", to="สายร่วม E-F → EGAT ราชบุรี 2 (add bay)", img="SFA", img_ref="SFA-ELE-NKET-DWG-0018", gulf=G100_ENCOM_GULF, pea=G100_ENCOM_PEA, focal="Jutawut, Narissa"),
 "RUS": dict(company="เรืองสยาม · นครสวรรค์", mw="43", conn="Terminal", km="4.7 + T/S 1.4 × 2", to="Terminal Sub → สาย PEA (TBC)", img="RUS", img_ref="RUS-ELE-NKET-DWG-0018", gulf=G100_ENCOM_GULF, pea=G100_ENCOM_PEA, focal="Narissa, Panachon"),
 "DCE": dict(company="ดับเบิลคลีน เอ็นเนอร์จี · นครสวรรค์", mw="46", conn="Terminal", km="3.5 + T/S 1.4 × 2", to="Terminal Sub → สาย PEA (TBC)", gulf=G100_ENCOM_GULF, pea=G100_ENCOM_PEA, focal="Narissa"),
 "SSY": dict(company="แสงสยาม · เพชรบูรณ์", mw="55", conn="Terminal", km="24", to="Terminal Sub → C&T สาย PEA ชนแดน – หนองไผ่", img="SSY", img_ref="SSY-CIV-NKET-DWG-0037", gulf="Mink (GES)", pea="พี่น้อย (กบศ.)", focal="Narissa, Jutawut"),
 "SACE": dict(company="แสงอรุณ คลีน เอ็นเนอร์จี · เพชรบูรณ์", mw="65", conn="C&T", km="3.5 × 2", to="สาย PEA บึงสามพัน (ลานไก่) – วิเชียรบุรี", img="SACE", img_ref="SACE-ELE-GES-LAY-0037", gulf="Mink (GES)", pea="TBC", focal="Narissa, Jutawut"),
 "SRE": dict(company="ซันเรย์ รีนิวเอเบิล เอ็นเนอร์จี · พิจิตร", mw="45", conn="Direct", km="17.5", to="TBC", img="SRE", img_ref="SRE-ELE-NKET-DWG-0018", gulf="Mink (GES)", pea="พี่สุธาสิน (กบศ.)", focal="Narissa"),
 "SCP": dict(company="แสงดี คลีน เพาเวอร์ · พิจิตร", mw="34", conn="Direct", km="6.5", to="TBC", img="SCP", img_ref="SCP-ELE-NKET-DWG-0018", gulf="Mink (GES)", pea="พี่สุธาสิน (กบศ.)", focal="Narissa"),
 "CB1": dict(company="Cleantech · จอมบึง ราชบุรี", mw="48.6 (CB1+CB2)", conn="Direct", km="6.5", to="สฟ. จอมบึง (PEA) + ขยาย bay PEA · route ร่วม CB1 + CB2 (ยังไม่สรุป)", img="CB", img_ref="Route options – PEA TL Survey Report (EGCO)", note="ยังไม่สรุป route · Preferred: EGCO CASE 3 (เส้นสีฟ้า ✓) · CB1 และ CB2 ใช้ route ร่วมกัน (combined route)", focal="Jutawut, Phuridej"),
 "CB2": dict(company="Cleantech · จอมบึง ราชบุรี", mw="48.6 (CB1+CB2)", conn="Direct", km="6.5", to="สฟ. จอมบึง (PEA) + ขยาย bay PEA · route ร่วม CB1 + CB2 (ยังไม่สรุป)", img="CB", img_ref="Route options – PEA TL Survey Report (EGCO)", note="ยังไม่สรุป route · Preferred: EGCO CASE 3 (เส้นสีฟ้า ✓) · CB1 และ CB2 ใช้ route ร่วมกัน (combined route)", focal="Jutawut, Phuridej"),
 "SKR": dict(company="Cleanergy · ไทรเขียว รุ่งอิทธิ์", focal="Jutawut"),
 "SD1": dict(company="Cleanergy · สุพรรณบุรี", mw="35", conn="TBC", to="จุด tie-in ที่เป็นไปได้ (TBC)", img="SD1", img_ref="PEA TL Survey Report (EGCO, 4 Nov 2026)", focal="Jutawut"),
 "SP": dict(company="Cleanergy · กาญจนบุรี", mw="79.8", conn="Direct", km="~8", to="EGAT สถานีไฟฟ้าแรงสูงกาญจนบุรี 2 (add bay)", img="SP", img_ref="PEA TL Survey Report (EGCO, 4 Nov 2026)", focal="Jutawut"),
 "SOL-NY": dict(company="Solarist หนองยวง", focal="Phuridej, Panachon"),
 "SOL-BU": dict(company="Solarist บ้านเอื้อม", conn="Direct", km="18.3", to="สถานีไฟฟ้าห้างฉัตร (PEA) – add bay ร่วมกับนาแก้ว", img_ref="KML: 02 SOL-BU 115 kV Transmission Route Line"),
 "SOL-NK": dict(company="Solarist นาแก้ว", conn="Direct", km="43", to="สถานีไฟฟ้าห้างฉัตร (PEA) – add bay ร่วมกับบ้านเอื้อม", img_ref="KML: 01 SOL-NK 115 kV Transmission Route Line"),
 "SOL-NP": dict(company="Solarist น้ำพุ", conn="Direct", km="C-D 8.3 + สายร่วม E-F 13.1", to="EGAT สถานีไฟฟ้าแรงสูงราชบุรี 2 (add bay ร่วม) – สายร่วม E-F กับ SFA", img_ref="KML: 03 SOL-NP 115 kV Transmission Route Line", focal="Jutawut"),
 "SOL-MP": dict(company="Solarist แม่ปุ", conn="Direct", km="23.9", to="EGAT สถานีไฟฟ้าแรงสูงเถิน", img_ref="KML: 04 SOL-MP 115 kV Transmission Route Line"),
 "SOL-TF": dict(company="Solarist ทุ่งฝาย", conn="C&T", km="2.8", to="สาย PEA ลำปาง 3 – แจ้ห่ม", img_ref="KML: 06 SOL-TF 115 kV Transmission Route Line"),
}


GK_SRC = {
 "GOE9.2-KPT": ("KMZ: ตำบลเทพนคร อ.เมืองกำแพงเพชร (ผังโครงการ, ไม่มีแนวสายส่ง)", None),
 "GOE9-SNK": ("KML: Sakon Nakhon (ปี 2566)", "แนวในไฟล์ ~7 km ต่างจาก tracker 24 km – อาจเป็นแนวเดิม"),
 "GOE9-SPB": ("KML: Suphanburi (ปี 2566)", None),
 "GOE9.6-SRN": ("KML: Surin Chom Phra (ปี 2566)", "ในไฟล์มีหลายเส้น (อาจเป็นแนวทางเลือก) – ยังไม่ระบุว่าใช้แนวไหน"),
 "GOE9-UDN1": ("KML: Udon Thani Thungfon (ปี 2566)", None),
 "GOE9-UDN2": ("KML: Udon Thani Phen (ปี 2566)", None),
 "GSPG-SKA3": ("KML: Songkla Nathawi (ปี 2566)", None),
 "GSPG-SKA1": ("KML: Songkla Sadao 1 (ปี 2566)", None),
 "GSPG-SKA2": ("KML: Songkla Sadao 2 (ปี 2566)", None),
 "GOE2-NWT4": ("KML: Narathiwat Su-ngai Kolok with BESS (ปี 2566)", "แนวในไฟล์ ~17 km · ชีต not used ของ tracker ระบุ 25.2 km"),
 "GOE2-NWT1": ("KML: Narathiwat Khok Khian 1 (ปี 2566)", None),
 "GOE2-NWT2": ("KML: Narathiwat Khok Khian 2 (ปี 2566)", None),
}
for _c, (_ref, _note) in GK_SRC.items():
    META.setdefault(_c, {}).update(img=_c, img_ref=_ref, kmz=_c)
    if _note:
        META[_c]["note"] = _note
for _c in ("SOL-BU", "SOL-NK", "SOL-NP", "SOL-MP", "SOL-TF"):
    META.setdefault(_c, {})["kmz"] = _c

K66 = " (ตามไฟล์ KML ปี 2566)"
for _c, _conn, _to in [("GOE2-NWT1", "Direct", "สถานีไฟฟ้าแรงสูงนราธิวาส"), ("GOE2-NWT2", "Direct", "สถานีไฟฟ้าแรงสูงนราธิวาส"),
                       ("GOE2-NWT4", "Direct", "สถานีไฟฟ้าสุไหงโก-ลก"), ("GOE9-SNK", "C&T", "จุด Cut & Turn – ชื่อสาย TBC"),
                       ("GOE9-SPB", "Direct", "สถานีไฟฟ้าดอนเจดีย์"), ("GOE9-UDN1", "C&T", "จุด Cut & Turn – ชื่อสาย TBC"),
                       ("GOE9-UDN2", "Direct", "สถานีไฟฟ้าหนองคาย 3"), ("GOE9.6-SRN", "Direct", "สถานีไฟฟ้าแรงสูงสุรินทร์ 2"),
                       ("GSPG-SKA3", "Direct", "สถานีไฟฟ้านาทวี (PEA) – add bay"),
                       ("GSPG-SKA1", "C&T", "จุด Cut & Turn – ชื่อสาย TBC"), ("GSPG-SKA2", "C&T", "จุด Cut & Turn – ชื่อสาย TBC")]:
    META.setdefault(_c, {}).update(conn=_conn, to=_to + K66)

def conn_from_header(h):
    h = h or ""
    if re.search(r"cut\s*(and|&)\s*turn|C&T", h, re.I):
        c = "C&T"
    elif re.search(r"direct", h, re.I):
        c = "Direct"
    else:
        c = "TBC"
    km = re.search(r"TL\s*([<\d.x×\s]+)\s*km", h)
    return c, (km.group(1).strip() if km else None), ("add bay" in h.lower())

risks = json.load(open(RISKS))
for r in risks:
    if r["id"] == "R13":
        r["status"] = "Closed"
        r["mitigation"] += " → ได้ไฟล์ tracker ครบแล้ว (28 พ.ย. 69)"
risks += [
    {"id": "R14", "project": "CB1, CB2", "partner": "EGCO", "severity": "High",
     "risk": "ทางเข้าสำหรับแนวสายส่งกว้างไม่ถึง 8 ม. ต้องซื้อที่ / อุทิศเป็นทางสาธารณะ / ภาระจำยอม (รังวัด 2–6 เดือน) ชนกับคิว กรพ. สำรวจที่ควรเริ่ม Dec-26",
     "mitigation": "เลือกแนวทางที่ดิน + รังวัดวิธีพิเศษ (~2 เดือน); ให้ กรพ. survey แนวเบื้องต้นระหว่างรอเขตทาง", "owner": "Jutawut", "due": "2026-12-31", "status": "Open"},
    {"id": "R15", "project": "SD1", "partner": "EGCO", "severity": "Medium",
     "risk": "กรพ. แจ้งคิวลงสำรวจเบื้องต้นช่วงต้นปี 2570; แนวสายส่งใหม่อาจเจอปัญหาตอนลงพื้นที่จริง",
     "mitigation": "หารือ PEA เร่งงานสำรวจพื้นที่จริง; ยืนยัน route สีเหลืองกับเขต", "owner": "Jutawut", "due": "2027-01-31", "status": "Open"},
]
ALIAS = {"Solarist Nongyuang": ["SOL-NY"], "EGCO projects": ["CB1", "CB2", "SKR", "SD1", "SP"], "CB1, CB2": ["CB1", "CB2"]}

import copy as _copy
_tpl = next(p for p in d["projects"] if p["code"] == "GOE9-SPB")
if not any(p["code"] == "GOE2-NWT4" for p in d["projects"]):
    _n = _copy.deepcopy(_tpl)
    _n.update(code="GOE2-NWT4", title="GOE2-NWT4", header="โครงการ GOE2-NWT4 SB Direct TL 25.2 km (ยังไม่อยู่ในชีต weekly ของ Gunkul)")
    for _s in _n["steps"]:
        _s.update(baseline=None, plan=None, forecast=None, actual=None, status="tbc", delay=None, slip=None, note="")
        _s.pop("implied", None)
    _i = d["projects"].index(next(p for p in d["projects"] if p["code"] == "GOE2-NWT1"))
    d["projects"].insert(_i + 1, _n)
import datetime as _dt
TODAY = _dt.date.fromisoformat(d["as_of"])
SRC = "ตาม PEA TL Survey Report ของ EGCO (4 พ.ย. 69)"
CB = {9: ("2026-12-01", "PEA เริ่มสำรวจ Dec-26 " + SRC), 10: ("2027-03-31", "สำรวจ ออกแบบ เสนอราคา 4 เดือน → Mar-27 " + SRC),
      11: ("2027-03-31", SRC), 16: ("2027-07-31", "เจรจา commercial + PEA เตรียมก่อนก่อสร้าง → Jul-27 " + SRC),
      19: ("2028-09-30", "Power receiving Sep-28 " + SRC)}
OVR = {"CB1": CB, "CB2": CB, "SD1": {9: ("2027-01-31", "กรพ. แจ้งคิวลงสำรวจเบื้องต้นช่วงต้นปี 2570 " + SRC)}}
for p in d["projects"]:
    for s in p["steps"]:
        o = OVR.get(p["code"], {}).get(s["n"])
        if o and s["status"] != "done":
            s["forecast"] = o[0]
            s["note"] = (s["note"] + " · " if s["note"] else "") + o[1]
            f = _dt.date.fromisoformat(o[0])
            s["status"] = "late" if f < TODAY else ("due" if f == TODAY else "todo")
            s["delay"] = (TODAY - f).days if f < TODAY else None
        if s.get("forecast") and s.get("plan") and s["status"] != "done":
            fs = (_dt.date.fromisoformat(s["forecast"]) - _dt.date.fromisoformat(s["plan"])).days
            if fs > 0:
                s["slip"] = max(s.get("slip") or 0, fs)

out = []
for p in d["projects"]:
    m = dict(META.get(p["code"], {}))
    c, km, addbay = conn_from_header(p["header"])
    m.setdefault("conn", c if c != "TBC" else ("Direct" if addbay else "TBC"))
    m.setdefault("km", km)
    if addbay and "to" not in m:
        m["to"] = "สถานี PEA (add bay) – ชื่อสถานี TBC"
    scod = next((s["plan"] for s in p["steps"] if s["name"].strip().upper().startswith("SCOD")), None)
    ntp = next((s for s in p["steps"] if s["n"] == p["ntp_step"]), None)
    p.update({
        "company": m.get("company") or p["title"], "mw": m.get("mw"), "conn": m.get("conn") or "TBC",
        "km": m.get("km"), "to": m.get("to") or "TBC", "img": m.get("img"), "img_ref": m.get("img_ref"), "layout_note": m.get("note"), "kmz": m.get("kmz"), "geo": p["code"] if __import__("os").path.exists(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(OUT)), "geo", p["code"] + ".json")) else None,
        "gulf": m.get("gulf") or "TBC", "pea": m.get("pea") or "TBC", "focal": m.get("focal") or "TBC",
        "scod": scod, "ntp_plan": ntp["plan"] if ntp else None,
        "route": ROUTES.get(p["code"]),
        "risks": [r["id"] for r in risks if p["code"] in ALIAS.get(r["project"], [x.strip() for x in r["project"].split(",")])],
    })
    p["gulf"] = clean(p["gulf"])
    for s_ in p["steps"]:
        s_["who"] = clean(s_["who"])
    out.append(p)

json.dump({"as_of": d["as_of"], "projects": out, "risks": risks}, open(OUT, "w"), ensure_ascii=False)
print(len(out), "projects;", sum(len(p["risks"]) for p in out), "risk links")
