# 연구 지역 주요 교차로(큰길끼리 만나는 신호 교차로) 방향별 차로 수: 시뮬레이션 v42 vs 국가표준
import re, json, math, collections, pickle
from pyproj import Transformer
from shapely.geometry import shape, Point
inv = Transformer.from_crs("+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", "EPSG:4326", always_xy=True)
fw = Transformer.from_crs("EPSG:4326", "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True)
OFF = (336545.23, 3996649.38)
net = open('osm_lean_v42.net.xml').read()
JX = {m.group(1): (float(m.group(3)), float(m.group(4)), m.group(2)) for m in re.finditer(r'<junction id="([^":][^"]*)" type="([^"]+)" x="([\d.\-]+)" y="([\d.\-]+)"', net)}
E = {}
for m in re.finditer(r'<edge id="([^":][^"]*)" from="([^"]+)" to="([^"]+)"([^>]*)>(.*?)</edge>', net, re.S):
    ty = re.search(r'type="([^"]+)"', m.group(4)); ty = ty.group(1)[8:] if ty else ''
    if ty not in ('motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street') and not ty.endswith('_link'): continue
    sh = re.search(r'shape="([^"]+)"', m.group(5)).group(1).split()
    E[m.group(1)] = (m.group(2), m.group(3), ty, len(re.findall(r'<lane ', m.group(5))), [tuple(map(float, p.split(','))) for p in sh])
del net
cmp = {r['e']: r for r in pickle.load(open('lanecheck/compare.pkl', 'rb'))}
W = {re.match(r'-?(\d+)', e).group(1) for e in E if re.match(r'-?(\d+)', e)}
NAME = {}
for m in re.finditer(r'<way id="(\d+)"[^>]*>(.*?)</way>', open('daejeon.osm.xml', encoding='utf-8').read(), re.S):
    if m.group(1) in W:
        n = re.search(r'k="name" v="([^"]+)"', m.group(2)); NAME[m.group(1)] = n.group(1) if n else ''
def nm(e):
    w = re.match(r'-?(\d+)', e); return (NAME.get(w.group(1), '') if w else '') or (cmp.get(e, {}).get('name') or '')
DF = json.load(open('/home/user/daejeon_project/public/data/population/daejeon_elderly_dong_gu.json'))['dong']['features']
tgt = [shape(f['geometry']).buffer(0.005) for f in DF if f['properties']['dong'] in ('내동', '산성동', '진잠동')]
T = json.load(open('/home/user/daejeon_project/public/data/tram/daejeon_tram_stations.geojson'))['features']
term = [fw.transform(*f['geometry']['coordinates']) for f in T if f['properties']['stationId'] in (238, 239, 233)]
BS = [(f['properties']['name'], fw.transform(*f['geometry']['coordinates'])) for f in json.load(open('/home/user/daejeon_project/public/data/bus/bus_stops.geojson', encoding='utf-8'))['features']]
def study(x, y):
    X, Y = x + OFF[0], y + OFF[1]; lo, la = inv.transform(X, Y)
    return any(g.contains(Point(lo, la)) for g in tgt) or any(math.hypot(X - a, Y - b) < 1000 for a, b in term)
def comp(dx, dy): return ['북', '북동', '동', '남동', '남', '남서', '서', '북서'][int((math.degrees(math.atan2(dx, dy)) % 360 + 22.5) // 45) % 8]
MAJOR = ('motorway', 'trunk', 'primary', 'secondary')
used = set(); res = []
for j, (x, y, t) in JX.items():
    if t != 'traffic_light' or j in used or not study(x, y): continue
    C = {n for n, (a, b, _) in JX.items() if abs(a - x) < 80 and abs(b - y) < 80 and math.hypot(a - x, b - y) < 80}
    used |= C
    cx = sum(JX[n][0] for n in C) / len(C); cy = sum(JX[n][1] for n in C) / len(C)
    ins = [(e, v) for e, v in E.items() if v[1] in C and v[0] not in C]
    big = {nm(e) for e, v in ins if v[2] in MAJOR and nm(e)}
    # 2차로 이상(시뮬 또는 표준)인 길이 3방향 이상에서 들어오는 교차로만 (골목으로 분류된 큰길도 잡히도록 표준 차로 수도 봄)
    wide = {comp((v[4][-2] if len(v[4]) > 1 else v[4][0])[0] - cx, (v[4][-2] if len(v[4]) > 1 else v[4][0])[1] - cy) for e, v in ins
            if not v[2].endswith('_link') and max(v[3], cmp.get(e, {}).get('moct') or 0) >= 2}
    if len(wide) < 3: continue
    app = collections.defaultdict(list)
    for e, (f, t2, ty, n, P) in ins:
        px, py = P[-2] if len(P) > 1 else P[0]
        app[comp(px - cx, py - cy)].append((nm(e) or '이름없음', n, cmp.get(e, {}).get('moct'), ty))
    X, Y = cx + OFF[0], cy + OFF[1]; lo, la = inv.transform(X, Y)
    near = sorted((math.hypot(p[0] - X, p[1] - Y), n) for n, p in BS if any(k in n for k in ('네거리', '사거리', '삼거리', '교차로', '오거리')))
    res.append(dict(name=near[0][1] if near and near[0][0] < 350 else '', la=la, lo=lo, app=dict(app), big=sorted(big)))
# 큰길 많은 순
res.sort(key=lambda r: (-len(r['big']), r['la']))
pickle.dump(res, open('lanecheck/major_int.pkl', 'wb'))
print(len(res), '곳')
for r in res: print(r['name'] or '-', f"{r['la']:.5f},{r['lo']:.5f}", r['big'])
