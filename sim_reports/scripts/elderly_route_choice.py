# 노약자 경로 선택 모델 (대전 전체 노약자 승객)
#  SUMO 시간표(정류장별 도착 시각을 계산) 위에서 노약자마다 가장 빨리 도착하는 경로를 골라 승객 파일의 노약자 계획을 바꿈.
#  - 버스 정류장 간 시간: SUMO 노선의 실제 도로 길이 / 교통포털 평일 15분 단위 구간 속도(없으면 18 km/h), 정차 20초
#  - 지하철: 판암~반석 40분(정차 포함)에 맞춘 속도, 트램: 표정속도 22.06 km/h(정차 포함)
#  - 걷기 0.7 m/s, 직선 x1.3. 갈아탈 때 걷기 최대 300 m, 갈아타기 최소 2분, 환승 1회당 10분 벌점(도착+벌점이 가장 작은 경로). 집에서 걷는 노약자는 집 1,000 m 안 정류장 중 선택
# 사용: python3 elderly_route_choice.py <시간표.rou.xml> <승객.rou.xml> <출력 승객.rou.xml> <작업폴더>
#  일반 승객(②, 12/7): SEL=general → 노약자가 아니고 첫·마지막 정류장이 지선 정류장 NEAR m 안인 승객만 다시 고름.
#   KEEP=feeder_ 이면 새 경로가 지선을 탈 때만 바꿈(아니면 교통카드 경로 그대로), ONLY_CHANGED=1 이면 바뀐 승객만 출력
#   걷기 WV(m/s)·환승 벌점 PEN(초)·집 걷기 ACCESS(m)·첫 정류장에서 다른 정류장까지 걷기 ORIG(m)는 환경변수로 바꿈
#   ONLY_LINES=feeder_,rail_tram 이면 그 노선들만으로 경로를 찾음(지선+트램 경로가 가장 빠른 길보다 몇 분 느린지 비교용)
#   TRAMDEST=1 이면 마지막 정류장이 트램역 NEAR m 안인 승객만(지선+트램으로 갈 수 있는 사람). KEEP은 쉼표로 여럿 = 모두 타야 바꿈
import sys, re, json, math, os, subprocess, collections, gzip
SCH, PERS, OUT, WD = sys.argv[1:5]
SB = os.environ.get('SB', '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build')
NET = os.environ.get('NET', SB + '/osm_lean_v45.net.xml'); CSA = os.environ.get('CSA', '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/csa')
D = '/home/user/daejeon_project/public/data/'
WV, DET, XFER, ACCESS, CHG, PEN = 0.7, 1.3, 300, 1000, 120, 600   # PEN: 환승 1회 벌점 10분(노약자는 갈아타기를 꺼림)
WV, ACCESS, PEN = float(os.environ.get('WV', WV)), float(os.environ.get('ACCESS', ACCESS)), int(os.environ.get('PEN', PEN))
SEL, KEEP, NEAR = os.environ.get('SEL', 'elderly'), [k for k in os.environ.get('KEEP', '').split(',') if k], float(os.environ.get('NEAR', 500))
ORIG = float(os.environ.get('ORIG', XFER))
TRAM_V = 22.06 / 3.6; SUB_TOTAL = 40 * 60
os.makedirs(WD, exist_ok=True)

# ---------- 시간표 ----------
sch = open(SCH, encoding='utf-8').read()
routes = {rid: (edges.split(), re.findall(r'<stop (?:busStop|trainStop)="([^"]+)" duration="([\d.]+)"', body))
          for rid, edges, body in re.findall(r'<route id="([^"]+)" edges="([^"]+)"[^>]*>(.*?)</route>', sch, re.S)}
vehs = [(m.group(1), m.group(2), float(m.group(3)), m.group(4)) for m in
        re.finditer(r'<vehicle id="([^"]+)" type="\w+" route="([^"]+)" depart="([\d.]+)"[^>]*line="([^"]+)"', sch)]
del sch
if os.environ.get('ONLY_LINES'): vehs = [v for v in vehs if any(k in v[3] for k in os.environ['ONLY_LINES'].split(','))]   # 이 노선들만으로 경로 찾기(지선+트램 경로 시간 재기)
stoplane = {}
for f in (SB + '/bus_stops_v5.add.xml', SB + '/rail_stops.add.xml'):  # SB 폴더에 정류장 파일
    for sid, lane, ep in re.findall(r'<(?:busStop|trainStop) id="([^"]+)"[^>]*?lane="([^"]+)"[^>]*?endPos="([\d.]+)"', open(f, encoding='utf-8').read()):
        stoplane[sid] = (lane, float(ep))

# ---------- 승객(노약자) ----------
ptxt = open(PERS, encoding='utf-8').read()
persons = re.findall(r'(<person [^>]*>.*?</person>)', ptxt, re.S)
head = ptxt[:ptxt.find('<person ')]; del ptxt
eld = [i for i, p in enumerate(persons) if 'type="elderly"' in p]
if SEL == 'general': eld = [i for i, p in enumerate(persons) if 'type="elderly"' not in p]   # 아래에서 지선 정류장 근처만 남김
homeedges = set()
for i in eld:
    m = re.search(r'<walk from="([^"]+)"', persons[i])
    if m: homeedges.add(m.group(1))

# ---------- 도로망: 노선 도로 길이, 정류장·집 좌표 ----------
need_len = {e for edges, _ in routes.values() for e in edges}
need_shape = {l for l, _ in stoplane.values()} | {e + '_0' for e in homeedges}
elen, shp = {}, {}
for line in (gzip.open(NET, 'rt', encoding='utf-8') if NET.endswith('.gz') else open(NET, encoding='utf-8')):
    if '<lane ' not in line: continue
    lid = re.search(r'id="([^"]+)"', line).group(1); e = lid.rsplit('_', 1)[0]
    if lid.endswith('_0') and e in need_len: elen[e] = float(re.search(r'length="([\d.]+)"', line).group(1))
    if lid in need_shape: shp[lid] = [tuple(map(float, p.split(','))) for p in re.search(r'shape="([^"]+)"', line).group(1).split()]
def at(lid, pos):
    pts = shp[lid]; acc = 0
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        if acc + d >= pos: t = (pos - acc) / d if d else 0; return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        acc += d
    return pts[-1]
SXY = {s: at(l, p) for s, (l, p) in stoplane.items() if l in shp}
HXY = {e: at(e + '_0', 0) for e in homeedges if e + '_0' in shp}

# ---------- 정류장 간 거리 → 시간 ----------
node2pub = {f['properties']['nodeId']: f['properties']['stopId'] for f in json.load(open(D + 'bus/bus_stops.geojson', encoding='utf-8'))['features']}
SPD = json.load(open(D + 'bus/route_segment_speed.json', encoding='utf-8'))['routes']
def stop_dists(rid):
    edges, stops = routes[rid]; cum, k, out = 0.0, 0, []
    for sid, dur in stops:
        e = stoplane[sid][0].rsplit('_', 1)[0]
        while k < len(edges) and edges[k] != e: cum += elen.get(edges[k], 0); k += 1
        out.append((sid, float(dur), cum + stoplane[sid][1]))
    return out
SD = {rid: stop_dists(rid) for rid in routes}
def seg_speed(rid, a, b, t):
    w = SPD.get(rid.replace('bus_', ''), {}).get('segments', {}).get(f"{node2pub.get(a.replace('stop_', ''))}>{node2pub.get(b.replace('stop_', ''))}", {}).get('평일', {})
    h = int(t // 3600) % 24; key = f'{h:02d}:{int(t % 3600 // 900) * 15:02d}'
    v = w.get(key) or w.get(f'{h:02d}:00')
    return max(v or 18.0, 5) / 3.6
SUBV = {}
for rid, sd in SD.items():
    if 'subway' in rid: SUBV[rid] = sd[-1][2] / (SUB_TOTAL - sum(d for _, d, _ in sd[1:-1]))

# ---------- 연결(connection) 만들기 ----------
SIDX = {s: i for i, s in enumerate(sorted(SXY))}
conns, trip_line = [], []
for vid, rid, dep, line in vehs:
    sd = SD[rid]; ti = len(trip_line); trip_line.append(line)
    t = dep; prev = None
    for k, (sid, dur, pos) in enumerate(sd):
        if prev is not None:
            psid, pdur, ppos = prev; dd = max(pos - ppos, 1)
            if 'tram' in rid: tt = dd / TRAM_V; pdur = 0
            elif 'subway' in rid: tt = dd / SUBV[rid]
            else: tt = dd / seg_speed(rid, psid, sid, t)
            a = t + tt
            if psid in SIDX and sid in SIDX: conns.append((t, a, SIDX[psid], SIDX[sid], ti))
            t = a + (0 if 'tram' in rid else dur)
        else:
            t = dep + (pos / (18 / 3.6) if 'bus' in rid else 0) + dur   # 버스: 출발점에서 첫 정류장까지 18 km/h
        prev = (sid, dur, pos)
conns.sort()
with open(WD + '/conns.txt', 'w') as f:
    f.write(f'{len(conns)} {len(SIDX)} {len(trip_line)}\n')
    f.writelines(f'{a:.1f} {b:.1f} {c} {d} {e}\n' for a, b, c, d, e in conns)
grid = collections.defaultdict(list)
for s, (x, y) in SXY.items(): grid[(int(x // 500), int(y // 500))].append(s)
def near(p, r):
    gx, gy = int(p[0] // 500), int(p[1] // 500)
    return [(s, math.dist(p, SXY[s])) for i in range(gx - 2, gx + 3) for j in range(gy - 2, gy + 3) for s in grid.get((i, j), ()) if math.dist(p, SXY[s]) <= r]
foot = [(SIDX[a], SIDX[b], d * DET / WV) for a in SXY for b, d in near(SXY[a], XFER) if b != a]
with open(WD + '/foot.txt', 'w') as f:
    f.write(f'{len(foot)}\n'); f.writelines(f'{a} {b} {t:.1f}\n' for a, b, t in foot)

# ---------- 질의: 노약자마다 ----------
if SEL == 'general':   # 첫·마지막 정류장이 지선 정류장 NEAR m 안인 승객만
    FS = {s for rid, (_, st) in routes.items() if rid.startswith('feeder_') for s, _ in st}
    nf = lambda s: s in SXY and any(f in FS for f, _ in near(SXY[s], NEAR))
    eld = [i for i in eld if (lambda st: st and (nf(st[0]) or nf(st[-1])))(re.findall(r'busStop="([^"]+)"', persons[i]))]
    if os.environ.get('TRAMDEST'):
        nt = lambda s: s in SXY and any(f.startswith('ts_tr_') for f, _ in near(SXY[s], NEAR))
        eld = [i for i in eld if (lambda st: nf(st[0]) and nt(st[-1]))(re.findall(r'busStop="([^"]+)"', persons[i]))]
q = {}
with open(WD + '/queries.txt', 'w') as f:
    for i in eld:
        p = persons[i]; dep = float(re.search(r'depart="([\d.]+)"', p).group(1))
        stops_in = re.findall(r'busStop="([^"]+)"', p); dest = stops_in[-1]
        hm = re.search(r'<walk from="([^"]+)"', p)
        if hm:
            if hm.group(1) not in HXY: continue
            src = [(s, d * DET / WV) for s, d in near(HXY[hm.group(1)], ACCESS)]; origin = ('home', hm.group(1))
        else:
            o = stops_in[0]
            if o not in SXY: continue
            src = [(o, 0.0)] + [(s, d * DET / WV) for s, d in near(SXY[o], ORIG) if s != o]; origin = ('stop', o)
        if dest not in SXY or not src: continue
        dst = [(dest, 0.0)] + [(s, d * DET / WV) for s, d in near(SXY[dest], XFER) if s != dest]
        q[i] = (origin, dest)
        f.write(f"{i} {dep:.0f} {len(src)} " + ' '.join(f'{SIDX[s]} {t:.0f}' for s, t in src)
                + f" {len(dst)} " + ' '.join(f'{SIDX[s]} {t:.0f}' for s, t in dst) + '\n')
subprocess.run([CSA, str(CHG), str(PEN)], cwd=WD, check=True)

# ---------- 답 → 승객 계획 ----------
STOPS = sorted(SXY)
new, same, changed, kept = {}, 0, 0, 0
for line in open(WD + '/answers.txt'):
    parts = line.split(); i = int(parts[0])
    if parts[1] == '-1' or len(parts) < 4: kept += 1; continue
    legs = []   # 뒤에서부터 복원된 것을 앞으로
    for tok in reversed(parts[3:]):
        k, *v = tok.split(':')
        if k == 'R': ti, e, x = map(int, v); legs.append(('R', trip_line[ti], STOPS[conns[e][2]], STOPS[conns[x][3]]))
        elif k == 'W': legs.append(('W', STOPS[int(v[0])], STOPS[int(v[1])]))
        else: legs.append(('S', STOPS[int(v[0])]))
    (okind, oval), dest = q[i]
    body, cur = [], None
    for lg in legs:
        if lg[0] == 'S':
            board = lg[1]
            if okind == 'home': body.append(f'<walk from="{oval}" busStop="{board}"/>')
            else:
                body.append(f'<stop busStop="{oval}" duration="0"/>')
                if board != oval: body.append(f'<walk busStop="{board}"/>')
            cur = board
        elif lg[0] == 'W':
            if lg[2] != cur: body.append(f'<walk busStop="{lg[2]}"/>'); cur = lg[2]
        else:
            if lg[2] != cur: body.append(f'<walk busStop="{lg[2]}"/>')
            body.append(f'<ride busStop="{lg[3]}" lines="{lg[1]}"/>'); cur = lg[3]
    if cur != dest: body.append(f'<walk busStop="{dest}"/>')
    old_lines = re.findall(r'lines="([^"]+)"', persons[i]); new_lines = re.findall(r'lines="([^"]+)"', ' '.join(body))
    if KEEP and not all(any(k in l for l in new_lines) for k in KEEP): kept += 1; continue
    if old_lines == new_lines: same += 1
    else: changed += 1
    tag = re.match(r'<person [^>]*>', persons[i]).group(0)
    new[i] = tag + '\n        ' + '\n        '.join(body) + '\n    </person>'
with open(OUT, 'w', encoding='utf-8') as f:
    f.write(head)
    for i, p in enumerate(persons):
        if os.environ.get('ONLY_CHANGED') and i not in new: continue
        f.write('    ' + new.get(i, p).strip() + '\n')
    f.write('</routes>\n')
st = {'노약자': len(eld), '질의': len(q), '경로 찾음': same + changed, '실측과 같은 노선 순서': same, '실측과 다름': changed,
      '경로 못 찾음(원래 계획 유지)': kept + len(eld) - len(q), '연결 수': len(conns), '정류장 수': len(SIDX)}
json.dump(st, open(WD + '/summary.json', 'w'), ensure_ascii=False, indent=1); print(st)
# 자체 확인: 모든 노약자가 출력에 한 번씩 있고, 새 계획의 마지막 정류장은 원래 목적지
assert len(new) + kept + len(eld) - len(q) == len(eld), (len(new), kept, len(eld), len(q))
assert all(re.findall(r'busStop="([^"]+)"', new[i])[-1] == q[i][1] for i in new)
