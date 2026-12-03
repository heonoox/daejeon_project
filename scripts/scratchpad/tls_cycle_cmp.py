# SUMO 신호 주기(실제 적용 프로그램) vs UTIC 실제 평일 신호 주기, 위치(40 m 이내) 매칭
import re, json, math, statistics as st, subprocess, pyproj
SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
prog = {}   # 나중에 불러온 파일이 실제 적용 (sumocfg 순서 + tls_opp)
for f in ['inc', 'fix', 'joined', 'back', 'opp']:
    txt = open(f'{SB}/sim/v45/tls_{f}.add.xml').read()
    for m in re.finditer(r'<tlLogic id="([^"]+)" type="(\w+)"[^>]*>(.*?)</tlLogic>', txt, re.S):
        ph = re.findall(r'<phase ([^>]*)/>', m.group(3))
        g = lambda a, k, d: float(re.search(k + r'="([\d.]+)"', a).group(1)) if re.search(k + r'="', a) else d
        dur = [g(a, 'duration', 0) for a in ph]
        prog[m.group(1)] = (m.group(2), sum(dur), sum(g(a, 'minDur', d) for a, d in zip(ph, dur)), sum(g(a, 'maxDur', d) for a, d in zip(ph, dur)))
types = {}
for v in prog.values(): types[v[0]] = types.get(v[0], 0) + 1
print('SUMO 신호', len(prog), '개, 종류', types)
c = lambda i: [v[i] for v in prog.values()]
for i, n in [(1, '기본 주기(duration 합)'), (2, '최소 주기(minDur 합)'), (3, '최대 주기(maxDur 합)')]:
    x = c(i); print(f'  {n}: 중앙값 {st.median(x):.0f}초, 하위25% {st.quantiles(x)[0]:.0f}, 상위25% {st.quantiles(x)[2]:.0f}')
# 실제 (수요일 계획)
real = json.load(open('/home/user/daejeon_project/public/data/traffic/signal_phase_timing.json'))['features']
def cyc(f, minute):
    p = f['plans'].get(str(f['weekdayPlan'].get('3')))
    if not p: return None
    p = sorted(p, key=lambda e: e['startMin']); cur = p[-1]
    for e in p:
        if e['startMin'] <= minute: cur = e
    return cur['cycleSec']
for t, n in [(180, '03시'), (480, '08시'), (1080, '18시')]:
    x = [y for y in (cyc(f, t) for f in real) if y]
    print(f'실제 {n}: {len(x)}개 중앙값 {st.median(x):.0f}초, 하위25% {st.quantiles(x)[0]:.0f}, 상위25% {st.quantiles(x)[2]:.0f}')
# 위치 매칭
tr = pyproj.Transformer.from_crs('EPSG:4326', '+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs', always_xy=True)
off = (-336545.23, -3996649.38)
jx = {}
out = subprocess.run(['grep', '-oE', '<junction id="[^"]+" type="traffic_light" x="[-0-9.]+" y="[-0-9.]+"', f'{SB}/osm_lean_v45.net.xml'], capture_output=True, text=True).stdout
for m in re.finditer(r'id="([^"]+)" type="traffic_light" x="([-\d.]+)" y="([-\d.]+)"', out): jx[m.group(1)] = (float(m.group(2)), float(m.group(3)))
pts = []
for tid in prog:
    ids = [tid] if tid in jx else [j for j in jx if j in tid]   # 합쳐진 신호는 구성 교차로 평균 위치
    if ids: pts.append((tid, sum(jx[j][0] for j in ids) / len(ids), sum(jx[j][1] for j in ids) / len(ids)))
pairs = []
for f in real:
    x, y = tr.transform(f['lng'], f['lat']); x += off[0]; y += off[1]
    best = min(pts, key=lambda p: (p[1] - x) ** 2 + (p[2] - y) ** 2)
    d = math.hypot(best[1] - x, best[2] - y)
    if d <= 40 and cyc(f, 480): pairs.append((f['name'], cyc(f, 480), cyc(f, 180), prog[best[0]]))
print(f'\n위치 매칭(40 m 이내) {len(pairs)}곳')
print(f'  실제 08시 주기 중앙값 {st.median(p[1] for p in pairs):.0f}초 / 03시 {st.median(p[2] for p in pairs):.0f}초')
print(f'  SUMO 기본 {st.median(p[3][1] for p in pairs):.0f}초, 최소 {st.median(p[3][2] for p in pairs):.0f}초, 최대 {st.median(p[3][3] for p in pairs):.0f}초')
print(f'  SUMO 최대 주기 < 실제 08시 주기인 곳: {sum(p[3][3] < p[1] for p in pairs)}곳')
for p in sorted(pairs, key=lambda p: -p[1])[:8]: print('  ', p[0], '실제08시', p[1], '03시', p[2], 'SUMO 기본/최소/최대', [round(v) for v in p[3][1:]])
