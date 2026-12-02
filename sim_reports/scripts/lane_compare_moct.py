# 시뮬레이션 도로(v41) 차로 수 vs 국가표준 노드링크(MOCT) 차로 수 자동 비교
import re, json, math, collections, pickle
from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree
fw = Transformer.from_crs("EPSG:4326", "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True)
OFF = (336545.23, 3996649.38)
def hd(a, b): return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360
# 표준 링크 (방향 있음, LANES = 한 방향)
ML = []
for f in json.load(open('/home/user/daejeon_project/public/data/nodelink/daejeon_link.geojson'))['features']:
    p = f['properties']
    for part in f['geometry']['coordinates']:
        P = [tuple(a - o for a, o in zip(fw.transform(*c), OFF)) for c in part]
        if len(P) >= 2: ML.append((LineString(P), p['LANES'], p['ROAD_NAME'], p['ROAD_RANK'], p['LINK_ID']))
tree = STRtree([m[0] for m in ML])
net = open('osm_lean_v41.net.xml').read()
out = []
for m in re.finditer(r'<edge id="([^":][^"]*)" from="([^"]+)" to="([^"]+)"([^>]*)>(.*?)</edge>', net, re.S):
    ty = re.search(r'type="([^"]+)"', m.group(4)); ty = ty.group(1) if ty else ''
    if not ty.startswith('highway') or any(k in ty for k in ('footway', 'path', 'steps', 'pedestrian', 'cycleway', 'track', 'busway', 'service')): continue
    lanes = re.findall(r'<lane [^>]*>', m.group(5))
    # 'disallow=' 안에 'allow='가 들어 있어서 앞에 공백을 붙여 구분
    car = [l for l in lanes if not re.search(r'\sallow="(?![^"]*passenger)', l) and not re.search(r'\sdisallow="[^"]*passenger', l)]
    if not car: continue
    sh = re.search(r'shape="([^"]+)"', lanes[len(lanes) // 2]).group(1).split()
    P = [tuple(map(float, p.split(','))) for p in sh]
    L = LineString(P)
    if L.length < 15: continue
    mid = L.interpolate(0.5, normalized=True); a = L.interpolate(max(0, L.length / 2 - 5)); b = L.interpolate(min(L.length, L.length / 2 + 5))
    h = hd((a.x, a.y), (b.x, b.y))
    best = None
    for i in tree.query(mid.buffer(25)):
        g = ML[i][0]; d = g.distance(mid)
        if d > 25: continue
        t = g.project(mid); q1 = g.interpolate(max(0, t - 5)); q2 = g.interpolate(min(g.length, t + 5))
        dh = abs((hd((q1.x, q1.y), (q2.x, q2.y)) - h + 180) % 360 - 180)
        if dh > 35: continue
        if best is None or d < best[0]: best = (d, i)
    mx, my = mid.x, mid.y
    out.append(dict(e=m.group(1), ty=ty[8:], sim=len(car), len=round(L.length), x=mx, y=my,
                    moct=ML[best[1]][1] if best else None, name=ML[best[1]][2] if best else '', rank=ML[best[1]][3] if best else '', d=round(best[0], 1) if best else None))
pickle.dump(out, open('lanecheck/compare.pkl', 'wb'))
m = [o for o in out if o['moct']]
print('비교한 시뮬 도로', len(out), '| 표준 링크와 짝지은 것', len(m))
c = collections.Counter()
for o in m:
    d = o['sim'] - o['moct']; c['같음' if d == 0 else ('시뮬이 1 적음' if d == -1 else ('시뮬이 2 이상 적음' if d <= -2 else ('시뮬이 1 많음' if d == 1 else '시뮬이 2 이상 많음')))] += o['len']
for k, v in c.most_common(): print(f'  {k}: {v/1000:.0f} km')
