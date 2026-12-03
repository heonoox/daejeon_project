# 신호 3차안 (서울시 신호운영 설명 기준): 신호 순서는 그대로, 초록 시간을 다시 계산
#  1) 초록 = 단계별 '용량 대비 교통량 비율'에 비례: 방향별(도로→도로) 회전 교통량 / 그 방향에 쓰이는 차로 수 중 가장 큰 값  ← 07~09시 승용차 경로 수요
#  2) 직진 단계 최소 초록 = 보행 신호 = 7초 + 횡단보도 길이(m) / 보행속도 (일반 1.0m/s, 내동·산성동·진잠동 0.8m/s)
#     횡단보도 길이 = 그 단계에 멈춰 있는 도로의 차로 수 × 3.2m (최대 40m, 넘으면 중앙 보행섬이 있다고 봄)
#  3) 전 방향 적색 2초, 노랑 3초. 최소 초록 때문에 모자라면 주기를 늘림(최대 180초)
# 사용: tls_split_v3.py 네트워크 기본신호.add.xml 출력.add.xml
import re, sys, gzip, json, collections
from pyproj import Transformer
from shapely.geometry import shape, Point
NET, IN, OUT = sys.argv[1:4]
OFF = (336545.23, 3996649.38)
inv = Transformer.from_crs("+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", "EPSG:4326", always_xy=True)
vol = collections.Counter()
with gzip.open('sim/final/cars_46cap_vt_24h.rou.xml.gz', 'rt') as f:
    dep = None
    for line in f:
        m = re.search(r'depart="([\d.]+)"', line)
        if m: dep = float(m.group(1))
        e = re.search(r'edges="([^"]+)"', line)
        if e and dep is not None and 25200 <= dep < 32400:
            E = e.group(1).split()
            for a, b in zip(E, E[1:]): vol[(a, b)] += 0.5  # 2시간 -> 시간당, 회전(도로→도로)별
s = open(NET).read()
NL = collections.Counter(m.group(1) for m in re.finditer(r'<lane id="([^":][^"]*)_\d+" index', s))
LINK = {}
for m in re.finditer(r'<connection from="([^":][^"]*)" to="([^"]+)" fromLane="(\d+)"[^>]*?tl="([^"]+)" linkIndex="(\d+)"[^>]*?dir="(\w)"', s):
    LINK[(m.group(4), int(m.group(5)))] = (m.group(1), int(m.group(3)), m.group(6).lower(), m.group(2))
JX = {}
for m in re.finditer(r'<junction id="([^":][^"]*)" type="traffic_light" x="([\d.\-]+)" y="([\d.\-]+)"', s): JX[m.group(1)] = (float(m.group(2)), float(m.group(3)))
TLJ = collections.defaultdict(list)
for m in re.finditer(r'<connection from="[^":][^"]*" to="[^"]+"[^>]*?tl="([^"]+)" linkIndex="\d+"[^>]*?via=":([^"]+?)_\d+_\d+"', s): TLJ[m.group(1)].append(m.group(2))
del s
DF = json.load(open('/home/user/daejeon_project/public/data/population/daejeon_elderly_dong_gu.json'))['dong']['features']
OLD = [shape(f['geometry']) for f in DF if f['properties']['dong'] in ('내동', '산성동', '진잠동')]
def elderly(tid):
    for j in TLJ.get(tid, []) + [tid]:
        if j in JX:
            lo, la = inv.transform(JX[j][0] + OFF[0], JX[j][1] + OFF[1]); return any(g.contains(Point(lo, la)) for g in OLD)
    return False
t = open(IN).read(); stat = collections.Counter()
def fix(m):
    tid = m.group(1); body = m.group(2); head = m.group(0)[:m.group(0).index('>') + 1]
    ph = [(int(d), st) for d, st in re.findall(r'<phase duration="(\d+)"[^>]*?state="([^"]+)"', body)]
    g_idx = [i for i, (d, st) in enumerate(ph) if any(c in 'Gg' for c in st)]
    if len(g_idx) < 2 or not all((tid, k) in LINK for k in range(len(ph[0][1]))): stat['그대로'] += 1; return m.group(0)
    appr = collections.defaultdict(set)
    for k in range(len(ph[0][1])): appr[LINK[(tid, k)][0]].add(k)
    speed = 0.8 if elderly(tid) else 1.0
    y, mins = [], []
    for i in g_idx:
        st = ph[i][1]
        mv = collections.defaultdict(set)  # (도로, 도로) -> 이 단계에 G로 쓰이는 출발 차로
        for k, c in enumerate(st):
            if c == 'G': f0, fl0, d0, t0 = LINK[(tid, k)]; mv[(f0, t0)].add(fl0)
        y.append(max([vol[p] / len(l) for p, l in mv.items()] or [1]) + 1)
        red = [e for e, ks in appr.items() if all(st[k] == 'r' for k in ks)]
        cross = sum(NL[e] for e in red) * (1 if len(red) >= 2 else 2) * 3.2
        through = any(c == 'G' and LINK[(tid, k)][2] == 's' for k, c in enumerate(st))
        mins.append(round(7 + min(cross, 40) / speed) if through and red else 8)
    lost = 5 * len(g_idx)
    cyc = max(140, min(180, sum(mins) + lost))
    avail = cyc - lost
    g = [max(mn, round(avail * yy / sum(y))) for yy, mn in zip(y, mins)]
    over = sum(g) - avail
    while over > 0:
        cand = [j for j in range(len(g)) if g[j] > mins[j]]
        if not cand: break
        j = max(cand, key=lambda j: g[j] - mins[j]); g[j] -= 1; over -= 1
    out = []; gi = 0
    for i, (d, st) in enumerate(ph):
        if i in g_idx:
            gg = g[gi]; gi += 1
            out.append(f'        <phase duration="{gg}" minDur="{min(gg, mins[g_idx.index(i)])}" maxDur="{round(gg * 1.5)}" state="{st}"/>')
        elif 'y' in st: out.append(f'        <phase duration="3" state="{st}"/>')
        else: out.append(f'        <phase duration="2" state="{st}"/>')
    stat['다시 계산'] += 1; stat['노인 많은 동(0.8m/s)'] += speed == 0.8; stat['주기 늘림'] += cyc > 140
    return head + '\n' + '\n'.join(out) + '\n    </tlLogic>'
t2 = re.sub(r'<tlLogic id="([^"]+)"[^>]*>(.*?)</tlLogic>', fix, t, flags=re.S)
open(OUT, 'w').write(t2.replace('<additional>', '<additional>\n    <!-- 신호 3차안(tls_split_v3.py): 초록=용량 대비 교통량 비례, 직진 최소 초록=보행신호(7초+횡단길이/속도, 노인 많은 동 0.8m/s), 노랑 3초·전방향적색 2초 -->', 1))
print(dict(stat))
