"""Extract plant outline polygons + T/L route lines from a KML/KMZ into a small GeoJSON for the satellite map.
Usage: python3 -I kml2geo.py in.kml|in.kmz out.json"""
import sys, zipfile, json, math, xml.etree.ElementTree as ET
src, out = sys.argv[1], sys.argv[2]
if src.lower().endswith('.kmz'):
    z = zipfile.ZipFile(src); data = z.read([n for n in z.namelist() if n.endswith('.kml')][0])
else:
    data = open(src, 'rb').read()
root = ET.fromstring(data); tag = lambda e: e.tag.split('}')[-1]
def coords(c): return [[round(float(a), 6), round(float(b), 6)] for a, b, *_ in (t.split(',') for t in c.text.split())]
polys, lines, points = [], [], []
for pm in root.iter():
    if tag(pm) != 'Placemark': continue
    name = next((c.text for c in pm if tag(c) == 'name'), '') or ''
    for g in pm.iter():
        t = tag(g)
        c = next((x for x in g.iter() if tag(x) == 'coordinates'), None) if t in ('Polygon', 'LineString', 'Point') else None
        if c is None: continue
        if t == 'Polygon':
            ob = next((x for x in g.iter() if tag(x) == 'outerBoundaryIs'), None)
            c = next((x for x in (ob if ob is not None else g).iter() if tag(x) == 'coordinates'), c)
            polys.append((name, coords(c)))
        elif t == 'LineString': lines.append((name, coords(c)))
        else: points.append((name, coords(c)[0]))
pp = [p for _, s in polys for p in s]
if pp:
    x0, x1 = min(p[0] for p in pp), max(p[0] for p in pp); y0, y1 = min(p[1] for p in pp), max(p[1] for p in pp)
    mx, my = (x1 - x0) * .03 + 1e-4, (y1 - y0) * .03 + 1e-4
    inside = lambda p: x0 - mx <= p[0] <= x1 + mx and y0 - my <= p[1] <= y1 + my
else:
    inside = lambda p: False
def area(s):
    return abs(sum(s[i][0] * s[i-1][1] - s[i-1][0] * s[i][1] for i in range(len(s)))) / 2
# keep only the larger polygons (plant blocks), drop tiny equipment pads
big = sorted(polys, key=lambda q: -area(q[1]))
amax = area(big[0][1]) if big else 0
feats = [{'type': 'Feature', 'properties': {'kind': 'plant', 'name': n}, 'geometry': {'type': 'Polygon', 'coordinates': [s]}}
         for n, s in big if area(s) > amax * 0.02][:60]
def length_m(s):
    k = math.cos(math.radians(s[0][1]))
    return sum(math.hypot((s[i+1][0]-s[i][0]) * 111320 * k, (s[i+1][1]-s[i][1]) * 110540) for i in range(len(s)-1))
for n, s in lines:
    if len(s) > 1 and sum(not inside(p) for p in s) > len(s) * 0.5 and length_m(s) > 400:
        feats.append({'type': 'Feature', 'properties': {'kind': 'tl', 'name': n}, 'geometry': {'type': 'LineString', 'coordinates': s}})
for n, p in points:
    if n.strip() and not inside(p) and not __import__('re').search(r'mins by car|^\s*[\d.]+\s*km\s*$', n, __import__('re').I):
        feats.append({'type': 'Feature', 'properties': {'kind': 'ss' if 'สถานี' in n or 'substation' in n.lower() else ('ct' if 'cut' in n.lower() else 'pt'), 'name': n}, 'geometry': {'type': 'Point', 'coordinates': p}})
if pp and not any(f['properties']['kind'] == 'tl' for f in feats):
    pass
json.dump({'type': 'FeatureCollection', 'features': feats}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(out, len(feats), 'features')
