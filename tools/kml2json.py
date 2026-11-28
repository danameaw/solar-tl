"""Convert route KML files into routes.json used by build_data.py. Usage: python3 -I kml2json.py <kml_dir> <out.json>"""
import sys, glob, re, json, os, xml.etree.ElementTree as ET
K = '{http://www.opengis.net/kml/2.2}'
out = {}
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.kml'))):
    m = re.search(r'(SOL-[A-Z]+)', os.path.basename(f))
    if not m:
        continue
    lines, points = [], []
    for pm in ET.parse(f).getroot().iter(K + 'Placemark'):
        name = (pm.findtext(K + 'name') or '').strip()
        co = pm.find('.//' + K + 'coordinates')
        if co is None:
            continue
        pts = [[round(float(a), 5), round(float(b), 5)] for a, b, *_ in (c.split(',') for c in co.text.split())]
        if pm.find('.//' + K + 'LineString') is not None:
            lines.append({'name': name, 'kind': 'exist' if 'existing' in name.lower() else 'tl', 'pts': pts})
        else:
            kind = 'ct' if 'cut' in name.lower() else ('ss' if 'สถานี' in name else 'plant')
            points.append({'name': name, 'kind': kind, 'lon': pts[0][0], 'lat': pts[0][1]})
    out[m.group(1)] = {'lines': lines, 'points': points, 'src': os.path.basename(f)}
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False)
print({k: (len(v['lines']), len(v['points'])) for k, v in out.items()})
