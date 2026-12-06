# ① 결과 점검: (A) 버스 정류장 도착시각이 실측 속도로 계산한 도착시각과 시간대별로 맞는지
#              (B) 노선·시간대별 탑승인원과 버스 1대 최대 재차인원이 정적분석(교통카드 수요를 노선에 그대로 실은 값)과 맞는지
# (A) 기준 도착시각 = 그 운행이 첫 정류장을 떠난 시각 + 구간마다 (정류장 직선거리 x1.2 / 교통포털 평일 그 시간 평균 실측 속도, 없으면 18km/h) + 정차 20초
#     -> 정적분석이 버스 시간을 계산한 방식과 같음. 늦음(+)/이름(-) 분포를 시간대별로
# (B) 정적: 승객 파일에서 그 시간에 출발한 승객의 탑승을 처음 적힌 노선에 실음(static_analysis.loads와 같은 방식)
#     SUMO: stop-output의 loadedPersons(실제 탄 사람), 재차 = initialPersons + loaded - unloaded 의 운행별 최대
# 사용: python3 s1_check.py stops.xml persons.rou.xml schedule.rou.xml 결과.json
import re, json, sys, math, statistics, collections
STOPS, PERS, SCHED, OUTJ = sys.argv[1:5]  # STOPS는 쉼표로 여러 파일(이어 돌린 실행)
D = '/home/user/daejeon_project/public/data/bus/'
G = {f['properties']['stopId']: f for f in json.load(open(D + 'bus_stops.geojson'))['features']}
N2S = {'stop_' + f['properties']['nodeId']: sid for sid, f in G.items()}
SPD = json.load(open(D + 'route_segment_speed.json'))['routes']
NO = {'bus_' + r['routeId']: r['routeNo'] for r in json.load(open(D + 'bus_route_list.json'))['routes']}
def xy(sid): lo, la = G[sid]['geometry']['coordinates'][:2]; return lo * 89600, la * 110540

sch = open(SCHED, encoding='utf-8').read()
RS = {rid: re.findall(r'(?:busStop|trainStop)="([^"]+)"', body) for rid, body in re.findall(r'<route id="([^"]+)" edges="[^"]+">(.*?)</route>', sch, re.S)}
VD = {v: (r, float(d)) for v, r, d in re.findall(r'<vehicle id="([^"]+)"[^>]*route="([^"]+)" depart="([\d.]+)"', sch)}
perhour = collections.Counter((r, int(d // 3600)) for r, d in VD.values())  # 시간당 운행 수

ev = collections.defaultdict(list)  # 운행 -> [(도착, 출발, 정류장, 차에 있던, 탄, 내린)]
import itertools
for l in itertools.chain(*(open(f, encoding='utf-8') for f in STOPS.split(','))):
    if '<stopinfo' not in l or 'id="bus_' not in l: continue
    if 'unloadedPersons=' not in l or 'started=' not in l: continue  # 쓰는 중인 마지막 줄 등 잘린 줄
    g = lambda k: re.search(k + r'="([^"]*)"', l).group(1)
    ev[g('id')].append((float(g('started')), float(g('ended')), g('busStop'), int(g('initialPersons')), int(g('loadedPersons')), int(g('unloadedPersons'))))

# (A) 정시성
delay = collections.defaultdict(list); line_delay = collections.defaultdict(list)
for v, E in ev.items():
    r = VD[v][0]; rid = r[4:]; segs = SPD.get(rid, {}).get('segments', {}); S = RS[r]
    t_ref = E[0][1]; prev = E[0][2]; ok = True
    for (a, b, s, *_) in E[1:]:
        if s not in S or prev not in S or S.index(s) != S.index(prev) + 1: ok = False  # 정류장을 건너뛰었으면 그 운행의 이후는 비교 안 함
        A_, B_ = N2S.get(prev), N2S.get(s)
        w = segs.get(f'{A_}>{B_}', {}).get('평일') if A_ and B_ else None
        if not ok or not A_ or not B_: break
        hh = f'{int(t_ref // 3600):02d}'; sp = statistics.mean([w[k] for k in (w or {}) if k.startswith(hh) and w[k]] or [18.0])  # 정적분석과 같음: 그 시간 평균, 없으면 18km/h
        t_ref += math.dist(xy(A_), xy(B_)) * 1.2 / (max(sp, 5) / 3.6)
        d = (a - t_ref) / 60; delay[int(a // 3600)].append(d); line_delay[(r, int(E[0][1] // 3600))].append(d)
        t_ref += 20; prev = s
A = {}
for h in sorted(delay):
    x = delay[h]
    A[f'{h:02d}'] = dict(정류장도착=len(x), 늦음중앙값분=round(statistics.median(x), 1), 가운데절반=[round(q, 1) for q in statistics.quantiles(x, n=4)[::2]],
                        within5=round(sum(abs(d) <= 5 for d in x) / len(x) * 100, 1), late10=round(sum(d > 10 for d in x) / len(x) * 100, 1))
worst = sorted(((statistics.median(x), r, h) for (r, h), x in line_delay.items() if len(x) >= 20 and 7 <= h <= 9), reverse=True)[:8]

# (B) 탑승
dem = collections.Counter(); dseg = collections.Counter(); sim = collections.Counter(); simmax = collections.defaultdict(list)
for m in re.finditer(r'<person [^>]*depart="([\d.]+)"[^>]*>(.*?)</person>', open(PERS, encoding='utf-8').read(), re.S):
    H = int(float(m.group(1)) // 3600); here = None
    for el in re.findall(r'<(?:stop|walk|ride)[^>]*/>', m.group(2)):
        rr = re.search(r'<ride busStop="([^"]+)" lines="([^"]+)"', el)
        if rr and here:
            L = rr.group(2).split()[0]
            if L.startswith('bus_'):
                dem[(L, H)] += 1
                S = RS.get(L, [])
                if here in S and rr.group(1) in S:
                    for k in range(S.index(here), S.index(rr.group(1))): dseg[(L, H, k)] += 1
        b = re.search(r'busStop="([^"]+)"', el)
        if b: here = b.group(1)
for v, E in ev.items():
    r = VD[v][0]
    for (a, b, s, ini, lo, un) in E: sim[(r, int(a // 3600))] += lo
    simmax[(r, int(E[0][1] // 3600))].append(max(ini + lo - un for (a, b, s, ini, lo, un) in E))
hours = sorted({h for _, h in sim})
B = {}
for h in hours:
    d = sum(v for (L, hh), v in dem.items() if hh == h); s = sum(v for (L, hh), v in sim.items() if hh == h)
    B[f'{h:02d}'] = dict(정적_탑승=d, SUMO_탑승=s, 비율=round(s / d, 2) if d else None)
peak = {}
for L, no in (('bus_30300037', '102'), ('bus_30300072', '605')):
    for h in (7, 8, 9):
        segmax = max((v for (r, hh, k), v in dseg.items() if r == L and hh == h), default=0)
        peak[f'{no} {h:02d}시'] = dict(정적_1대최대=round(segmax / max(perhour[(L, h)], 1)), SUMO_1대최대_중앙값=statistics.median(simmax[(L, h)]) if simmax[(L, h)] else None,
                                     SUMO_1대최대=max(simmax[(L, h)], default=None), 운행=perhour[(L, h)], 정적_탑승=dem[(L, h)], SUMO_탑승=sim[(L, h)])
full = {f'{h:02d}': sum(m >= 57 for (r, hh), x in simmax.items() if hh == h for m in x) for h in hours}
out = dict(A_정시성_시간대별=A, A_출근시간_가장늦은노선=[(NO.get(r, r), h, round(m, 1)) for m, r, h in worst], B_탑승_시간대별=B, B_102_605_만차=peak, B_57명꽉찬운행수=full)
json.dump(out, open(OUTJ, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
