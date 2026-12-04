# 승객 파일에 노약자(65세 이상) 표시 + 노약자 걷는 속도 + 대상 3개 동(내동·산성동·진잠동) 노약자는 집에서 첫 정류장까지 걷기
#  노약자 확률: 지하철 첫 승차 = 역·시간대별 실제 노인 승차 비율, 버스·트램 = 첫 정류장이 있는 동의 노인 인구 비율 x 시간대 계수
#   시간대 계수 = (대전 지하철 그 시간 노인 승차 비율 ÷ 하루 노인 승차 비율 17.2%), 버스·트램 노약자 총수가 동 비율만 쓸 때와 같도록 맞춤(12/4 v4)
#   (v3까지는 버스·트램에 시간대 구분이 없어 노인이 출퇴근 시간에 너무 많고 낮에 적었음)
# 사용: python3 elderly.py <입력 승객.rou.xml(.gz), 노약자 표시 전> <출력 승객.rou.xml>
#  집 위치: 그 동 집계구(OA)를 노인 인구로 가중해 뽑고, 그 안의 무작위 점에서 가장 가까운(첫 정류장과 걸어서 이어진) 보행 도로
import re, json, math, random, collections, sys, gzip
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
from pyproj import Transformer
SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
D = '/home/user/daejeon_project/public/data'
TARGET = ('내동', '산성동', '진잠동')
WALK = 0.7  # 노약자 보행속도 m/s (일반 기본 1.39), 12/4 0.9->0.7
rng = random.Random(65)
inv = Transformer.from_crs("+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", "EPSG:4326", always_xy=True)
fw = Transformer.from_crs("EPSG:4326", "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True)
OX, OY = 336545.23, 3996649.38
# 정류장 위치
stops = {}
for f in (SB + '/bus_stops.add.xml', SB + '/rail_stops.add.xml'):
    t = open(f, encoding='utf-8').read()
    for m in re.finditer(r'<(?:busStop|trainStop) id="([^"]+)"[^>]*lane="([^"]+)" startPos="([^"]+)" endPos="([^"]+)"', t):
        stops[m.group(1)] = (m.group(2), (float(m.group(3)) + float(m.group(4))) / 2)
net = open(SB + '/osm_lean_v45.net.xml').read()
need = {l for l, _ in stops.values()}
LS = {m.group(1): [tuple(map(float, q.split(','))) for q in m.group(2).split()] for m in re.finditer(r'<lane id="([^"]+)"[^>]*shape="([^"]+)"', net) if m.group(1) in need}
def at(P, d):
    for a, b in zip(P, P[1:]):
        l = math.dist(a, b)
        if d <= l: return (a[0] + (b[0] - a[0]) * d / (l or 1), a[1] + (b[1] - a[1]) * d / (l or 1))
        d -= l
    return P[-1]
XY = {s: at(LS[l], p) for s, (l, p) in stops.items() if l in LS}
# 동 경계
DF = json.load(open(D + '/population/daejeon_elderly_dong_gu.json'))['dong']['features']
DP = [shape(f['geometry']) for f in DF]; tree = STRtree(DP)
def dong_of(x, y):
    lon, lat = inv.transform(x + OX, y + OY); pt = Point(lon, lat)
    for i in tree.query(pt):
        if DP[i].contains(pt): return DF[i]['properties']
    return None
CITY = sum(f['properties']['e'] for f in DF) / sum(f['properties']['t'] for f in DF)
SD = {s: dong_of(*xy) for s, xy in XY.items()}
# 지하철 역·시간대별 노인 승차 비율
SA = json.load(open(D + '/subway/subway_station_ridership_by_age.json'))['stations']
CE, CT = collections.Counter(), collections.Counter()
for st in SA.values():
    for hh, v in st.get('byDay', {}).get('평일', {}).items(): CE[int(hh[:2])] += v['board']['elderly']; CT[int(hh[:2])] += v['board']['total']
DAY = sum(CE.values()) / sum(CT.values())
TF = {h: (CE[h] / CT[h] / DAY if CT[h] else 1.0) for h in range(30)}   # 시간대 계수(지하철 실측)
def sub_share(stop, h):
    st = stop.split('_')[2]; b = SA.get(st, {}).get('byDay', {}).get('평일', {}).get(f'{h:02d}:00', {}).get('board', {})
    return b['elderly'] / b['total'] if b.get('total') else 0.172
# 보행 연결 성분(step2와 같은 방식) + 보행 도로 격자
par = {}
def fnd(x):
    while par.get(x, x) != x: par[x] = par.get(par[x], par[x]); x = par[x]
    return x
def pedok(a):
    al = re.search(r' allow="([^"]*)"', a); di = re.search(r' disallow="([^"]*)"', a)
    return ('pedestrian' in al.group(1)) if al else not (di and 'pedestrian' in di.group(1))
grid = collections.defaultdict(list)
for m in re.finditer(r'<edge id="([^":][^"]*)" from="([^"]+)" to="([^"]+)"[^>]*>(.*?)</edge>', net, re.S):
    lanes = re.findall(r'<lane [^>]*>', m.group(4))
    if any(pedok(x) for x in lanes):
        par[fnd(m.group(2))] = fnd(m.group(3)); par[fnd('E:' + m.group(1))] = fnd(m.group(2))
        sh = re.search(r'shape="([^"]+)"', lanes[0]).group(1)
        P = [tuple(map(float, q.split(','))) for q in sh.split()]
        for x, y in P[::max(1, len(P) // 4)]: grid[(int(x // 100), int(y // 100))].append((m.group(1), x, y))
del net
stopedge = {}
for f in (SB + '/bus_stops.add.xml', SB + '/rail_stops.add.xml'):
    t = open(f, encoding='utf-8').read()
    for m in re.finditer(r'<busStop id="([^"]+)"[^>]*lane="([^"]+)_\d+"', t): stopedge[m.group(1)] = m.group(2)
    for m in re.finditer(r'<trainStop id="([^"]+)"[^>]*>\s*<access lane="([^"]+)_\d+"', t): stopedge[m.group(1)] = m.group(2)
comp = lambda e: fnd('E:' + e)
def near_edge(x, y, c):
    best = None
    for r in (1, 2, 4):
        for gx in range(int(x // 100) - r, int(x // 100) + r + 1):
            for gy in range(int(y // 100) - r, int(y // 100) + r + 1):
                for e, ex, ey in grid.get((gx, gy), ()):
                    d = math.hypot(ex - x, ey - y)
                    if (best is None or d < best[0]) and comp(e) == c: best = (d, e)
        if best: return best[1]
    return None
# 대상 동 집계구(노인 인구 가중)
OA = json.load(open(D + '/population/daejeon_population_oa.geojson'))['features']
home = collections.defaultdict(list)
for f in OA:
    g = shape(f['geometry']); c = g.representative_point()
    for i in tree.query(c):
        if DP[i].contains(c) and DF[i]['properties']['dong'] in TARGET:
            home[DF[i]['properties']['dong']].append((g, f['properties'].get('elderlyPop') or 0))
def pick_home(dong, sx, sy):
    # 첫 정류장에서 가까운 집계구일수록 많이 뽑음(노인 인구 x 거리감쇠 exp(-d/300m), 1km 안)
    slon, slat = inv.transform(sx + OX, sy + OY); sp = Point(fw.transform(slon, slat))
    L = []
    for g, w in home[dong]:
        cx, cy = fw.transform(g.representative_point().x, g.representative_point().y); d = math.hypot(cx - sx - OX, cy - sy - OY)
        if d < 1000: L.append((g, w * math.exp(-d / 300)))
    if not L: return (sx + OX, sy + OY)
    tot = sum(w for _, w in L); r = rng.random() * tot
    for g, w in L:
        r -= w
        if r <= 0: break
    minx, miny, maxx, maxy = g.bounds
    for _ in range(100):
        p = Point(rng.uniform(minx, maxx), rng.uniform(miny, maxy))
        if g.contains(p): return fw.transform(p.x, p.y)
    c = g.representative_point(); return fw.transform(c.x, c.y)
# 승객 파일 고치기
IN, OUTF = sys.argv[1:3]
src = (gzip.open if IN.endswith('.gz') else open)(IN, 'rt', encoding='utf-8').read()
assert 'type="elderly"' not in src, '노약자 표시 전 파일을 넣어야 함'
# 버스·트램 노약자 총수 유지용 보정: 동 비율만 쓴 기대 인원 / 동 비율 x 시간대 계수 기대 인원
_a = _b = 0
for m in re.finditer(r'<person [^>]*depart="([\d.]+)"[^>]*>.*?<stop busStop="([^"]+)" duration="0"/>.*?lines="([^"]+)"', src, re.S):
    if m.group(3).startswith('rail_subway'): continue
    dg = SD.get(m.group(2)); q = dg['e'] / dg['t'] if dg else CITY; _a += q; _b += q * TF[int(float(m.group(1)) // 3600)]
K = _a / _b
print('시간대 계수', {h: round(TF[h] * K, 2) for h in range(5, 24)}, '| 보정 K', round(K, 3))
stat = collections.Counter()
def fix(m):
    body = m.group(0).strip(); dep = float(re.search(r'depart="([\d.]+)"', body).group(1))
    s0 = re.search(r'<stop busStop="([^"]+)" duration="0"/>', body).group(1); line = re.search(r'lines="([^"]+)"', body).group(1)
    h = int(dep // 3600); dg = SD.get(s0)
    p = sub_share(s0, h) if line.startswith('rail_subway') else min(0.9, (dg['e'] / dg['t'] if dg else CITY) * TF[h] * K)
    stat['사람'] += 1
    if rng.random() >= p: return body
    stat['노약자'] += 1
    body = body.replace('<person ', '<person type="elderly" ', 1)
    if dg and dg['dong'] in TARGET and s0 in stopedge:
        hx, hy = pick_home(dg['dong'], *XY[s0]); hx -= OX; hy -= OY
        e = near_edge(hx, hy, comp(stopedge[s0]))
        if e:
            walk = math.dist((hx, hy), XY[s0]) * 1.3 / WALK
            body = body.replace(f'<stop busStop="{s0}" duration="0"/>', f'<walk from="{e}" busStop="{s0}"/>', 1)
            body = re.sub(r'depart="[\d.]+"', f'depart="{max(0, dep - walk):.0f}"', body, count=1)
            stat[f'집→정류장 걷기({dg["dong"]})'] += 1; stat['걷기 거리 합(m)'] += round(walk * WALK)
    return body
P = [fix(m) for m in re.finditer(r'<person [^>]*>.*?</person>', src, flags=re.S)]
P.sort(key=lambda b: float(re.search(r'depart="([\d.]+)"', b).group(1)))  # 집에서 걷는 만큼 출발이 당겨져 다시 정렬
out = '<routes>\n    ' + '\n    '.join(P) + '\n</routes>\n'
out = out.replace('<routes>', f'<routes>\n    <vType id="elderly" vClass="pedestrian" maxSpeed="{WALK}" desiredMaxSpeed="{WALK}"/>', 1)
open(OUTF, 'w', encoding='utf-8').write(out)
print(dict(stat), '| 노약자 비율 %.1f%%' % (stat['노약자'] / stat['사람'] * 100))
assert 0.10 < stat['노약자'] / stat['사람'] < 0.30
