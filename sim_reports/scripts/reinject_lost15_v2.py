# ② 15:00 재시작으로 빠진 승객을 15:00 상태 그대로 다시 넣는 승객 파일 (버스별 인원까지 맞춤)
#  1) 15:00에 차 안 인원(정확): 끊긴 실행(s2c_1) 정류장 기록에서 차마다 15:00 전 마지막 정류장의 (차 안 + 탄 − 내린)
#  2) 그 인원만큼 빠진 승객을 배정: 그 차 노선을 타는 단계가 있고, 탄 정류장이 차의 지금 위치 이전·내릴 정류장이 이후인 승객
#     우선순위: ① 같은 사람 기록상 15:00에 그 노선 버스 안이던 사람 → 그 노선을 다음에 탈 사람(이미 탔다고 봄) 순, 출발이 이른 사람부터
#  3) 배정된 승객: 그 차가 다음에 설 정류장에서 '그 차'(차 번호 지정, 못 타면 같은 노선)를 다시 타고 원래 내릴 곳까지 → 남은 경로
#  4) 배정 안 된 빠진 승객: 다음에 탈 정류장에서 15:00부터 기다림(정류장 대기·걷는 중)
#  새 id = 원래 id + '~15'(환경변수 T0·SUF로 다른 시각에도 씀: 18:00이면 T0=64800 SUF=18, 승객 파일은 쉼표로 여러 개). 노약자 표시(type="elderly")는 원래 승객 그대로
#  2차: 모자란 차는 조건을 넓혀 다시 배정 / 3차: 그래도 모자라면 보충 승객(fill15_, 그 차의 실제 하차 기록 정류장에 내림, 개인 분석에서는 뺌)
#  OFFS=정류장 시각표 json 을 주면 끊긴 실행 정류장 기록이 T0 전에 끝나도(재부팅) 차 위치를 시각표로 앞당겨 씀
#  5) 15:00~15:11에 도착해 끊긴 실행에 기록이 있는 승객은 기록 그대로(탄 차 번호·시각) 넣음
# 사용: python3 reinject_lost15_v2.py <lost15.json> <② 승객 파일> <① tripinfo.xml.gz> <imputed15.csv.gz> <s2c_1 stops.xml.gz> <schedule_s2.rou.xml> <출력 rou.xml> <배정 결과 json> <s2c_1 tripinfo.xml.gz>
import sys, json, re, gzip, csv, collections
LOST, PERS, T1, IMP, STOPS, SCH, OUT, REP = sys.argv[1:9]
import os
T0 = float(os.environ.get('T0', 54000)); SUF = os.environ.get('SUF', '15')   # 다시 넣는 시각(초)·새 id 꼬리표(18:00이면 T0=64800 SUF=18)
def read_all(paths):  # 승객 파일 여러 개(쉼표), .gz 가능
    return ''.join((gzip.open if f.endswith('.gz') else open)(f, 'rt', encoding='utf-8').read() for f in paths.split(','))
base = lambda i: i.split('~')[0]
lost = set(json.load(open(LOST))); lostbase = {base(i) for i in lost}
RS = {rid: re.findall(r'(?:busStop|trainStop)="([^"]+)"', b) for rid, b in re.findall(r'<route id="([^"]+)" edges="[^"]+">(.*?)</route>', open(SCH, encoding='utf-8').read(), re.S)}
VR = dict(re.findall(r'<vehicle id="([^"]+)"[^>]*route="([^"]+)"', open(SCH, encoding='utf-8').read()))
# 1) 차별 15:00 상태
ev = collections.defaultdict(list)
try:
    for l in gzip.open(STOPS, 'rt', encoding='utf-8'):
        if '<stopinfo' not in l or 'unloadedPersons=' not in l: continue
        g = dict(re.findall(r'(\w+)="([^"]*)"', l)); ev[g['id']].append((float(g['started']), g['busStop'], int(g['initialPersons']) + int(g['loadedPersons']) - int(g['unloadedPersons']), int(g['unloadedPersons'])))
except EOFError: pass
veh = {}  # 차 -> (노선 경로 id, 지금까지 선 정류장 수 k, 차 안 인원)
OM = json.load(open(os.environ['OFFS'], encoding='utf-8')) if os.environ.get('OFFS') else None
for v, e in ev.items():
    e.sort(); b = [x for x in e if x[0] <= T0]
    if not b or b[-1][2] <= 0 or v not in VR: continue
    if OM is None:   # 정류장 기록이 T0 뒤까지 있음: T0 뒤 기록이 있어야 운행 중
        if len(b) == len(e): continue
        veh[v] = (VR[v], len(b), b[-1][2]); continue
    # 끊긴 실행 기록이 T0 전에 끝남(18:00 재부팅): 노선 끝까지 안 갔고 마지막 정류장 뒤로 정류장 시각표(OFFS)만큼 더 갔다고 봄
    st = RS.get(VR[v], []); line = v.rsplit('.', 1)[0]; kk = len(b)
    if kk >= len(st) or T0 - b[-1][0] > 3600: continue
    o0 = OM.get('%s|%s' % (line, st[kk - 1]))
    while o0 is not None and kk < len(st) - 1 and OM.get('%s|%s' % (line, st[kk])) is not None and OM['%s|%s' % (line, st[kk])] - o0 <= T0 - b[-1][0]: kk += 1
    veh[v] = (VR[v], kk, b[-1][2])
# 2) 빠진 승객 계획
P = {}
PTXT = read_all(PERS)
for m in re.finditer(r'(<person ([^>]*)>)(.*?)</person>', PTXT, re.S):
    i = re.search(r'id="([^"]+)"', m.group(2)).group(1)
    if i in lost: P[i] = (m.group(1), re.findall(r'<(?:stop|walk|ride) [^>]*/>', m.group(3)))
R1 = collections.defaultdict(list); cur = None
for l in gzip.open(T1, 'rt', encoding='utf-8'):
    if '<personinfo ' in l:
        i = re.search(r' id="([^"]+)"', l).group(1); cur = i if i in lostbase else None
    elif cur and '<ride ' in l:
        g = dict(re.findall(r'(\w+)="([^"]*)"', l)); R1[cur].append((float(g['depart']), float(g['arrival'])))
    elif '</personinfo>' in l: cur = None
imp = {r['id']: r for r in csv.DictReader(gzip.open(IMP, 'rt'))}
T1B = sys.argv[9]   # 끊긴 실행(s2c_1) tripinfo: 15:00 전에 출발해 15:00~15:11에 도착한 승객은 탄 차·시각이 정확히 있음
EXACT = {}          # 승객 -> [(탄 시각, 내린 시각, 차)]
cur = None
try:
    for l in gzip.open(T1B, 'rt', encoding='utf-8'):
        if '<personinfo ' in l:
            g = dict(re.findall(r'(\w+)="([^"]*)"', l)); d, du = float(g['depart']), float(g['duration'])
            cur = g['id'] if d < T0 and du >= 0 and d + du >= T0 else None
            if cur: EXACT[cur] = []
        elif cur and '<ride ' in l:
            g = dict(re.findall(r'(\w+)="([^"]*)"', l)); EXACT[cur].append((float(g['depart']), float(g['arrival']), g.get('vehicle', '')))
        elif '</personinfo>' in l: cur = None
except EOFError: pass
EXACT = {i: r for i, r in EXACT.items() if r}
for m in re.finditer(r'(<person ([^>]*)>)(.*?)</person>', PTXT, re.S):
    i = re.search(r'id="([^"]+)"', m.group(2)).group(1)
    if i in EXACT: P[i] = (m.group(1), re.findall(r'<(?:stop|walk|ride) [^>]*/>', m.group(3)))
def stops_of(els): return [re.search(r'busStop="([^"]+)"', e).group(1) if 'busStop="' in e else None for e in els]
used, assign = set(), {}
exact_wait = {}
for i, rides_ex in EXACT.items():
    tag, els = P[i]; rides = [k for k, e in enumerate(els) if e.startswith('<ride ')]
    if len(rides) != len(rides_ex): continue
    k = next((n for n, (a, b, v) in enumerate(rides_ex) if b > T0), None)
    if k is None: continue
    a, b, v = rides_ex[k]
    if a <= T0 and v in veh:   # 15:00에 그 차 안
        rid, kk, n = veh[v]; used.add(i); assign[i] = (v, rid, kk, rides[k]); continue
    if a > T0: exact_wait[i] = k  # 15:00에 정류장 대기(또는 걷는 중)
cnt_ex = collections.Counter(assign[i][0] for i in assign)
info = {}  # 승객 -> (출발, 단계들, 다음(또는 지금) 탑승 단계 번호, ① 기준 버스 안 여부)
for i, (tag, els) in P.items():
    if i in EXACT: continue
    rides = [k for k, e in enumerate(els) if e.startswith('<ride ')]
    if not rides: continue
    dep = float(re.search(r'depart="([\d.]+)"', tag).group(1)); rt = R1.get(base(i))
    if rt and '~' in i and len(rt) > len(rides): rt = rt[-len(rides):]   # 앞서 다시 넣은 승객(남은 경로만): ① 기록의 뒷부분
    if rt and len(rt) == len(rides) and imp.get(i, {}).get('ln_same') == '1':
        k = next((n for n, (a, b) in enumerate(rt) if b > T0), len(rides) - 1); onb = rt[k][0] <= T0 < rt[k][1]
    else:
        tot = float(imp.get(i, {}).get('duration') or -1); tot = tot if tot > 0 else 1200 + 900 * len(rides)
        k = int(min(max((T0 - dep) / tot, 0), 0.999) * len(rides)); onb = False
    info[i] = (tag, els, rides, k, onb)
for i, k in exact_wait.items():
    tag, els = P[i]; info[i] = (tag, els, [n for n, e in enumerate(els) if e.startswith('<ride ')], k, False)
for i in assign:
    if i in EXACT and i not in info:
        tag, els = P[i]; info[i] = (tag, els, [n for n, e in enumerate(els) if e.startswith('<ride ')], 0, True)
# 배정: 노선별 후보
cand = collections.defaultdict(list)  # 경로 id -> [(우선순위, 출발, 승객, 탑승 단계 번호, 탄 정류장, 내릴 정류장)]
for i, (tag, els, rides, k, onb) in info.items():
    st = stops_of(els)
    for n, ri in enumerate(rides[k:k + 1] if True else rides):
        L = set(re.search(r'lines="([^"]+)"', els[ri]).group(1).split())
        board = next((s for s in reversed(st[:ri]) if s), None); alight = st[ri]
        for rid in L:
            if rid in RS: cand[rid].append((0 if onb else 1, float(re.search(r'depart="([\d.]+)"', tag).group(1)), i, ri, board, alight))
for v, (rid, kk, n) in sorted(veh.items(), key=lambda x: len(cand.get(x[1][0], []))):
    route = RS[rid]; here = route[:kk]
    ok = [c for c in cand.get(rid, []) if c[2] not in used and c[4] in route[:kk] and c[5] in route[kk:]]
    ok.sort(key=lambda c: (c[0], c[1]))
    for c in ok[:max(n - cnt_ex[v], 0)]: used.add(c[2]); assign[c[2]] = (v, rid, kk, c[3])
# 2차: 모자란 차는 조건을 넓힘(다음 탑승이 아니어도 그 노선을 타는 단계가 있고 탄 곳·내릴 곳이 차 위치와 맞는 승객)
filled = collections.Counter(assign[i][0] for i in assign)
for v, (rid, kk, n) in sorted(veh.items(), key=lambda x: x[1][2] - filled[x[0]], reverse=True):
    if filled[v] >= n: continue
    route = RS[rid]
    for i, (tag, els, rides, k, onb) in sorted(info.items(), key=lambda x: x[0]):
        if filled[v] >= n: break
        if i in used or i in EXACT: continue   # 기록이 정확한 승객은 옮기지 않음
        st = stops_of(els)
        for ri in rides[max(k - 1, 0):]:
            L = set(re.search(r'lines="([^"]+)"', els[ri]).group(1).split())
            board = next((s_ for s_ in reversed(st[:ri]) if s_), None)
            if rid in L and board in route[:kk] and st[ri] in route[kk:]:
                used.add(i); assign[i] = (v, rid, kk, ri); filled[v] += 1; break
# 3차: 그래도 모자란 자리는 보충 승객(그 차의 15:00~15:11 실제 하차 기록 정류장에 내림, 기록 뒤는 남은 정류장에 고르게)
fillers = []
for v, (rid, kk, n) in veh.items():
    m = n - filled[v]
    if m <= 0: continue
    route = RS[rid]; e = sorted(ev[v]); rec = [(s_, u) for t_, s_, _, u in e if t_ > T0]
    al = collections.Counter(); left = m
    for s_, u in rec:
        take = min(u, left); al[s_] += take; left -= take
    rest = [s_ for s_ in route[kk + len(rec):]] or [route[-1]]
    for j in range(left): al[rest[j % len(rest)]] += 1
    j = 0
    for s_, c in al.items():
        for _ in range(c):
            fillers.append('<person id="fill' + SUF + '_%s_%d" depart="%d">\n        <stop busStop="%s" duration="0"/>\n        <ride busStop="%s" lines="%s %s"/>\n    </person>' % (v, j, T0, route[kk], s_, v, rid)); j += 1
    filled[v] += m
# 3)·4) 승객 파일
out, st_c, per_v = [], collections.Counter(), collections.defaultdict(lambda: [0, 0])
for i, (tag, els, rides, k, onb) in info.items():
    dep = float(re.search(r'depart="([\d.]+)"', tag).group(1)); new = tag.replace('id="%s"' % i, 'id="%s~%s"' % (base(i), SUF))
    new = re.sub(r'depart="[\d.]+"', 'depart="%d"' % T0, new)
    if i in assign:
        v, rid, kk, ri = assign[i]; nxt = RS[rid][kk]
        lines = re.search(r'lines="([^"]+)"', els[ri]).group(1)
        body = ['<stop busStop="%s" duration="0"/>' % nxt, re.sub(r'lines="[^"]+"', 'lines="%s %s"' % (v, lines), els[ri])] + [e for e in els[ri + 1:] if not e.startswith('<stop ')]
        st_c['차 안(차 번호 지정해 다음 정류장에서 다시 탐)'] += 1; per_v[v][0] += 1; per_v[v][1] += 'type="elderly"' in tag
    else:
        ri = rides[k]; st = stops_of(els); board = next((s for s in reversed(st[:ri]) if s), None)
        if board is None: st_c['출발 정류장 모름(건너뜀)'] += 1; continue
        body = ['<stop busStop="%s" duration="0"/>' % board] + [e for e in els[ri:] if not e.startswith('<stop ')]
        st_c['정류장 대기'] += 1
    out.append(new + '\n        ' + '\n        '.join(body) + '\n    </person>')
out += fillers
open(OUT, 'w', encoding='utf-8').write('<routes>\n' + '\n'.join('    ' + s for s in sorted(out)) + '\n</routes>\n')
need = sum(n for _, _, n in veh.values()); got = sum(x[0] for x in per_v.values())
rep = dict(보충_승객=len(fillers), 기록으로_정확히_넣은_승객=len([i for i in EXACT if i in info]), 그중_차안=sum(1 for i in EXACT if i in assign), 차_15시_운행중_사람탄차=len(veh), 차안_인원_정확=need, 배정된_승객=got, 배정된_노약자=sum(x[1] for x in per_v.values()),
           차별_정확히_채운_차=sum(1 for v, (_, _, n) in veh.items() if per_v[v][0] + sum(1 for f in fillers if 'fill%s_%s_' % (SUF, v) in f) == n), 처리=dict(st_c),
           차별=[dict(차=v, 노선=rid, 차안=n, 배정=per_v[v][0], 보충=n - per_v[v][0] if n > per_v[v][0] else 0, 노약자=per_v[v][1]) for v, (rid, kk, n) in sorted(veh.items())])
json.dump(rep, open(REP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print({k: v for k, v in rep.items() if k != '차별'})
