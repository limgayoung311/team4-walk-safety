r"""한장요약용 지도 SVG(정부 지정 취약 분야 수)를 site\data\data.js 로부터 만든다.

실행: 저장소 폴더에서  py -3 analysis\make_onepage_map.py   (한장요약 폴더가 있어야 함)
출력: 한장요약\map.svg, 그리고 분야 수별 지역 수를 화면에 출력
"""
import json
import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
js = open(os.path.join(ROOT, 'site', 'data', 'data.js'), encoding='utf-8').read()
data = json.loads(re.search(r'window\.SITE_DATA=(.*?);\n', js).group(1))['regions']
geo = json.loads(re.search(r'window\.SGG=(.*?);\n', js).group(1))

COLORS = ['#dde3ea', '#86b6ef', '#3987e5', '#184f95']   # 사이트와 같은 색
W, H = 300, 360
lon0, lon1, lat0, lat1 = 125.0, 130.95, 33.1, 38.65
kx = math.cos(math.radians(36))
s = min(W / ((lon1 - lon0) * kx), H / (lat1 - lat0))


def P(x, y):
    return (x - lon0) * kx * s, (lat1 - y) * s


count = {0: 0, 1: 0, 2: 0, 3: 0}
paths = []
for ft in geo['features']:
    r = data[ft['properties']['code']]
    n = sum(r['official'].values())
    count[n] += 1
    g = ft['geometry']
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    d = ''
    for poly in polys:
        for ring in poly:
            pts = [P(*q) for q in ring]
            if len(pts) >= 3:
                d += 'M' + 'L'.join(f'{a:.1f},{b:.1f}' for a, b in pts) + 'Z'
    paths.append(f'<path d="{d}" fill="{COLORS[n]}"/>')

svg = (f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">'
       '<g stroke="#ffffff" stroke-width="0.35" stroke-linejoin="round">' + ''.join(paths) + '</g></svg>')
open(os.path.join(ROOT, '한장요약', 'map.svg'), 'w', encoding='utf-8').write(svg)
print(count)
