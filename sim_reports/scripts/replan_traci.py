# 정류장에서 30분 넘게 기다린 승객을 다른 노선(환승 포함)으로 다시 경로 탐색해 목적 정류장까지 보냄 (순간이동 대신)
#  - 1분마다 모든 정류장의 대기 승객을 보고, 같은 정류장에서 WAIT초 이상 기다린 승객을 재탐색(1인 최대 2번)
#  - 경로 탐색: 시간표 기반 CSA(가장 빨리 도착). 차 도착시각 = 출발시각 + 그 정류장까지 걸린 시간(A안-3 실행 중앙값)
#    환승: 같은 정류장 3분, 300m 안 다른 정류장은 걸어서(직선x1.3, 노인 0.9m/s, 그 외 1.2m/s)
#  - 새 경로가 지금 기다리는 노선 그대로면 바꾸지 않음. 찾은 경로는 OUT/replan.csv에 기록
# - 승용차가 한자리에서 CAR초(기본 180) 넘게 못 움직이면 시뮬레이션에서 뺌(교착 풀기, 버스·철도는 절대 안 뺌). OUT/removed.csv에 기록
# 사용: python3 replan_traci.py OUT WAIT -- <sumo 옵션들>  (환경변수 CAR로 승용차 제거 기준 초)
import sys, os, re, math, bisect, statistics, collections, traci
OUT, WAIT = sys.argv[1], float(sys.argv[2]); SARGS = sys.argv[sys.argv.index('--') + 1:]
SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
SCHED = SB + '/sim/schedule_weekday_day_norr_cap57.rou.xml'; REF = SB + '/sim/final/t69a3c/stops.xml'

# ---- 시간표(연결) 만들기
route_stops, veh = {}, []
cur = None
for l in open(SCHED, encoding='utf-8'):
    m = re.search(r'<route id="([^"]+)"', l)
    if m: cur = m.group(1); route_stops[cur] = []; continue
    if cur and '<stop ' in l: route_stops[cur].append(re.search(r'(?:busStop|trainStop)="([^"]+)"', l).group(1))
    if '</route>' in l: cur = None
    m = re.search(r'<vehicle id="([^"]+)"[^>]*route="([^"]+)" depart="([\d.]+)"[^>]*line="([^"]+)"', l) or None
    if not m:
        m2 = re.search(r'<vehicle id="([^"]+)"[^>]*depart="([\d.]+)"[^>]*line="([^"]+)"', l)
        if m2: veh.append((m2.group(1), re.search(r'route="([^"]+)"', l).group(1), float(m2.group(2)), m2.group(3)))
    else: veh.append((m.group(1), m.group(2), float(m.group(3)), m.group(4)))
vdep = {v: d for v, r, d, L in veh}
offs = collections.defaultdict(list)
for l in open(REF, encoding='utf-8'):
    m = re.search(r'id="([^"]+)".*?started="([\d.]+)".*?busStop="([^"]+)"', l)
    if m and m.group(1) in vdep: offs[(m.group(1).rsplit('.', 1)[0], m.group(3))].append(float(m.group(2)) - vdep[m.group(1)])
C = []  # (출발, 도착, 출발정류장, 도착정류장, 차, 노선)
for v, r, d, L in veh:
    st = route_stops.get(r, []); o = [statistics.median(offs[(r, s)]) if (r, s) in offs else None for s in st]
    k = [i for i, x in enumerate(o) if x is not None]
    for a, b in zip(k, k[1:]):
        if o[b] > o[a]: C.append((d + o[a] + 20, d + o[b], st[a], st[b], v, L))
C.sort(); CDEP = [c[0] for c in C]
print('연결', len(C), '차', len(veh), flush=True)

def csa(src, dst, t0, speed, foot):
    INF = 1e18; arr = {src: t0}; ready = {src: t0}; how = {}; boarded = {}
    for nb, dd in foot.get(src, ()):
        t = t0 + dd * 1.3 / speed
        if t < arr.get(nb, INF): arr[nb] = ready[nb] = t; how[nb] = ('walk', src)
    for i in range(bisect.bisect_left(CDEP, t0), len(C)):
        dep, ar, a, b, v, L = C[i]
        if dep > arr.get(dst, INF) or dep > t0 + 4 * 3600: break
        if v not in boarded:
            if ready.get(a, INF) > dep: continue
            boarded[v] = a
        if ar < arr.get(b, INF):
            arr[b] = ar; ready[b] = ar + 180; how[b] = ('ride', boarded[v], L)
            for nb, dd in foot.get(b, ()):
                t = ar + dd * 1.3 / speed
                if t < arr.get(nb, INF): arr[nb] = ready[nb] = t; how[nb] = ('walk', b)
    if dst not in how: return None, None
    legs, s = [], dst
    while s != src:
        h = how[s]; legs.append((h[0], h[1], s, h[2] if h[0] == 'ride' else None)); s = h[1]
    return legs[::-1], arr[dst]

# ---- 실행
os.makedirs(OUT, exist_ok=True)
traci.start(['sumo'] + SARGS)
stops = traci.busstop.getIDList()
pos = {s: traci.simulation.convert2D(traci.lane.getEdgeID(traci.busstop.getLaneID(s)), (traci.busstop.getStartPos(s) + traci.busstop.getEndPos(s)) / 2) for s in stops}
edge = {s: traci.lane.getEdgeID(traci.busstop.getLaneID(s)) for s in stops}
grid = collections.defaultdict(list)
for s, (x, y) in pos.items(): grid[(int(x // 300), int(y // 300))].append(s)
foot = {s: [(k, math.dist(pos[k], (x, y))) for gx in (-1, 0, 1) for gy in (-1, 0, 1) for k in grid[(int(x // 300) + gx, int(y // 300) + gy)]
            if k != s and not k.startswith('ts_') and math.dist(pos[k], (x, y)) <= 300] for s, (x, y) in pos.items() if not s.startswith('ts_')}
# shortcut: 철도역(ts_)은 선로 위라 TraCI로 걷는 길을 못 만들어 걸어서 갈아타기에서 뺌(같은 역 안 환승만), 버스<->철도 도보 환승이 필요하면 접근로 간선으로 확장
bad = set()  # 실제로 걷는 길이 없는 정류장 쌍
print('정류장', len(stops), flush=True)
CAR = float(os.environ.get('CAR', 180)); nrm = 0
rmlog = open(OUT + '/removed.csv', 'a', encoding='utf-8'); rmlog.write('time,vehicle,lane,waiting\n')
log = open(OUT + '/replan.csv', 'a', encoding='utf-8'); log.write('time,person,stop,old_lines,new_legs,est_arrival\n')
seen, tries = {}, collections.Counter(); nre = nfail = 0
t = traci.simulation.getTime(); END = float(SARGS[SARGS.index('--end') + 1])
while t < END and traci.simulation.getMinExpectedNumber() > 0:
    t += 60; traci.simulationStep(t)
    for v in traci.vehicle.getIDList():
        if not v.startswith('h'): continue  # 승용차(h..)만, 버스·철도 제외
        w = traci.vehicle.getWaitingTime(v)
        if w >= CAR:
            rmlog.write(f'{t:.0f},{v},{traci.vehicle.getLaneID(v)},{w:.0f}\n'); traci.vehicle.remove(v); nrm += 1
    now = {}
    for s in stops:
        for p in traci.busstop.getPersonIDs(s): now[p] = s
    seen = {p: (s, seen[p][1] if p in seen and seen[p][0] == s else t) for p, s in now.items()}
    for p, (s, t1) in seen.items():
        if t - t1 < WAIT or tries[p] >= 2: continue
        tries[p] += 1
        try:
            n = traci.person.getRemainingStages(p); stg = [traci.person.getStage(p, k) for k in range(n)]
            if stg[0].type != 3: continue  # 지금 차를 기다리는 중일 때만
            last = max(k for k in range(n) if stg[k].type == 3); dst = stg[last].destStop
            old = stg[0].line
            sp = 0.9 if traci.person.getTypeID(p) == 'elderly' else 1.2
            for _ in range(4):  # 걷는 길이 없는 환승이 나오면 그 쌍을 빼고 다시 탐색
                ft = {a: [(b, d) for b, d in v if (a, b) not in bad] for a, v in foot.items()}
                legs, eta = csa(s, dst, t, sp, ft)
                if not legs: break
                walks, miss = {}, None  # 바꾸기 전에 걷는 길을 모두 먼저 찾음: 못 찾으면 아무것도 안 바꿈
                for kind, a, b, L in legs + [('walk', stg[k].edges[0], stg[k].edges[-1], k) for k in range(last + 1, n) if stg[k].type == 2]:
                    if kind != 'walk': continue
                    e0, e1 = (edge[a], edge[b]) if L is None else (a, b)
                    r = [e for w in traci.simulation.findIntermodalRoute(e0, e1) for e in w.edges]
                    if not r: miss = (a, b); break
                    walks[(a, b)] = [e for i, e in enumerate(r) if i == 0 or e != r[i - 1]]
                if miss is None: break
                bad.add(miss); legs = None
            if not legs or (len(legs) == 1 and legs[0][0] == 'ride' and legs[0][3] in old.split()):
                nfail += 1; continue
            if sum(k == 'ride' for k, *_ in legs) > 3: nfail += 1; continue  # 환승 3번 넘는 경로는 안 씀(계속 기다림)
            if any(stg[k].type not in (2, 3) for k in range(last + 1, n)): nfail += 1; continue
            for k in range(n - 1, 0, -1): traci.person.removeStage(p, k)
            traci.person.appendWaitingStage(p, 0, 'replan', s)
            for kind, a, b, L in legs:
                if kind == 'ride': traci.person.appendDrivingStage(p, edge[b], L, b)
                else: traci.person.appendWalkingStage(p, walks[(a, b)], (traci.busstop.getStartPos(b) + traci.busstop.getEndPos(b)) / 2, stopID=b)
            for k in range(last + 1, n):
                g = stg[k]
                if g.type == 3: traci.person.appendDrivingStage(p, g.edges[-1], g.line, g.destStop)
                else:
                    L = traci.lane.getLength(g.edges[-1] + '_0')
                    traci.person.appendWalkingStage(p, walks[(g.edges[0], g.edges[-1])], min(max(g.arrivalPos, 0), L), stopID=g.destStop)
            traci.person.removeStage(p, 0)
            nre += 1; seen[p] = (None, t)
            log.write(f'{t:.0f},{p},{s},{old},{"|".join((L or "walk") + ":" + b for _, a, b, L in legs)},{eta:.0f}\n')
        except traci.TraCIException as e:
            nfail += 1; print('재탐색 실패', p, e, flush=True)
    if int(t) % 3600 == 0: print(f'{t/3600:.0f}시 재탐색 {nre} 못찾음 {nfail} 승용차 제거 {nrm}', flush=True); log.flush(); rmlog.flush()
traci.close(); log.close(); rmlog.close(); print('끝 재탐색', nre, '못찾음', nfail, '승용차 제거', nrm)
