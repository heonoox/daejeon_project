# 주요 교차로 진입로별 차로 수 표: 지선 종점 3곳 + 시뮬레이션 막힘 상위 교차로. 이상해 보이는 것 표시
import re, json, math, collections
from pyproj import Transformer
inv = Transformer.from_crs("+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", "EPSG:4326", always_xy=True)
fw = Transformer.from_crs("EPSG:4326", "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True)
OFF = (336545.23, 3996649.38)
net = open('osm_lean_v41.net.xml').read()
JX = {m.group(1): (float(m.group(3)), float(m.group(4)), m.group(2)) for m in re.finditer(r'<junction id="([^":][^"]*)" type="([^"]+)" x="([\d.\-]+)" y="([\d.\-]+)"', net)}
E = {}
for m in re.finditer(r'<edge id="([^":][^"]*)" from="([^"]+)" to="([^"]+)"([^>]*)>(.*?)</edge>', net, re.S):
    ty = re.search(r'type="([^"]+)"', m.group(4)); ty = ty.group(1) if ty else ''
    if not ty.startswith('highway') or any(k in ty for k in ('footway', 'path', 'steps', 'pedestrian', 'cycleway', 'track', 'service')): continue
    sh = re.search(r'shape="([^"]+)"', m.group(5)).group(1).split()
    E[m.group(1)] = (m.group(2), m.group(3), ty[8:], len(re.findall(r'<lane ', m.group(5))), [tuple(map(float, p.split(','))) for p in sh])
del net
osm = re.compile(r'^-?(\d+)')
# OSM 도로 이름
W = {osm.match(e).group(1) for e in E if osm.match(e)}
NAME = {}
for m in re.finditer(r'<way id="(\d+)"[^>]*>(.*?)</way>', open('daejeon.osm.xml', encoding='utf-8').read(), re.S):
    if m.group(1) in W:
        n = re.search(r'k="name" v="([^"]+)"', m.group(2)); NAME[m.group(1)] = n.group(1) if n else ''
BS = [(f['properties']['name'], fw.transform(*f['geometry']['coordinates'])) for f in json.load(open('/home/user/daejeon_project/public/data/bus/bus_stops.geojson', encoding='utf-8'))['features']]
def ll(x, y): lo, la = inv.transform(x + OFF[0], y + OFF[1]); return la, lo
def name_near(x, y):
    X, Y = x + OFF[0], y + OFF[1]
    c = [(math.hypot(p[0] - X, p[1] - Y), n) for n, p in BS if '네거리' in n or '사거리' in n or '삼거리' in n or '교차로' in n]
    c.sort(); return c[0][1] if c and c[0][0] < 400 else ''
def compass(dx, dy):
    a = math.degrees(math.atan2(dx, dy)) % 360
    return ['북', '북동', '동', '남동', '남', '남서', '서', '북서'][int((a + 22.5) // 45) % 8]
# 교차로 고르기: 막힘 상위 + 지선 종점
tp = collections.Counter()
for l in re.findall(r"Teleporting vehicle '[^']+'; [^,]+, lane='([^']+)'", open('sim/final/try12_bk/segbk_0_micro.log', errors='ignore').read()):
    e = l.rsplit('_', 1)[0]
    if e in E: tp[E[e][1]] += 1
T = json.load(open('/home/user/daejeon_project/public/data/tram/daejeon_tram_stations.geojson'))['features']
picks = []
for f in T:
    if f['properties']['stationId'] in (238, 239, 233):
        x, y = fw.transform(*f['geometry']['coordinates']); x -= OFF[0]; y -= OFF[1]
        j = min((j for j in JX if JX[j][2] == 'traffic_light'), key=lambda j: math.hypot(JX[j][0] - x, JX[j][1] - y))
        picks.append((j, f"지선 종점 {f['properties'].get('name', '')}"))
for j, n in tp.most_common(60):
    if JX.get(j, (0, 0, ''))[2] != 'traffic_light' or any(j == p for p, _ in picks): continue
    if any(math.hypot(JX[j][0]-JX[p][0], JX[j][1]-JX[p][1]) < 150 for p, _ in picks): continue
    picks.append((j, f'막힘 {n}대')); 
    if len(picks) >= 28: break
out = ['| # | 교차로(가까운 정류장 이름) | 좌표 | 선정 이유 | 들어오는 방향: 도로 이름 **한 방향 차로 수** (종류) | 이상해 보이는 점 | 실제 (적어 주세요) |', '|---|---|---|---|---|---|---|']
for k, (j, why) in enumerate(picks, 1):
    x, y, _ = JX[j]; la, lo = ll(x, y)
    # 큰 교차로는 노드 여러 개로 나뉘어 있어, 70m 안 노드 묶음으로 들어오는 도로를 모음
    C = {n for n, (a, b, _) in JX.items() if math.hypot(a - x, b - y) < 70}
    ins = [(e, v) for e, v in E.items() if v[1] in C and v[0] not in C]
    parts = []; flags = []
    for e, (f, t, ty, n, P) in sorted(ins, key=lambda z: compass(z[1][4][-2][0] - x if len(z[1][4]) > 1 else 0, z[1][4][-2][1] - y if len(z[1][4]) > 1 else 0)):
        px, py = P[0] if len(P) < 2 else P[-2]
        d = compass(px - x, py - y); nm = NAME.get(osm.match(e).group(1), '') if osm.match(e) else ''
        kind = {'residential': '골목', 'living_street': '골목', 'unclassified': '골목', 'primary': '큰길', 'trunk': '큰길', 'secondary': '큰길', 'tertiary': '중간길', 'busway': '버스전용'}.get(ty, '연결로' if ty.endswith('_link') else ty)
        parts.append(f"{d}: {nm or '이름없음'} **{n}** ({kind})")
        if ty.startswith(('primary', 'secondary', 'trunk')) and not ty.endswith('_link') and n <= 2: flags.append(f'{d} 큰길인데 {n}차로')
        if ty.endswith('_link') and n >= 3: flags.append(f'{d} 연결로 {n}차로')
    out.append(f"| {k} | {name_near(x, y) or '-'} | {la:.5f}, {lo:.5f} | {why} | {'<br>'.join(parts)} | {'<br>'.join(flags) or ''} |  |")
open('교차로_차로수_확인표_rows.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(out[:6])); print(len(picks), '곳, 표시', sum(1 for r in out[2:] if '큰길인데' in r or '연결로 ' in r.split('|')[6]))
