# 한 실행(이어 돌린 조각 포함)의 결과를 비교용 6개 묶음 표로: 시간마다 따로(하루 평균으로 뭉개지 않음) → md 조각을 stdout으로
#  ① 석교동·산성동 노약자(출발 또는 도착 정류장이 그 동, 추가 노약자 pv_sg·pv_ss 포함) ② 지선 ③ 감차 4개 노선 ④ 트램역 3곳 ⑤ 전체 ⑥ 도로
#  조각 나누기는 merge_runs.py와 같음: stops는 started, edgedata는 interval begin, csv는 time, tripinfo는 도착 시각(마지막 조각은 못 끝난 승객 포함)
#  시간 칸: 승객은 출발 시각, 버스 운행은 첫 정류장 출발 시각, 탑승·하차는 그 정류장 도착 시각, 나머지는 일어난 시각
# 사용: python3 analyze_run.py <폴더:시작:끝,...> <tripinfo:시작:끝,...> <승객 파일(.gz)> <그 실행 시간표> <지선 들어간 시간표(②, 도로 구간용)> [s1_check.py 결과 json]
import sys, re, gzip, csv, json, collections, statistics, os
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
DIRS = [(p.rsplit(':', 2)[0], float(p.rsplit(':', 2)[1]), float(p.rsplit(':', 2)[2])) for p in sys.argv[1].split(',')]
TRIPS = [(p.rsplit(':', 2)[0], float(p.rsplit(':', 2)[1]), float(p.rsplit(':', 2)[2])) for p in sys.argv[2].split(',')]
PERS, SCHED, SCHED2 = sys.argv[3:6]
D = '/home/user/daejeon_project/public/data'
CUT = {'bus_30300051': '201', 'bus_30300041': '106', 'bus_30300072': '605', 'bus_30300090': '706'}
FEED = {'feeder_seokgyo_go': '석교 가는 방향', 'feeder_seokgyo_back': '석교 오는 방향', 'feeder_sanseong_go': '산성 가는 방향', 'feeder_sanseong_back': '산성 오는 방향'}
TRAM = {'보문산공원': ('ts_tr_203_204', 'ts_tr_205_204'), '버드내네거리': ('ts_tr_238_239', 'ts_tr_240_239'), '유천': ('ts_tr_239_240', 'ts_tr_201_240')}
TGT = ('석교동', '산성동')
FULL = 57
def op(f):
    return gzip.open(f, 'rt', encoding='utf-8', errors='replace') if f.endswith('.gz') else open(f, encoding='utf-8', errors='replace')
def lines(f):  # 강제 종료로 끝이 잘린 gz도 읽은 데까지
    if not os.path.exists(f): return
    try:
        for l in op(f): yield l
    except (EOFError, OSError): return
def mine(t, a, b): return a <= t < b
A = lambda l: dict(re.findall(r'(\w+)="([^"]*)"', l))
med = lambda x: round(statistics.median(x), 1) if x else ''
# 정류장 → 동
DF = json.load(open(D + '/population/daejeon_elderly_dong_gu.json'))['dong']['features']
DP = [shape(f['geometry']) for f in DF]; TR = STRtree(DP)
def dong(lon, lat):
    p = Point(lon, lat)
    return next((DF[i]['properties']['dong'] for i in TR.query(p) if DP[i].contains(p)), None)
SDONG = {'stop_' + str(f['properties']['nodeId']): dong(*f['geometry']['coordinates'][:2]) for f in json.load(open(D + '/bus/bus_stops.geojson'))['features']}
TDONG = {str(f['properties']['stationId']): dong(*f['geometry']['coordinates'][:2]) for f in json.load(open(D + '/tram/daejeon_tram_stations.geojson'))['features']}
def stop_dong(s): return TDONG.get(s.rsplit('_', 1)[1]) if s.startswith('ts_') else SDONG.get(s)
# 노선 정류장·구간 도로
def routes(f): return {r: (e.split(), re.findall(r'(?:busStop|trainStop)="([^"]+)"', b)) for r, e, b in re.findall(r'<route id="([^"]+)" edges="([^"]+)">(.*?)</route>', open(f, encoding='utf-8').read(), re.S)}
RS = routes(SCHED); RS2 = routes(SCHED2)
STOPLINES = collections.defaultdict(set)
for r, (_, st) in RS.items():
    for s in st: STOPLINES[s].add(r)
# 승객 파일: 석교·산성 노약자 고르기(출발 또는 도착 정류장이 그 동)
GRP = {}
cur = None
for l in lines(PERS):
    if '<person ' in l: g = A(l); cur = [g['id'], g.get('type') == 'elderly', []]
    elif cur and 'busStop="' in l: cur[2].append(re.search(r'busStop="([^"]+)"', l).group(1))
    elif cur and '</person>' in l:
        i, eld, st = cur; cur = None
        if not eld or not st: continue
        if i.startswith('pv_'): GRP[i] = '석교동' if i.startswith('pv_sg') else '산성동'; continue
        for s in (st[0], st[-1]):
            d = stop_dong(s)
            if d in TGT: GRP[i] = d; break
# 사람 기록(tripinfo)
P = collections.defaultdict(lambda: collections.defaultdict(list))   # 묶음 -> 시 -> 항목
RW = collections.defaultdict(list)   # (노선, 탄 시각의 시) -> 기다린 시간
for k, (f, a, b) in enumerate(TRIPS):
    last = k == len(TRIPS) - 1; cur = None
    for l in lines(f):
        if '<personinfo ' in l: cur = [A(l), []]
        elif cur and '<ride ' in l: cur[1].append(A(l))
        elif cur and '</personinfo>' in l:
            g, rides = cur; cur = None
            dep, dur = float(g['depart']), float(g['duration']); done = not (dur < 0 or g.get('arrival') == '-1')
            arr = dep + dur
            if not (mine(arr, a, b) or (last and arr >= a) or (last and not done)): continue
            if dep < 0: continue   # 끝날 때까지 출발도 못 한 승객(출발 시각 -1)
            h = int(dep // 3600); i = g['id']
            for r in rides:
                if float(r.get('depart', -1)) >= 0: RW[(r['vehicle'].rsplit('.', 1)[0], int(float(r['depart']) // 3600))].append(float(r['waitingTime']) / 60)
            tr = next((float(r['depart']) for r in rides if 'rail_tram' in r['vehicle'] and float(r.get('depart', -1)) >= 0), None)
            rec = (done, dur / 60, float(g.get('waitingTime', 0)) / 60, len(rides), None if tr is None else (tr - dep) / 60)
            P['전체'][h].append(rec)
            if g.get('type') == 'elderly': P['노약자 전체'][h].append(rec)
            if i in GRP: P[GRP[i]][h].append(rec); P['추가 노약자 ' + GRP[i]][h].append(rec) if i.startswith('pv_') else None
# 규칙 기록(csv)
REM = collections.defaultdict(collections.Counter); REMSTOP = collections.defaultdict(collections.Counter); REPL = collections.defaultdict(collections.Counter)
CARREM = collections.defaultdict(collections.Counter)
for d, a, b in DIRS:
    for f, key in (('person_removed.csv', 'p'), ('replan.csv', 'r'), ('removed.csv', 'c')):
        if not os.path.exists(f'{d}/{f}'): continue
        for r in csv.DictReader(open(f'{d}/{f}', errors='ignore')):
            try: t = float(r['time'])
            except (ValueError, TypeError): continue
            if not mine(t, a, b): continue
            h = int(t // 3600)
            if key == 'p':
                REM['전체'][h] += 1; g = GRP.get(r['person'])
                if g: REM[g][h] += 1
                for L in STOPLINES.get(r['stop'], ()): REMSTOP[L][h] += 1
            elif key == 'r':
                for L in r['old_lines'].split(): REPL[L][h] += 1
            else: CARREM['_all'][h] += 1; CARREM[r['lane'].rsplit('_', 1)[0]][h] += 1
# 정류장 기록(stops.xml): 운행별
TRIP = collections.defaultdict(list)
for d, a, b in DIRS:
    for l in lines(f'{d}/stops.xml.gz'):
        if '<stopinfo' not in l or 'unloadedPersons=' not in l: continue
        g = A(l); t = float(g['started'])
        if mine(t, a, b): TRIP[g['id']].append((t, float(g['ended']), g['busStop'], int(g['initialPersons']), int(g['loadedPersons']), int(g['unloadedPersons'])))
BOARD = collections.defaultdict(collections.Counter)   # 노선 -> 시 -> 탄 사람
TS = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))   # 트램역 -> 시 -> [탐, 내림]
TRIPH = collections.defaultdict(lambda: collections.defaultdict(list))   # 노선 -> 첫 정류장 시 -> [(최대 재차, 걸린 분)]
ARRV = collections.defaultdict(list)   # (노선, 정류장) -> 도착 시각들
ST2NAME = {s: n for n, ss in TRAM.items() for s in ss}
for v, E in TRIP.items():
    E.sort(); L = v.rsplit('.', 1)[0]
    for (s, e, bs, ini, lo, un) in E:
        BOARD[L][int(s // 3600)] += lo
        if bs in ST2NAME: x = TS[ST2NAME[bs]][int(s // 3600)]; x[0] += lo; x[1] += un
        if L in FEED or L in CUT: ARRV[(L, bs)].append(s)
    TRIPH[L][int(E[0][0] // 3600)].append((max(ini + lo - un for (_, _, _, ini, lo, un) in E), (E[-1][1] - E[0][0]) / 60))
# 도로(edgedata): 구간 = 시간표 노선의 도로(지선은 ② 시간표에서, ①도 같은 도로로)
CORR = {'석교 지선 도로': set(RS2.get('feeder_seokgyo_go', ([],))[0]) | set(RS2.get('feeder_seokgyo_back', ([],))[0]),
        '산성 지선 도로': set(RS2.get('feeder_sanseong_go', ([],))[0]) | set(RS2.get('feeder_sanseong_back', ([],))[0])}
for L, no in CUT.items(): CORR[no + '번 도로'] = set(RS2.get(L, RS.get(L, ([],)))[0])
SP = collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0, 0.0]))   # 구간 -> 시 -> [속도×초, 초]
SEEN = collections.defaultdict(set)
for d, a, b in DIRS:
    t = None; ok = False
    for l in lines(f'{d}/edgedata.xml'):
        if '<interval ' in l: t = float(A(l)['begin']); ok = mine(t, a, b); continue
        if not ok or '<edge ' not in l or 'speed="' not in l: continue
        g = A(l); e = g['id']; ss = float(g.get('sampledSeconds', 0))
        for c, es in CORR.items():
            if e in es: x = SP[c][int(t // 3600)]; x[0] += float(g['speed']) * ss; x[1] += ss; SEEN[c].add(e)
# ---------- 표 ----------
H = sorted({h for g in P.values() for h in g} | {h for c in BOARD.values() for h in c})
out = []
def table(title, cols, rows, note=''):
    out.extend(['', title, ''] + ([note, ''] if note else []) + ['| 시 | ' + ' | '.join(cols) + ' |', '|' + '---|' * (len(cols) + 1)] + ['| %s | ' % r[0] + ' | '.join(str(x) for x in r[1:]) + ' |' for r in rows])
def prow(g, h):
    x = P[g].get(h, [])
    if not x: return None
    tr = [r[4] for r in x if r[4] is not None]
    return [n for n in (len(x), sum(r[0] for r in x), med([r[1] for r in x if r[0]]), med([r[2] for r in x if r[0]]),
                       sum(r[3] >= 2 for r in x), sum(r[3] for r in x), len(tr), med(tr), REM[g].get(h, 0) if g in REM or g in TGT else '', sum(not r[0] for r in x))]
PC = ['출발', '도착', '걸린 분(중앙)', '기다린 분(중앙)', '갈아탄 사람', '탄 횟수 합', '트램 탄 사람', '트램까지 분(중앙)', '포기(40분 대기로 뺌)', '못 끝남']
def ptable(title, g, note=''):
    rows = [['%02d' % h] + r for h in H if (r := prow(g, h))]
    tot = ['합'] + [sum(r[i - 1] for r in (prow(g, h) for h in H) if r and r[i - 1] != '') if PC[i - 1] in ('출발', '도착', '갈아탄 사람', '탄 횟수 합', '트램 탄 사람', '포기(40분 대기로 뺌)', '못 끝남') else '' for i in range(1, len(PC) + 1)]
    table(title, PC, rows + [tot], note)
out.append('## ① 석교동·산성동 노약자')
for g in TGT: ptable('### %s 노약자 (출발 또는 도착 정류장이 %s, 출발 시각 기준)' % (g, g), g, '걸린 분·기다린 분은 도착한 사람만. 트램까지 분 = 출발부터 트램에 탈 때까지')
for g in TGT:
    if P.get('추가 노약자 ' + g): ptable('### 추가 노약자 %s (가상 대전, 위 표에 포함)' % g, '추가 노약자 ' + g)
out.append('\n## ② 지선')
if any(L in BOARD for L in FEED):
    for L, nm in FEED.items():
        rows = []
        for h in H:
            x = TRIPH[L].get(h, [])
            gaps = [(b - a) / 60 for (LL, s), t in ARRV.items() if LL == L for a, b in zip(sorted(t), sorted(t)[1:]) if int(b // 3600) == h]
            if x or BOARD[L].get(h): rows.append(['%02d' % h, len(x), BOARD[L].get(h, 0), med([m for _, m in x]), med(gaps), round(max(gaps), 1) if gaps else '', max((m for m, _ in x), default=''), sum(m >= FULL for m, _ in x)])
        rows.append(['합', sum(r[1] for r in rows), sum(r[2] for r in rows), '', '', '', '', sum(r[7] for r in rows)])
        table('### %s (%s)' % (nm, L), ['운행', '탄 사람', '한 번 가는 데 분(중앙)', '정류장 실제 간격 분(중앙)', '간격 최대', '최대 재차', '만차(%d명) 운행' % FULL], rows)
    for k, (go, bk, st) in {'석교': ('feeder_seokgyo_go', 'feeder_seokgyo_back', 3626), '산성': ('feeder_sanseong_go', 'feeder_sanseong_back', 2650)}.items():
        out.append('- %s 지선 하루 탄 사람 %d명 (정적 %d명)' % (k, sum(BOARD[go].values()) + sum(BOARD[bk].values()), st))
else: out.append('\n이 실행에는 지선이 없음(①). ②와 비교할 때 지선 도로의 차 속도는 ⑥에 있음.')
out.append('\n## ③ 감차 4개 노선')
for L, no in CUT.items():
    rows = []
    for h in H:
        x = TRIPH[L].get(h, [])
        gaps = [(b - a) / 60 for (LL, s), t in ARRV.items() if LL == L for a, b in zip(sorted(t), sorted(t)[1:]) if int(b // 3600) == h]
        if x or BOARD[L].get(h): rows.append(['%02d' % h, len(x), BOARD[L].get(h, 0), max((m for m, _ in x), default=''), med([m for m, _ in x]), sum(m >= FULL for m, _ in x), med(gaps), med(RW.get((L, h), [])), REMSTOP[L].get(h, 0), REPL[L].get(h, 0)])
    rows.append(['합', sum(r[1] for r in rows), sum(r[2] for r in rows), '', '', sum(r[5] for r in rows), '', '', sum(r[8] for r in rows), sum(r[9] for r in rows)])
    table('### %s번 (%s)' % (no, L), ['운행', '탄 사람', '최대 재차', '운행별 최대 재차(중앙)', '만차(%d명) 운행' % FULL, '정류장 실제 간격 분(중앙)', '기다린 분(중앙)', '이 노선 정류장에서 포기', '이 노선 기다리다 재탐색'], rows,
          '포기 = 이 노선이 서는 정류장에서 40분 기다려 뺀 사람(다른 노선을 기다렸을 수도 있음). 재탐색 = 30분 기다린 뒤 다른 경로로 바꾼 사람 중 원래 이 노선을 기다리던 사람')
out.append('\n## ④ 트램역 3곳 (양방향 합)')
rows = [['%02d' % h] + [x for n in TRAM for x in TS[n].get(h, [0, 0])] for h in H]
rows.append(['합'] + [sum(r[i] for r in rows) for i in range(1, 7)])
table('', [f'{n} {k}' for n in TRAM for k in ('탐', '내림')], rows)
out.append('\n## ⑤ 전체')
ptable('### 모든 승객 (출발 시각 기준)', '전체')
ptable('### 노약자 전체', '노약자 전체')
rows = []
for h in H:
    bus = [m for L, c in TRIPH.items() if L.startswith(('bus_', 'feeder_')) for m, _ in c.get(h, [])]
    rows.append(['%02d' % h, len(bus), sum(c.get(h, 0) for L, c in BOARD.items() if L.startswith(('bus_', 'feeder_'))), sum(c.get(h, 0) for L, c in BOARD.items() if 'tram' in L), sum(c.get(h, 0) for L, c in BOARD.items() if 'subway' in L), sum(m >= FULL for m in bus)])
rows.append(['합'] + [sum(r[i] for r in rows) for i in range(1, 6)])
table('### 차량별 탄 사람·만차', ['버스 운행(지선 포함)', '버스 탄 사람', '트램 탄 사람', '지하철 탄 사람', '만차(%d명) 버스 운행' % FULL], rows)
if len(sys.argv) > 6:
    C = json.load(open(sys.argv[6])); A_, B_ = C['A_정시성_시간대별'], C['B_탑승_시간대별']
    table('### 버스 정시성·정적 대비 탑승 (s1_check.py)', ['정류장 도착 수', '늦음 중앙(분)', '가운데 절반(분)', '5분 안(%)', '10분 넘게 늦음(%)', '정적 버스 탑승', 'SUMO 버스 탑승', 'SUMO÷정적'],
          [[h] + ([A_[h]['정류장도착'], A_[h]['늦음중앙값분'], '%s~%s' % tuple(A_[h]['가운데절반']), A_[h]['within5'], A_[h]['late10']] if h in A_ else [''] * 5) + ([B_[h]['정적_탑승'], B_[h]['SUMO_탑승'], B_[h]['비율']] if h in B_ else [''] * 3) for h in sorted(set(A_) | set(B_))],
          '늦음 = 정류장 도착 시각 − 실측 구간 속도로 계산한 도착 시각(정적분석과 같은 방식)')
out.append('\n## ⑥ 도로')
cs = list(CORR)
rows = [['%02d' % h] + [round(SP[c][h][0] / SP[c][h][1] * 3.6, 1) if SP[c].get(h) and SP[c][h][1] else '' for c in cs] + [sum(CARREM[e].get(h, 0) for e in set().union(*CORR.values())), CARREM['_all'].get(h, 0)] for h in H]
table('### 구간 차 속도(km/h, 차가 있던 시간으로 가중) · 뺀 승용차', [c for c in cs] + ['이 구간들에서 뺀 승용차', '전체 뺀 승용차'], rows,
      '속도를 기록하는 도로(edgedata 목록)와 겹친 도로만: ' + ', '.join('%s %d/%d개' % (c, len(SEEN[c]), len(CORR[c])) for c in cs))
print('\n'.join(out))
