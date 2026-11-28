"""Render a KML/KMZ file (plant layout + T/L path) to a PNG/JPG 'capture'. Usage: python3 -I kml2png.py in.kml|in.kmz out.jpg"""
import sys, zipfile, math, xml.etree.ElementTree as ET
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
data = zipfile.ZipFile(src).read([n for n in zipfile.ZipFile(src).namelist() if n.endswith('.kml')][0]) if src.lower().endswith('.kmz') else open(src, 'rb').read()
root = ET.fromstring(data)
tag = lambda e: e.tag.split('}')[-1]
def coords(e):
    return [tuple(map(float, t.split(',')[:2])) for t in (e.text or '').split() if t.count(',') >= 1]
polys, lines, pts = [], [], []
for pm in root.iter():
    if tag(pm) != 'Placemark':
        continue
    for g in pm.iter():
        t = tag(g)
        if t == 'Polygon':
            ob = next((c for c in g.iter() if tag(c) == 'outerBoundaryIs'), None)
            c = next((x for x in (ob if ob is not None else g).iter() if tag(x) == 'coordinates'), None)
            if c is not None: polys.append(coords(c))
        elif t == 'LineString':
            c = next((x for x in g.iter() if tag(x) == 'coordinates'), None)
            if c is not None: lines.append(coords(c))
        elif t == 'Point':
            c = next((x for x in g.iter() if tag(x) == 'coordinates'), None)
            if c is not None: pts += coords(c)
# plant extent from polygons; a line is a T/L route when most of it lies outside the plant
def bbox(ps):
    return (min(p[0] for p in ps), max(p[0] for p in ps), min(p[1] for p in ps), max(p[1] for p in ps))
pp = [p for s in polys for p in s]
if pp:
    bx = bbox(pp); mx = (bx[1]-bx[0]) * 0.03 + 1e-4; my = (bx[3]-bx[2]) * 0.03 + 1e-4
    inside = lambda p: bx[0]-mx <= p[0] <= bx[1]+mx and bx[2]-my <= p[1] <= bx[3]+my
else:
    inside = lambda p: False
route_lines = [s for s in lines if len(s) > 1 and sum(not inside(p) for p in s) > len(s) * 0.5]
allp = pp + [p for s in route_lines for p in s] or [p for s in lines for p in s] + pts
lat0 = sum(p[1] for p in allp) / len(allp); kx = math.cos(math.radians(lat0))
X = lambda p: p[0] * kx
x0, x1 = min(X(p) for p in allp), max(X(p) for p in allp)
y0, y1 = min(p[1] for p in allp), max(p[1] for p in allp)
W, H, pad = 1600, 1000, 50
sc = min((W - 2 * pad) / max(x1 - x0, 1e-6), (H - 2 * pad) / max(y1 - y0, 1e-6))
ox, oy = (W - (x1 - x0) * sc) / 2, (H - (y1 - y0) * sc) / 2
P = lambda p: ((X(p) - x0) * sc + ox, H - ((p[1] - y0) * sc + oy))
def length_m(s):
    return sum(math.hypot((s[i+1][0]-s[i][0]) * 111320 * kx, (s[i+1][1]-s[i][1]) * 110540) for i in range(len(s)-1))
img = Image.new('RGB', (W, H), (20, 20, 23)); d = ImageDraw.Draw(img, 'RGBA')
for s in polys:
    if len(s) > 2: d.polygon([P(p) for p in s], fill=(96, 165, 250, 40), outline=(96, 165, 250, 160))
routes = route_lines
for s in lines:
    if len(s) < 2 or s in routes: continue
    d.line([P(p) for p in s], fill=(134, 239, 172, 110), width=1)
for s in routes:
    d.line([P(p) for p in s], fill=(245, 165, 36, 255), width=5, joint='curve')
# scale bar (km) bottom-left
km_per_px = 1 / sc * 111.32
want = W * 0.18 * km_per_px
bar = max([b for b in (0.1, 0.2, 0.5, 1, 2, 5, 10) if b <= want] or [0.1])
L = bar / km_per_px
d.rectangle([pad, H - 30, pad + L, H - 24], fill=(236, 236, 236))
d.text((pad + L + 8, H - 34), f"{bar:g} km", fill=(200, 200, 200))
d.text((W - 40, 20), "N", fill=(200, 200, 200))
img.save(out, quality=82)
print(out, len(polys), 'polys', len(lines), 'lines', len(routes), 'routes')
