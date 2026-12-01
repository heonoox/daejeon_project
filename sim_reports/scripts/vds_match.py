# VDS 구간(표준노드링크 선형, 진행방향으로 그려짐)을 SUMO 도로(같은 방향)에 하나씩 연결 -> vds_edges.json
import re, json, math, collections
from pyproj import Transformer
SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
fw = Transformer.from_crs("EPSG:4326", "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True)
def xy(lon, lat):
    x, y = fw.transform(lon, lat); return x - 336545.23, y - 3996649.38
def brg(a, b): return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360

G = 100  # 격자 칸(m)
grid = collections.defaultdict(list); EDGE = {}
net = open(SB + '/osm_lean_v39.net.xml').read()
for m in re.finditer(r'<edge id="([^":][^"]*)" from="[^"]+" to="[^"]+"[^>]*?(?:type="([^"]*)")?[^>]*>\s*<lane id="[^"]+" index="0"([^>]*)shape="([^"]+)"', net):
    eid, typ, attrs, shp = m.groups()
    al = re.search(r' allow="([^"]*)"', attrs); dl = re.search(r' disallow="([^"]*)"', attrs)
    if (al and 'passenger' not in al.group(1).split()) or (dl and 'passenger' in dl.group(1).split()): continue
    pts = [tuple(map(float, p.split(','))) for p in shp.split()]
    EDGE[eid] = pts
    for (a, b) in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) // 20))
        for i in range(n + 1):
            x = a[0] + (b[0] - a[0]) * i / n; y = a[1] + (b[1] - a[1]) * i / n
            grid[(int(x // G), int(y // G))].append((eid, x, y, brg(a, b)))
del net

def match(p, bearing, tol=25):
    best = None
    for gx in range(int(p[0] // G) - 1, int(p[0] // G) + 2):
        for gy in range(int(p[1] // G) - 1, int(p[1] // G) + 2):
            for eid, x, y, bb in grid.get((gx, gy), ()):
                d = math.hypot(x - p[0], y - p[1]); db = abs((bb - bearing + 180) % 360 - 180)
                if d < tol and db < 35 and (best is None or d < best[0]): best = (d, eid, db)
    return best

V = json.load(open('/home/user/daejeon_project/public/data/traffic/vds_hourly_volume.geojson'))['features']
out = {}; miss = []
for f in V:
    p = f['properties']; lines = f['geometry']['coordinates']
    # 가장 긴 링크의 중간점·방향으로 찾음
    seg = max(lines, key=lambda L: sum(math.dist(xy(*a), xy(*b)) for a, b in zip(L, L[1:])))
    P = [xy(*c) for c in seg]
    L = sum(math.dist(a, b) for a, b in zip(P, P[1:])); acc = 0
    for a, b in zip(P, P[1:]):
        if acc + math.dist(a, b) >= L / 2:
            t = (L / 2 - acc) / max(math.dist(a, b), 1e-9); mid = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t); bd = brg(a, b); break
        acc += math.dist(a, b)
    r = match(mid, bd) or match(mid, bd, 45)
    if r: out[p['sectionId']] = {'edge': r[1], 'dist': round(r[0], 1), 'road': p['roadName'], 'dir': p['dir']}
    else: miss.append((p['sectionId'], p['roadName']))
json.dump(out, open(SB + '/sim/vds_edges.json', 'w'), ensure_ascii=False, indent=0)
print('연결', len(out), '/', len(V), '| 못 찾음', len(miss), miss[:10])
dup = collections.Counter(v['edge'] for v in out.values()); print('같은 도로에 2구간 이상:', sum(1 for c in dup.values() if c > 1))
print('거리 중앙값', sorted(v['dist'] for v in out.values())[len(out) // 2])
print("EDGE", len(EDGE)); assert len(out) > 100, '연결이 너무 적음 - 좌표 변환/방향 확인'
