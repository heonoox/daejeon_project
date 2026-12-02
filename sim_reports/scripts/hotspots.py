# 막혀서 건너뛴 차가 많은 교차로(80m 묶음) 상위 목록: 시간 범위, 원인, 좌표, 공식 교차로 이름
import re, sys, glob, math, collections
from pyproj import Transformer
NET, T0, T1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); LOGS = sys.argv[4:]
inv = Transformer.from_crs("+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", "EPSG:4326", always_xy=True)
s = open(NET).read()
TO = {m.group(1): m.group(2) for m in re.finditer(r'<edge id="([^":][^"]*)" from="[^"]+" to="([^"]+)"', s)}
JX = {m.group(1): (float(m.group(2)), float(m.group(3))) for m in re.finditer(r'<junction id="([^"]+)" type="[^"]+" x="([\d.\-]+)" y="([\d.\-]+)"', s)}
del s
U = '/root/.claude/uploads/754fb04c-8122-53e4-a358-9f54dfd38aa0/da246d90-road-node-master-_____________2019-12-04.csv'
L = re.split(r'\r\n|\r|\n', open(U, encoding='utf-8').read()); H = L[0].split('|')
t5 = Transformer.from_crs('EPSG:5181', "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True); NM = []
for l in L[1:]:
    if l.count('|') != len(H) - 1: continue
    r = dict(zip(H, l.split('|')))
    if r['NODE_TYPE'] == '3601' and re.search('네거리|삼거리|오거리|사거리|교차로|IC|JC', r['NODE_NM']):
        x, y = t5.transform(float(r['POSX']), float(r['POSY'])); NM.append((x - 336545.23, y - 3996649.38, r['NODE_NM'].strip()))
C = collections.Counter(); W = collections.defaultdict(collections.Counter); XY = {}
for f in LOGS:
    for v, why, lane, tm in re.findall(r"Teleporting vehicle '([^']+)'; ([^,]+), lane='([^']+)', time=(\d+)", open(f, errors='ignore').read()):
        if not T0 <= int(tm) < T1: continue
        e = lane.rsplit('_', 1)[0]; j = e[1:].rsplit('_', 1)[0] if e.startswith(':') else TO.get(e, '?')
        if j not in JX: continue
        x, y = JX[j]; k = (round(x / 80), round(y / 80)); C[k] += 1; W[k][why.split('(')[-1].rstrip(')')] += 1; XY[k] = (x, y)
tot = sum(C.values()); print(f'{T0//3600:02d}~{T1//3600:02d}시 건너뛴 차 {tot}대, 상위 15곳이 {sum(n for _, n in C.most_common(15))}대')
for k, n in C.most_common(15):
    x, y = XY[k]; lo, la = inv.transform(x + 336545.23, y + 3996649.38)
    d, nm = min(((math.hypot(a - x, b - y), c) for a, b, c in NM), default=(9e9, ''))
    print(f'  {n:4d}대  {la:.5f},{lo:.5f}  {nm if d < 150 else "-":14s} {dict(W[k])}')
