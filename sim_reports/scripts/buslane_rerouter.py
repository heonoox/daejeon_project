# 공식 가로변 버스전용차로(시간제 07~09, 18~20시)를 SUMO에 넣기: 도로망은 그대로 두고 rerouter의 closingLaneReroute로
# 해당 시간에만 맨 바깥 차로(index 0)를 버스 전용으로 바꿈.
#  - 전용차로 선형(busway_official.geojson)에서 20 m 안에 차로0 모양의 80% 이상이 들어오는 간선 도로(양방향)를 고름
#  - 차로0에서만 갈 수 있는 연결(우회전 등)이 있으면 그 도로는 뺌 (막으면 그 차들이 순간이동 없이 영원히 서 있게 됨)
# 사용: python3 buslane_rerouter.py <net.xml> <busway_official.geojson> <out.add.xml> [--keep-right-turn-edges]
import re, sys, json, math, collections
from pyproj import Transformer
net, bw, out = sys.argv[1:4]
KEEP_RIGHT = '--keep-right-turn-edges' in sys.argv   # 차로0 전용 연결이 있는 도로도 넣기(그 차들은 경로 재탐색으로 돌아감)
fwd = Transformer.from_crs("EPSG:4326", "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True)
OX, OY = 336545.23, 3996649.38
lines = []
for f in json.load(open(bw))['features']:
    g = f['geometry']; parts = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
    for p in parts:
        lines.append((f['properties']['name'], [(x - OX, y - OY) for x, y in (fwd.transform(lo, la) for lo, la in p)]))
grid = collections.defaultdict(list)   # 25 m 간격 점을 50 m 칸에
for k, (nm, P) in enumerate(lines):
    for (x1, y1), (x2, y2) in zip(P, P[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) // 10))
        for i in range(n + 1):
            x, y = x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n; grid[(int(x // 50), int(y // 50))].append((x, y, k))
def near(x, y, r=20):
    best = None
    for gx in (int(x // 50) - 1, int(x // 50), int(x // 50) + 1):
        for gy in (int(y // 50) - 1, int(y // 50), int(y // 50) + 1):
            for px, py, k in grid.get((gx, gy), ()):
                d = math.hypot(px - x, py - y)
                if d <= r and (best is None or d < best[0]): best = (d, k)
    return best
edges = {}; conn = collections.defaultdict(lambda: collections.defaultdict(set)); cur = None
for line in open(net):
    m = re.match(r'\s*<edge id="([^":][^"]*)"([^>]*)>', line)
    if m: cur = (m.group(1), re.search(r'type="([^"]*)"', m.group(2))); edges[cur[0]] = {'type': cur[1].group(1) if cur[1] else '', 'lanes': {}}; continue
    m = re.match(r'\s*<lane id="([^"]+)_(\d+)" index="\d+"([^>]*)shape="([^"]+)"', line)
    if m and cur and m.group(1) == cur[0]:
        edges[cur[0]]['lanes'][int(m.group(2))] = (m.group(3), [tuple(map(float, p.split(','))) for p in m.group(4).split()]); continue
    if line.lstrip().startswith('</edge>'): cur = None; continue
    m = re.match(r'\s*<connection from="([^":][^"]*)" to="([^"]+)" fromLane="(\d+)" toLane="(\d+)"', line)
    if m: conn[m.group(1)][int(m.group(3))].add(m.group(2))
pick = collections.defaultdict(list); skip = collections.Counter()
for e, d in edges.items():
    if not d['type'].startswith(('highway.primary', 'highway.secondary', 'highway.trunk')) or d['type'].endswith('_link') or 0 not in d['lanes']: continue
    attrs, sh = d['lanes'][0]
    if 'allow="bus' in attrs or 'disallow' in attrs and 'passenger' in attrs: continue
    pts = []
    for (x1, y1), (x2, y2) in zip(sh, sh[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) // 10)); pts += [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(n)]
    pts.append(sh[-1]); hits = [near(x, y) for x, y in pts]
    if sum(h is not None for h in hits) < 0.8 * len(pts): continue
    k = collections.Counter(h[1] for h in hits if h).most_common(1)[0][0]
    if len(d['lanes']) < 2: skip['차로 1개'] += 1; continue
    only0 = conn[e][0] - set().union(*[conn[e][i] for i in conn[e] if i != 0])
    if only0 and not KEEP_RIGHT: skip['차로0에서만 갈 수 있는 연결'] += 1; continue
    if only0: skip['(포함) 차로0 전용 연결 있음'] += 1
    pick[lines[k][0]].append(e)
inv = Transformer.from_crs("+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", "EPSG:4326", always_xy=True)
with open(out, 'w') as f:
    f.write('<additional>\n    <!-- 공식 가로변 버스전용차로(시간제 07~09, 18~20시): buslane_rerouter.py 로 만듦. 도로망은 그대로 -->\n')
    for nm, es in pick.items():
        for e in es:
            f.write(f'    <rerouter id="bl_{e}" edges="{e}">\n')
            for b, en in ((25200, 32400), (64800, 72000)):
                f.write(f'        <interval begin="{b}" end="{en}"><closingLaneReroute id="{e}_0" allow="bus"/></interval>\n')
            f.write('    </rerouter>\n')
    f.write('</additional>\n')
tot = 0
for nm, es in pick.items():
    L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for e in es for a, b in zip(edges[e]['lanes'][0][1], edges[e]['lanes'][0][1][1:])) / 1000
    x, y = edges[es[0]]['lanes'][0][1][0]; lo, la = inv.transform(x + OX, y + OY); tot += len(es)
    print(f'{nm}: 도로 {len(es)}개, 차로 길이 합 {L:.1f} km (양방향), 예시 좌표 {la:.5f}, {lo:.5f}')
print('뺀 도로:', dict(skip), '| 총', tot, '개')
