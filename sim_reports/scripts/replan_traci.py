# 정류장에서 30분 넘게 기다린 승객을 다른 노선(환승 포함)으로 다시 경로 탐색해 목적 정류장까지 보냄 (순간이동 대신)
#  - 1분마다 모든 정류장의 대기 승객을 보고, 같은 정류장에서 WAIT초 이상 기다린 승객을 재탐색(1인 최대 2번)
#  - 경로 탐색: 시간표 기반 CSA(가장 빨리 도착). 차 도착시각 = 출발시각 + 그 정류장까지 걸린 시간(A안-3 실행 중앙값)
#    환승: 같은 정류장 3분, 직선 300m 안 다른 버스 정류장은 실제 보행로로 걸어서(foot_paths.json 미리 계산, 600m 이하, 노인 0.7m/s, 그 외 1.2m/s)
#  - 새 경로가 지금 기다리는 노선 그대로면 바꾸지 않음. 찾은 경로는 OUT/replan.csv에 기록
# - 버스가 BUSW초(기본 120: 순간이동 300초 전에 3번 손쓸 수 있게) 넘게 못 움직이면: 가야 할 차로로 못 들어가는 중이면 옆 차로 ±20m 승용차를 빼서 틈을 만들고,
#   맨 앞에서 양보만 하는 중이면 승용차를 무시하고 지나가게 함. 앞차에 막힌 정체는 그대로 둠. OUT/bus_rescue.csv
# - 승용차가 한자리에서 CAR초(기본 180) 넘게 못 움직이면 시뮬레이션에서 뺌(교착 풀기, 버스·철도는 절대 안 뺌). OUT/removed.csv에 기록
# 사용: python3 replan_traci.py OUT WAIT -- <sumo 옵션들>  (환경변수 CAR로 승용차 제거 기준 초)
import sys, os, re, math, json, bisect, statistics, collections, traci
OUT, WAIT = sys.argv[1], float(sys.argv[2]); SARGS = sys.argv[sys.argv.index('--') + 1:]
SB = os.environ.get('SB', '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build')
SCHED = os.environ.get('SCHED', SB + '/sim/schedule_weekday_day_norr_cap57.rou.xml'); REF = SB + '/sim/final/t69a3c/stops.xml'
OFFS = os.environ.get('OFFS')  # PC용: (노선|정류장)->걸린 시간 중앙값을 미리 계산한 json(REF stops.xml 대신)
FOOT = os.environ.get('FOOT', SB + '/sim/foot_paths.json'); SUMO_BIN = os.environ.get('SUMO_BIN', 'sumo')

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
if OFFS:
    OM = json.load(open(OFFS, encoding='utf-8'))
else:
    offs = collections.defaultdict(list)
    for l in open(REF, encoding='utf-8'):
        m = re.search(r'id="([^"]+)".*?started="([\d.]+)".*?busStop="([^"]+)"', l)
        if m and m.group(1) in vdep: offs[(m.group(1).rsplit('.', 1)[0], m.group(3))].append(float(m.group(2)) - vdep[m.group(1)])
    OM = {f'{r}|{s_}': statistics.median(v) for (r, s_), v in offs.items()}
    if os.environ.get('DUMP_OFFS'): json.dump(OM, open(os.environ['DUMP_OFFS'], 'w')); sys.exit(0)
C = []  # (출발, 도착, 출발정류장, 도착정류장, 차, 노선)
for v, r, d, L in veh:
    st = route_stops.get(r, []); o = [OM.get(f'{r}|{s}') for s in st]
    k = [i for i, x in enumerate(o) if x is not None]
    for a, b in zip(k, k[1:]):
        if o[b] > o[a]: C.append((d + o[a] + 20, d + o[b], st[a], st[b], v, L))
C.sort(); CDEP = [c[0] for c in C]
print('연결', len(C), '차', len(veh), flush=True)

def csa(src, dst, t0, speed, foot):
    INF = 1e18; arr = {src: t0}; ready = {src: t0}; how = {}; boarded = {}
    for nb, dd in foot.get(src, ()):
        t = t0 + dd / speed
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
                t = ar + dd / speed
                if t < arr.get(nb, INF): arr[nb] = ready[nb] = t; how[nb] = ('walk', b)
    if dst not in how: return None, None
    legs, s = [], dst
    while s != src:
        h = how[s]; legs.append((h[0], h[1], s, h[2] if h[0] == 'ride' else None)); s = h[1]
    return legs[::-1], arr[dst]

# ---- 실행
os.makedirs(OUT, exist_ok=True)
traci.start([SUMO_BIN] + SARGS)
stops = traci.busstop.getIDList()
edge = {s: traci.lane.getEdgeID(traci.busstop.getLaneID(s)) for s in stops}
FP = json.load(open(FOOT))  # 'a|b' -> [걷는 도로들, 길이m]
foot = collections.defaultdict(list)
edge0 = {s for s in stops if traci.busstop.getStartPos(s) < 1.0}  # 도로 맨 앞(시작 0m)에 붙은 정류장: 이곳으로(에서) 걷게 바꾼 승객 뒤에 SUMO가 세 번 비정상 종료(06:09, 10:04, 10:13)
for k, (es, ln) in FP.items():
    a, b = k.split('|')
    if a not in edge0 and b not in edge0: foot[a].append((b, ln))
print('걸어서 갈아타기에서 뺀 정류장(시작 0m)', len(edge0), flush=True)
NOWALK = bool(os.environ.get('NOWALK'))  # 1이면 재탐색 경로에 걷기를 넣지 않음(같은 정류장 환승만): 걷기를 붙인 재탐색 직후 SUMO 비정상 종료가 반복돼서
if NOWALK: foot = {}
# shortcut: 철도역(ts_)은 선로 위라 걸어서 갈아타기 목록에 없음(같은 역 안 환승만), 버스<->철도 도보 환승이 필요하면 역 접근로로 확장
print('정류장', len(stops), flush=True)
CAR = float(os.environ.get('CAR', 180)); nrm = 0
PWAIT = float(os.environ.get('PWAIT', 2400)); npw = 0
pwlog = open(OUT + '/person_removed.csv', 'a', encoding='utf-8'); pwlog.write('time,person,stop,waited\n')
BUSW = float(os.environ.get('BUSW', 120)); nbs = 0; rescued = set()
bslog = open(OUT + '/bus_rescue.csv', 'a', encoding='utf-8'); bslog.write('time,bus,lane,waiting,kind,cars_removed\n')
rmlog = open(OUT + '/removed.csv', 'a', encoding='utf-8'); rmlog.write('time,vehicle,lane,waiting\n')
log = open(OUT + '/replan.csv', 'a', encoding='utf-8'); log.write('time,person,stop,old_lines,new_legs,est_arrival\n')
seen, tries = {}, collections.Counter(); nre = nfail = 0
SKIP = set(filter(None, os.environ.get('SKIP', '').split(',')))  # 재탐색 뒤 SUMO가 죽은 승객(12/4 pb314221: 06:09 두 번 같은 자리에서 SUMO 비정상 종료)
def reattach():  # 저장본을 불러오면 정류장에서 차를 기다리던 승객이 정류장 대기 명단에서 빠져 버스를 못 탐(12/5 확인: 재시작 직후 탑승 1/3~1/4).
    # 그런 승객의 남은 계획을 같은 내용으로 다시 붙여(정류장 대기 -> 같은 노선 탑승 -> 나머지) 정류장에 다시 세움
    at = collections.defaultdict(list)
    for s in stops: at[traci.busstop.getLaneID(s)].append((traci.busstop.getStartPos(s), traci.busstop.getEndPos(s), s))
    onlist = {p for s in stops for p in traci.busstop.getPersonIDs(s)}
    fixed = skipped = 0
    for p in traci.person.getIDList():
        if p in onlist or traci.person.getVehicle(p): continue
        try:
            n = traci.person.getRemainingStages(p); stg = [traci.person.getStage(p, k) for k in range(n)]
            if stg[0].type != 3: continue
            ln, x = traci.person.getLaneID(p), traci.person.getLanePosition(p)
            cand = [s for a, b, s in at.get(ln, []) if a - 10 <= x <= b + 10]
            if not cand or any((g.type == 2 and not g.edges) or g.type not in (1, 2, 3) for g in stg[1:]): skipped += 1; continue
            for k in range(n - 1, 0, -1): traci.person.removeStage(p, k)
            traci.person.appendWaitingStage(p, 0, 'reattach', cand[0])
            for g in stg:
                if g.type == 3: traci.person.appendDrivingStage(p, edge.get(g.destStop, g.edges[-1] if g.edges else ''), g.line, g.destStop)
                elif g.type == 1: traci.person.appendWaitingStage(p, max(g.travelTime, 0), g.description or 'waiting', g.destStop)
                else: traci.person.appendWalkingStage(p, list(g.edges), min(max(g.arrivalPos, 0), traci.lane.getLength(g.edges[-1] + '_0')), stopID=g.destStop)
            traci.person.removeStage(p, 0); fixed += 1
        except traci.TraCIException as e:
            skipped += 1; print('다시 세우기 실패', p, e, flush=True)
    print(f'저장본 불러온 뒤 정류장에 다시 세운 승객 {fixed}, 못 한 승객 {skipped}, 원래 명단에 있던 승객 {len(onlist)}', flush=True)
if '--load-state' in SARGS and os.environ.get('REATTACH'): reattach()  # 승객 저장판(--save-state.transportables)에선 필요 없음
t = traci.simulation.getTime(); END = float(SARGS[SARGS.index('--end') + 1])
while t < END and traci.simulation.getMinExpectedNumber() > 0:
    t += 60; traci.simulationStep(t); dead = set()  # 이번 분에 뺀 차(같은 목록에서 다시 묻지 않게)
    for v in traci.vehicle.getIDList():
        if v in dead: continue
        if v.startswith(('bus_', 'feeder_')):  # 버스 구하기(② 지선 포함): 순간이동(5분) 전에 BUSW초 넘게 못 움직이면 승용차에 양보 안 함 + 앞·옆 승용차 뺌
            w = traci.vehicle.getWaitingTime(v)
            if w >= BUSW:
                cur = traci.vehicle.getLaneID(v); e = traci.vehicle.getRoadID(v); x = traci.vehicle.getLanePosition(v); gone = set()
                need = any(bl[0] == cur and bl[3] != 0 for bl in traci.vehicle.getBestLanes(v))  # 가야 할 차로가 아님
                ld = traci.vehicle.getLeader(v, 30)
                if need and not e.startswith(':'):  # 차로 변경 실패: 옆 차로의 승용차를 빼서 틈을 만들고 가야 할 차로로 바꾸라고 지시
                    kind = '차로변경'
                    tgt = [int(bl[0].rsplit('_', 1)[1]) for bl in traci.vehicle.getBestLanes(v) if bl[3] == 0 and bl[0].rsplit('_', 1)[0] == e]
                    for ln in range(traci.edge.getLaneNumber(e)):
                        if f'{e}_{ln}' != cur:
                            gone |= {c for c in traci.lane.getLastStepVehicleIDs(f'{e}_{ln}') if c.startswith('h') and -20 <= traci.vehicle.getLanePosition(c) - x <= 20}
                    if tgt:
                        if w >= BUSW + 120: traci.vehicle.setLaneChangeMode(v, 1109)  # 두 번 넘게 실패하면 옆 차를 안 보고 바꿈(기본 1621에서 '남의 간격 존중'만 끔)
                        traci.vehicle.changeLane(v, tgt[0], 60)
                elif ld is None or ld[1] > 15:  # 맨 앞에서 양보만 하는 중: 승용차를 무시하고 지나가게
                    kind = '양보'
                    try: traci.vehicle.setParameter(v, 'junctionModel.ignoreTypes', 'car')
                    except traci.TraCIException: pass
                    traci.vehicle.setSpeedMode(v, 55)  # 교차로 우선권 무시(교차로 안 차 포함, 신호는 지킴), 다시 달리면 31로 되돌림
                    if w >= BUSW + 120: traci.vehicle.setSpeedMode(v, 48); traci.vehicle.setSpeed(v, 4)  # 그래도 못 가면 시속 14km로 밀고 지나감(빨간불은 지킴)
                else:  # 앞차에 막혀 있음: 정체는 손대지 않음. 단 10분 넘게 한자리면 교착으로 보고 앞차를 풀어 줌(앞차가 승용차면 빼고, 버스면 우선권 무시)
                    kind = '정체'
                    if w >= 600:
                        lv = ld[0]
                        if lv.startswith('h'): gone.add(lv); kind = '교착-앞차뺌'
                        elif lv.startswith(('bus_', 'feeder_')):
                            try: traci.vehicle.setParameter(lv, 'junctionModel.ignoreTypes', 'car')
                            except traci.TraCIException: pass
                            traci.vehicle.setSpeedMode(lv, 48); traci.vehicle.setSpeed(lv, 4); rescued.add(lv); kind = '교착-앞버스'
                for c in gone - dead:
                    rmlog.write(f'{t:.0f},{c},{traci.vehicle.getLaneID(c)},bus:{v}\n'); traci.vehicle.remove(c); nrm += 1; dead.add(c)
                if kind != '정체': rescued.add(v); nbs += 1
                bslog.write(f'{t:.0f},{v},{cur},{w:.0f},{kind},{len(gone)}\n'); bslog.flush()
            elif v in rescued and traci.vehicle.getSpeed(v) > 1:
                try: traci.vehicle.setParameter(v, 'junctionModel.ignoreTypes', '')
                except traci.TraCIException: pass
                traci.vehicle.setSpeedMode(v, 31); traci.vehicle.setSpeed(v, -1); traci.vehicle.setLaneChangeMode(v, 1621); rescued.discard(v)
            continue
        if not v.startswith('h'): continue  # 승용차(h..)만, 버스·철도 제외
        w = traci.vehicle.getWaitingTime(v)
        if w >= CAR:
            rmlog.write(f'{t:.0f},{v},{traci.vehicle.getLaneID(v)},{w:.0f}\n'); traci.vehicle.remove(v); nrm += 1; dead.add(v)
    now = {}
    for s in stops:
        for p in traci.busstop.getPersonIDs(s): now[p] = s
    seen = {p: (s, seen[p][1] if p in seen and seen[p][0] == s else t) for p, s in now.items()}
    for p, (s, t1) in list(seen.items()):  # PWAIT초 넘게 한 정류장에서 기다린 승객은 뺌(SUMO 승객 순간이동은 경로 계산기를 새로 만들다 메모리 오류를 내서 끔)
        if t - t1 >= PWAIT:
            try: traci.person.remove(p); pwlog.write(f'{t:.0f},{p},{s},{t - t1:.0f}\n'); npw += 1; del seen[p]
            except traci.TraCIException: pass
    for p, (s, t1) in seen.items():
        if t - t1 < WAIT or tries[p] >= 2 or p in SKIP: continue
        tries[p] += 1
        try:
            n = traci.person.getRemainingStages(p); stg = [traci.person.getStage(p, k) for k in range(n)]
            if stg[0].type != 3: continue  # 지금 차를 기다리는 중일 때만
            last = max(k for k in range(n) if stg[k].type == 3); dst = stg[last].destStop
            old = stg[0].line
            sp = 0.7 if traci.person.getTypeID(p) == 'elderly' else 1.2
            legs, eta = csa(s, dst, t, sp, foot)
            if not legs or (len(legs) == 1 and legs[0][0] == 'ride' and legs[0][3] in old.split()):
                nfail += 1; continue
            if sum(k == 'ride' for k, *_ in legs) > 3: nfail += 1; continue  # 환승 3번 넘는 경로는 안 씀(계속 기다림)
            if any(stg[k].type != 2 or not stg[k].edges for k in range(last + 1, n)) or (NOWALK and n > last + 1): nfail += 1; continue  # NOWALK면 마지막 탑승 뒤 걷기가 있는 승객도 안 바꿈  # 마지막 탑승 뒤는 걷기만, 길이 정해진 것만
            for k in range(n - 1, 0, -1): traci.person.removeStage(p, k)
            traci.person.appendWaitingStage(p, 0, 'replan', s)
            for kind, a, b, L in legs:
                if kind == 'ride': traci.person.appendDrivingStage(p, edge[b], L, b)
                else: traci.person.appendWalkingStage(p, FP[f'{a}|{b}'][0], (traci.busstop.getStartPos(b) + traci.busstop.getEndPos(b)) / 2, stopID=b)
            for k in range(last + 1, n):  # 마지막 탑승 뒤 걷기는 원래 길 그대로
                g = stg[k]; Lg = traci.lane.getLength(g.edges[-1] + '_0')
                traci.person.appendWalkingStage(p, list(g.edges), min(max(g.arrivalPos, 0), Lg), stopID=g.destStop)
            traci.person.removeStage(p, 0)
            nre += 1; seen[p] = (None, t)
            log.write(f'{t:.0f},{p},{s},{old},{"|".join((L or "walk") + ":" + b for _, a, b, L in legs)},{eta:.0f}\n')
        except traci.TraCIException as e:
            nfail += 1; print('재탐색 실패', p, e, flush=True)
    if int(t) % 3600 == 0: print(f'{t/3600:.0f}시 재탐색 {nre} 못찾음 {nfail} 승용차 제거 {nrm} 버스 구함 {nbs} 오래 기다려 뺀 승객 {npw}', flush=True); log.flush(); rmlog.flush(); bslog.flush(); pwlog.flush()
traci.close(); log.close(); rmlog.close(); print('끝 재탐색', nre, '못찾음', nfail, '승용차 제거', nrm)
