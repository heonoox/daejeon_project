# VDS 링크(교차로~교차로) 전체를 SUMO 도로 묶음으로 짝짓기: 기존 짝(vds_edges.json의 도로 하나)을 기준으로
# 링크 선을 따라 앞·뒤 연결 도로를 이어 붙임(선에서 20 m 안에 도로 모양의 70% 이상, 진행 방향이 같을 때). 교차로 안 구간(via)도 포함
# 사용: python3 vds_link_chain.py <net.xml> <out_dir>  -> vds_link_chain.json, edgedata_vdslink.add.xml
import re, sys, json, math, collections
from pyproj import Transformer
net, out = sys.argv[1:3]
D = '/home/user/daejeon_project/public/data/traffic/'
fwd = Transformer.from_crs("EPSG:4326", "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True)
OX, OY = 336545.23, 3996649.38
VE = json.load(open('/home/user/daejeon_project/sim_reports/scripts/vds_edges.json'))
SEC = {f['properties']['sectionId']: f for f in json.load(open(D + 'vds_hourly_volume.geojson'))['features']}
shape, L, succ, pred, via = {}, {}, collections.defaultdict(set), collections.defaultdict(set), {}
for line in open(net):
    m = re.match(r'\s*<lane id="([^:"][^"]*)_0" index="0"[^>]*?length="([\d.]+)"[^>]*?shape="([^"]+)"', line)
    if m: L[m.group(1)] = float(m.group(2)); shape[m.group(1)] = [tuple(map(float, p.split(','))) for p in m.group(3).split()]; continue
    m = re.match(r'\s*<connection from="([^":][^"]*)" to="([^":][^"]*)"[^>]*?via="([^"]+)"', line)
    if m:
        a, b = m.group(1), m.group(2); succ[a].add(b); pred[b].add(a); via.setdefault((a, b), m.group(3).rsplit('_', 1)[0])
def polyline(f):
    P = []
    for part in f['geometry']['coordinates']:
        for lo, la in part:
            x, y = fwd.transform(lo, la); P.append((x - OX, y - OY))
    return P
def proj(P, cum, p):   # 선 위 투영: (거리, 선 시작부터의 길이)
    best = (1e18, 0)
    for i, (a, b) in enumerate(zip(P, P[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]; l2 = dx * dx + dy * dy or 1e-9
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
        q = (a[0] + t * dx, a[1] + t * dy); d = math.dist(p, q)
        if d < best[0]: best = (d, cum[i] + t * math.sqrt(l2))
    return best
def samples(S):
    pts = []
    for a, b in zip(S, S[1:]):
        n = max(1, int(math.dist(a, b) // 10)); pts += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return pts + [S[-1]]
def fit(P, cum, e):   # 선에 붙은 비율, 시작·끝의 선 위 위치
    ps = [proj(P, cum, p) for p in samples(shape[e])]
    return sum(d <= 20 for d, _ in ps) / len(ps), ps[0][1], ps[-1][1]
res = {}; bad = 0
for sid, m in VE.items():
    f = SEC.get(sid); e0 = m['edge']
    if not f or e0 not in shape: continue
    P = polyline(f); cum = [0]
    for a, b in zip(P, P[1:]): cum.append(cum[-1] + math.dist(a, b))
    secL = cum[-1]; r, s0, s1 = fit(P, cum, e0); sgn = 1 if s1 >= s0 else -1
    chain = [e0]; lo, hi = (s0, s1) if sgn > 0 else (s1, s0)
    e = e0   # 뒤쪽(상류)
    for _ in range(30):
        cand = [(fit(P, cum, c), c) for c in pred[e] if c in shape and c not in chain]
        cand = [(x, c) for x, c in cand if x[0] >= 0.7 and (x[2] - x[1]) * sgn >= -1 and (x[2] if sgn > 0 else -x[2]) <= (x[1] if False else (lo if sgn > 0 else -hi)) + 5]
        if not cand: break
        x, c = max(cand, key=lambda z: z[0][0]); chain.insert(0, c); e = c
        lo, hi = (min(lo, x[1], x[2]), max(hi, x[1], x[2]))
    e = e0   # 앞쪽(하류)
    for _ in range(30):
        cand = [(fit(P, cum, c), c) for c in succ[e] if c in shape and c not in chain]
        cand = [(x, c) for x, c in cand if x[0] >= 0.7 and (x[2] - x[1]) * sgn >= -1 and (x[1] if sgn > 0 else -x[1]) >= (hi if sgn > 0 else -lo) - 5]
        if not cand: break
        x, c = max(cand, key=lambda z: z[0][0]); chain.append(c); e = c
        lo, hi = (min(lo, x[1], x[2]), max(hi, x[1], x[2]))
    ints = [via[(a, b)] for a, b in zip(chain, chain[1:]) if (a, b) in via]
    if chain and chain[-1] in succ:   # 링크 끝 교차로(신호 대기 뒤 건너는 부분)는 다음 도로가 정해지지 않아 넣지 않음
        pass
    chL = sum(L[c] for c in chain)
    res[sid] = dict(edges=chain, internal=ints, chain_len=round(chL, 1), section_len=round(secL, 1), cover=round((hi - lo) / max(secL, 1), 2), road=m.get('road'))
    if not 0.6 <= chL / max(secL, 1) <= 1.6: bad += 1
json.dump(res, open(out + '/vds_link_chain.json', 'w'), ensure_ascii=False, indent=1)
allE = sorted({x for r in res.values() for x in r['edges'] + r['internal']})
with open(out + '/edgedata_vdslink.add.xml', 'w') as fo:
    fo.write(f'<additional>\n    <edgeData id="vdslink" file="edgedata_vdslink.xml" period="900" withInternal="true" edges="{" ".join(allE)}"/>\n</additional>\n')
import statistics
rr = [r['chain_len'] / max(r['section_len'], 1) for r in res.values()]
print(f'링크 {len(res)}개 | 묶은 도로 수 중앙값 {statistics.median(len(r["edges"]) for r in res.values())} | 묶음 길이 ÷ VDS 링크 길이: 중앙값 {statistics.median(rr):.2f}, 사분위 {[round(x, 2) for x in statistics.quantiles(rr, n=4)]} | 0.6~1.6 밖 {bad}개 | 기록할 도로(교차로 안 포함) {len(allE)}개')
assert len(res) >= 120
