# 대전시 도로 구간 마스터(2019, 방향별 LANE_CNT)를 시뮬레이션 도로와 짝짓기. 구간은 시작·끝 노드를 잇는 직선
import re, math, pickle
from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree
U = '/root/.claude/uploads/754fb04c-8122-53e4-a358-9f54dfd38aa0/'
def rd(f):
    L = re.split(r'\r\n|\r|\n', open(U + f, encoding='utf-8').read()); H = L[0].split('|')
    return [dict(zip(H, l.split('|'))) for l in L[1:] if l.count('|') == len(H) - 1]
nodes = {r['NODE_ID']: r for r in rd('da246d90-road-node-master-_____________2019-12-04.csv')}
secs = rd('7f49f550-road-section-master-_____________2019-12-04.csv')
t = Transformer.from_crs('EPSG:5181', "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True)
OFF = (336545.23, 3996649.38)
def xy(n): x, y = t.transform(float(nodes[n]['POSX']), float(nodes[n]['POSY'])); return (x - OFF[0], y - OFF[1])
S = []
for r in secs:
    if r['USE_YN'] != 'T' or r['START_NODE_ID'] not in nodes or r['END_NODE_ID'] not in nodes or r['LANE_CNT'] in ('', '0'): continue
    a, b = xy(r['START_NODE_ID']), xy(r['END_NODE_ID'])
    if math.dist(a, b) < 20: continue
    # 직선 구간 길이가 기록 길이와 많이 다르면(굽은 길) 짝짓기 오차가 커서 뺌
    if float(r['LINK_LEN'] or 0) > 1.25 * math.dist(a, b): continue
    S.append((LineString([a, b]), int(r['LANE_CNT']), r['ROAD_NM'], r['LINK_ID']))
tree = STRtree([s[0] for s in S])
def hd(a, b): return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360
cmp = pickle.load(open('lanecheck/compare.pkl', 'rb'))
net = open('osm_lean_v40.net.xml').read()
SH = {m.group(1): [tuple(map(float, p.split(','))) for p in m.group(2).split()] for m in re.finditer(r'<edge id="([^":][^"]*)"[^>]*>\s*<lane [^>]*?shape="([^"]+)"', net)}
del net
n = 0
for r in cmp:
    P = SH.get(r['e'])
    if not P or len(P) < 2: continue
    L = LineString(P); mid = L.interpolate(.5, normalized=True)
    a = L.interpolate(max(0, L.length / 2 - 5)); b = L.interpolate(min(L.length, L.length / 2 + 5)); h = hd((a.x, a.y), (b.x, b.y))
    best = None
    for i in tree.query(mid.buffer(30)):
        g = S[i][0]; d = g.distance(mid)
        if d > 30: continue
        c = g.coords; dh = abs((hd(c[0], c[1]) - h + 180) % 360 - 180)
        if dh > 30: continue
        if best is None or d < best[0]: best = (d, i)
    r['sec'] = S[best[1]][1] if best else None; r['sec_name'] = S[best[1]][2] if best else ''; r['sec_d'] = round(best[0], 1) if best else None
    n += bool(best)
pickle.dump(cmp, open('lanecheck/compare.pkl', 'wb'))
print('구간 마스터 사용 링크', len(S), '| 시뮬 도로와 짝지은 것', n)
both = [r for r in cmp if r.get('sec') and r.get('moct')]
same = sum(1 for r in both if r['sec'] == r['moct']); print('표준(2025)과 구간마스터(2019) 둘 다 있는 도로', len(both), '같음', same, f'({same/len(both)*100:.0f}%)')
