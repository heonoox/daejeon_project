# 정적 분석: ① 현재(트램+버스) / ② 지선만 / ③ 지선+트램 시간 맞춤
#  (1) 대상 3개 동 -> 일자리 밀집 동 5곳 출근(08시)·퇴근(18시) 소요시간 (대중교통 최단경로, 배차 기반)
#  (2) 102·605 버스 한 대당 탑승(08시) ① vs ②·③   (3) 트램 구간별 08시 탑승 vs 수송능력
# 사용: python3 static_analysis.py  -> sim_reports/정적분석_출퇴근_혼잡_트램정원.md
import json, math, re, heapq, collections, csv, statistics, os
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
R = '/home/user/daejeon_project'; D = R + '/public/data/'
SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
TEAM = R + '/team/지선시간표_OD_zip/지선시간표_OD/'
J = lambda p: json.load(open(D + p, encoding='utf-8'))
LAT0 = 36.35; KX = 111320 * math.cos(math.radians(LAT0)); KY = 110540
def xy(lon, lat): return (lon * KX, lat * KY)
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
DET = 1.3                    # 직선 -> 실제 걷는 거리
WALK = {'일반': 1.2, '노약자': 0.7}   # m/s (12/4 노약자 0.9->0.7)
ACCESS, XFER = 1000, 300      # 집·목적지까지 걷는 최대거리, 갈아탈 때 최대거리(직선 m)
TRAM_V = 22.06 / 3.6          # 트램 표정속도(정차 포함, 대전시 발표)
FEED_V = 14.4 / 3.6           # 지선 속도(팀 1번 파트 가정)
# ---------- 대중교통망 ----------
stops = {f['properties']['stopId']: xy(*f['geometry']['coordinates']) for f in J('bus/bus_stops.geojson')['features']}
seqs = J('bus/bus_route_stops.json'); RL = {r['routeId']: r for r in J('bus/bus_route_list.json')['routes']}
SPD = J('bus/route_segment_speed.json')['routes']
HW102, HW605 = ('30300037', '30300072')
def bus_routes(case, hh):
    out = []
    for rid, seq in seqs.items():
        r = RL.get(rid)
        if not r or not r.get('intervalMin'): continue
        hw = r['intervalMin']
        if case in (2, 3) and rid == HW102: hw = hw * 12 / 8
        if case in (2, 3) and rid == HW605: hw = hw * 16 / 11
        ids = [s['stopId'] for s in seq if s['stopId'] in stops]
        tt = []
        for a, b in zip(ids, ids[1:]):
            w = SPD.get(rid, {}).get('segments', {}).get(f'{a}>{b}', {}).get('평일', {})
            v = statistics.mean([w[k] for k in w if k.startswith(hh) and w[k]] or [18.0])
            tt.append(dist(stops[a], stops[b]) * 1.2 / (max(v, 5) / 3.6))
        out.append((f'bus{rid}', [('B', s) for s in ids], tt, hw))
    return out
# 지하철: 역간 시간은 공식 offsetFromPanamMin, 첨두 배차 5분(공식 시각표 08시·18시 간격)
SW = sorted(J('subway/daejeon_subway_stations.geojson')['features'], key=lambda f: f['properties']['offsetFromPanamMin'])
for f in SW: stops['S' + f['properties']['stationNo']] = xy(*f['geometry']['coordinates'])
sw_ids = [('S', 'S' + f['properties']['stationNo']) for f in SW]
sw_tt = [(SW[i + 1]['properties']['offsetFromPanamMin'] - SW[i]['properties']['offsetFromPanamMin']) * 60 for i in range(len(SW) - 1)]
# 트램
TS = {f['properties']['stationId']: f for f in J('tram/daejeon_tram_stations.geojson')['features']}
for k, f in TS.items(): stops[f'T{k}'] = xy(*f['geometry']['coordinates'])
def tram_line(ids, hw):
    nodes = [('T', f'T{i}') for i in ids]
    # 선로 길이: 역간 직선 x 1.053 = 본선 33.8km(시뮬레이션 트램 선로와 같은 길이, 처음엔 x1.15로 36.9km였음)
    return nodes, [dist(stops[a[1]], stops[b[1]]) * 1.053 / TRAM_V for a, b in zip(nodes, nodes[1:])], hw
MAIN = list(range(201, 241)) + [201]
TRAMS = [('tram_main_cw',) + tram_line(MAIN, 8), ('tram_main_ccw',) + tram_line(MAIN[::-1], 8),
         ('tram_yeonchuk_out',) + tram_line([213, 241, 242, 243, 244], 10.67), ('tram_yeonchuk_in',) + tram_line([244, 243, 242, 241, 213], 10.67),
         ('tram_jinjam_out',) + tram_line([233, 245], 10.67), ('tram_jinjam_in',) + tram_line([245, 233], 10.67)]
# 지선: 팀 시간표(종점 트램역, 편도, 배차). 정류장 순서가 아직 없어서 '대상 동 안 기존 정류장 -> 트램역'을 14.4km/h로 달린다고 근사
FEED = {'내동': ('T238', 16), '산성동': ('T239', 24), '진잠동': ('T233', 24)}
XF_AM = {2: 6, 3: 3}; XF_PM = {'내동': {2: 10, 3: 7}, '산성동': {2: 14, 3: 11}, '진잠동': {2: 14, 3: 11}}  # 팀 환승시간 표(걷기+대기)
# ---------- 동·집계구 ----------
DF = J('population/daejeon_elderly_dong_gu.json')['dong']['features']; DP = [shape(f['geometry']) for f in DF]; tree = STRtree(DP)
def dong_of(pt):
    for i in tree.query(pt):
        if DP[i].contains(pt): return DF[i]['properties']['dong']
POP = J('population/daejeon_population_oa.geojson')['features']; BIZ = {f['properties']['oaCode']: f['properties']['employeeCount'] for f in J('population/daejeon_business_oa.geojson')['features']}
oa = []
for f in POP:
    c = shape(f['geometry']).representative_point(); p = f['properties']
    oa.append((dong_of(c), xy(c.x, c.y), p.get('totalPop') or 0, p.get('elderlyPop') or 0, BIZ.get(p['oaCode'], 0)))
emp = collections.Counter(); ec = collections.defaultdict(lambda: [0, 0, 0])
for d, (x, y), pop, el, e in oa:
    if d and e: emp[d] += e; ec[d][0] += x * e; ec[d][1] += y * e; ec[d][2] += e
JOBS = [(d, (ec[d][0] / ec[d][2], ec[d][1] / ec[d][2]), n) for d, n in emp.most_common(5)]
# ---------- 최단경로 ----------
grid = collections.defaultdict(list)
for k, p in stops.items(): grid[(int(p[0] // 500), int(p[1] // 500))].append(k)
def near(p, r):
    return [(k, dist(p, stops[k])) for gx in range(int(p[0] // 500) - 3, int(p[0] // 500) + 4) for gy in range(int(p[1] // 500) - 3, int(p[1] // 500) + 4)
            for k in grid.get((gx, gy), ()) if dist(p, stops[k]) <= r]
def build(case, hh, origin_dong):
    lines = bus_routes(case, hh) + [('subway_dn', sw_ids, sw_tt, 5), ('subway_up', sw_ids[::-1], sw_tt[::-1], 5)] + TRAMS
    if case in (2, 3):
        term, hw = FEED[origin_dong]
        # shortcut: 지선 정류장 순서가 없어 동 안 기존 정류장마다 트램역까지 직행(도로거리=직선x1.3, 14.4km/h)으로 근사. 순서를 받으면 실제 노선으로 교체
        for k in stops:
            if k[0].isdigit() and dong_of_stop(k) == origin_dong:
                t = dist(stops[k], stops[term]) * 1.3 / FEED_V
                lines.append(('feed_out', [('B', k), ('T', term)], [t], hw)); lines.append(('feed_in', [('T', term), ('B', k)], [t], hw))
    return lines
_dcache = {}
def dong_of_stop(k):
    if k not in _dcache:
        x, y = stops[k]; _dcache[k] = dong_of(Point(x / KX, y / KY))
    return _dcache[k]
def route_old(lines, orig, dest, wv, case, origin_dong, am):
    # 상태: 정류장(stop key) / 노선 위(line, idx). 탑승 대기 = 배차/2. ③은 지선<->트램 환승을 팀 환승시간으로 대체
    INF = 9e9; best = {}; pq = []
    for k, d in near(orig, ACCESS): heapq.heappush(pq, (d * DET / wv, ('S', k), None))
    on = collections.defaultdict(list)
    for li, (nm, nodes, tt, hw) in enumerate(lines):
        for i, (_, k) in enumerate(nodes): on[k].append((li, i))
    destd = dict(near(dest, ACCESS)); res = INF
    while pq:
        t, st, came = heapq.heappop(pq)
        if st in best: continue
        best[st] = t
        if t >= res: break
        if st[0] == 'S':
            k = st[1]
            if k in destd: res = min(res, t + destd[k] * DET / wv)
            for li, i in on[k]:
                nm, nodes, tt, hw = lines[li]
                w = hw * 60 / 2
                if case in (2, 3) and came is not None:
                    fe = lines[came][0].startswith('feed'); tr = nm.startswith('tram')
                    if (fe and tr) or (lines[came][0].startswith('tram') and nm.startswith('feed')):
                        x = XF_AM[case] if am else XF_PM[origin_dong][case]
                        w = x * 60   # 팀 환승시간(걷기 포함)으로 대체
                if i < len(nodes) - 1: heapq.heappush(pq, (t + w, ('R', li, i), li))
            for k2, d in near(stops[k], XFER):
                if k2 != k: heapq.heappush(pq, (t + d * DET / wv, ('S', k2), came))
        else:
            _, li, i = st; nm, nodes, tt, hw = lines[li]
            heapq.heappush(pq, (t, ('S', nodes[i][1]), li))
            if i + 1 < len(nodes): heapq.heappush(pq, (t + tt[i], ('R', li, i + 1), li))
    return res
NB = {k: [(k2, d) for k2, d in near(p, XFER) if k2 != k] for k, p in stops.items()}
def dijkstra(lines, src, wv, case, origin_dong, am):
    on = collections.defaultdict(list)
    for li, (nm, nodes, tt, hw) in enumerate(lines):
        for i, (_, k) in enumerate(nodes): on[k].append((li, i))
    best = {}; bs = {}; pq = [(t, ('S', k), None) for k, t in src]; heapq.heapify(pq)
    while pq:
        t, st, came = heapq.heappop(pq)
        if st in best: continue
        best[st] = t
        if st[0] == 'S':
            k = st[1]; bs.setdefault(k, t)
            for li, i in on[k]:
                nm, nodes, tt, hw = lines[li]
                if i >= len(nodes) - 1: continue
                w = hw * 60 / 2
                if case in (2, 3) and came is not None:
                    a, b = lines[came][0], nm
                    if (a.startswith('feed') and b.startswith('tram')) or (a.startswith('tram') and b.startswith('feed')):
                        w = (XF_AM[case] if am else XF_PM[origin_dong][case]) * 60   # 팀 환승시간(걷기 포함)
                heapq.heappush(pq, (t + w, ('R', li, i), li))
            for k2, d in NB[k]: heapq.heappush(pq, (t + d * DET / wv, ('S', k2), came))
        else:
            _, li, i = st; nm, nodes, tt, hw = lines[li]
            heapq.heappush(pq, (t, ('S', nodes[i][1]), li))
            if i + 1 < len(nodes): heapq.heappush(pq, (t + tt[i], ('R', li, i + 1), li))
    return bs
def cells(dong):
    # 집계구를 400m 칸으로 묶어 출발점 수를 줄임(인구 가중 중심)
    c = collections.defaultdict(lambda: [0, 0, 0, 0])
    for d, (x, y), pop, el, e in oa:
        if d == dong and pop > 0:
            g = c[(int(x // 400), int(y // 400))]; g[0] += x * pop; g[1] += y * pop; g[2] += pop; g[3] += el
    return [((g[0] / g[2], g[1] / g[2]), g[2], g[3]) for g in c.values()]
rows = []
for odong in ('내동', '산성동', '진잠동'):
    O = cells(odong)
    for case in (1, 2, 3):
        for am, hh in ((True, '08'), (False, '18')):
            L = build(case, hh, odong)
            for who in ('일반', '노약자'):
                wv = WALK[who]; tot = []
                if am: T = [dijkstra(L, [(k, d * DET / wv) for k, d in near(p, ACCESS)], wv, case, odong, True) for p, pop, el in O]
                for jd, jp, je in JOBS:
                    eg = near(jp, ACCESS)
                    if am:
                        vals = [(min([T[i][k] + d * DET / wv for k, d in eg if k in T[i]] or [9e9]), (O[i][2] if who == '노약자' else O[i][1])) for i in range(len(O))]
                    else:
                        TB = dijkstra(L, [(k, d * DET / wv) for k, d in eg], wv, case, odong, False)
                        vals = [(min([TB[k] + d * DET / wv for k, d in near(p, ACCESS) if k in TB] or [9e9]), (el if who == '노약자' else pop)) for p, pop, el in O]
                    vals = [(v, w) for v, w in vals if v < 9e8 and w > 0]
                    m = sum(v * w for v, w in vals) / sum(w for v, w in vals) / 60 if vals else float('nan')
                    tot.append((m, je)); rows.append((odong, case, '출근' if am else '퇴근', who, jd, round(m, 1)))
                rows.append((odong, case, '출근' if am else '퇴근', who, '일자리 5곳 평균', round(sum(m * w for m, w in tot) / sum(w for m, w in tot), 1)))
            print(odong, case, hh, 'done', flush=True)
json.dump(rows, open(R + '/sim_reports/static_commute.json', 'w'), ensure_ascii=False)
# ---------- 102·605 혼잡, 트램 정원 (승객 파일, 08시) ----------
sid = {m.group(1): m.group(2) for m in re.finditer(r'<busStop id="([^"]+)"[^>]*>\s*<param key="stopId" value="([^"]+)"', open(SB + '/bus_stops.add.xml', encoding='utf-8').read())}
sch = open(SB + '/sim/schedule_weekday_day.rou.xml', encoding='utf-8').read()
RS = {rid: re.findall(r'(?:busStop|trainStop)="([^"]+)"', body) for rid, body in re.findall(r'<route id="([^"]+)" edges="[^"]+">(.*?)</route>', sch, re.S)}
def buses(path, rid):
    return sum(1 for d in re.findall(r'route="%s" depart="([\d.]+)"' % rid, open(path, encoding='utf-8').read()) if 28800 <= float(d) < 32400)
def loads(path, H=8):
    seg = collections.Counter()
    for m in re.finditer(r'<person [^>]*depart="([\d.]+)"[^>]*>(.*?)</person>', open(path, encoding='utf-8').read(), re.S):
        if int(float(m.group(1)) // 3600) != H: continue
        here = None
        for el in re.findall(r'<(?:stop|walk|ride)[^>]*/>', m.group(2)):
            r = re.search(r'<ride busStop="([^"]+)" lines="([^"]+)"', el)
            if r and here and r.group(2) in RS:
                S = RS[r.group(2)]
                if here in S and r.group(1) in S:
                    i, j = S.index(here), S.index(r.group(1))
                    for k in range(i, j): seg[(r.group(2), k)] += 1
            b = re.search(r'busStop="([^"]+)"', el)
            if b: here = b.group(1)
    return seg
base, s2 = loads(SB + '/sim/persons_weekday_day.rou.xml'), loads(SB + '/sim/persons_s2.rou.xml')
crowd = {}
for rid, no in (('bus_30300037', '102'), ('bus_30300072', '605')):
    nb, n2 = buses(SB + '/sim/schedule_weekday_day.rou.xml', rid), buses(SB + '/sim/schedule_s2.rou.xml', rid)
    mb = max((v for (r, k), v in base.items() if r == rid), default=0); m2 = max((v for (r, k), v in s2.items() if r == rid), default=0)
    tb = sum(v for (r, k), v in base.items() if r == rid); t2 = sum(v for (r, k), v in s2.items() if r == rid)
    crowd[no] = dict(buses_before=nb, buses_after=n2, peak_seg_before=mb, peak_seg_after=m2, per_bus_before=round(mb / max(nb, 1), 1), per_bus_after=round(m2 / max(n2, 1), 1),
                     over57_before=sum(1 for (r, k), v in base.items() if r == rid and v / max(nb, 1) > 57), over57_after=sum(1 for (r, k), v in s2.items() if r == rid and v / max(n2, 1) > 57))
tram = {}
for rid in RS:
    if not rid.startswith('rail_tram2'): continue
    n = buses(SB + '/sim/schedule_weekday_day.rou.xml', rid); cap = n * 225   # 대전트램 공식 승차정원 225인(최대 305인)
    mb = max((v for (r, k), v in base.items() if r == rid), default=0); m2 = max((v for (r, k), v in s2.items() if r == rid), default=0)
    tram[rid] = dict(trams=n, cap=cap, peak_before=mb, peak_after=m2)
BUSCAP = 57   # 시내버스 57인승(12/4 결정, 이전 70)
FEEDCAP = {'내동': 60 / 16 * BUSCAP, '산성동': 60 / 24 * BUSCAP, '진잠동': 60 / 24 * BUSCAP}
json.dump(dict(crowd=crowd, tram=tram, feedcap=FEEDCAP, jobs=[(d, n) for d, p, n in JOBS]), open(R + '/sim_reports/static_crowd_tram.json', 'w'), ensure_ascii=False)
print(crowd); print(tram)
