# 실행 중인(또는 끝난) SUMO 결과 폴더에서 시(時)별 수치를 평균 없이 표로: 차량·승객 집계는 정각 값, 나머지는 그 1시간 동안의 수
# 사용: python3 hourly_log.py <이름> <결과 폴더>[:시작초][,<이어 돌린 폴더>[:시작초]...]   (폴더마다 맡은 시간은 다음 폴더 시작 전까지)
import sys, re, gzip, csv, collections, os
NAME = sys.argv[1]
DIRS = [x.rsplit(':', 1)[0] if re.search(r':\d+$', x) else x for x in sys.argv[2].split(',')]
FIX = [float(x.rsplit(':', 1)[1]) if re.search(r':\d+$', x) else None for x in sys.argv[2].split(',')]   # 폴더:시작초 로 맡을 시간을 정할 수 있음(합칠 때와 같게)
CUT = ('bus_30300051', 'bus_30300041', 'bus_30300072', 'bus_30300090')
def lines(p):
    if not os.path.exists(p): return
    try:
        for l in (gzip.open if p.endswith('.gz') else open)(p, 'rt', encoding='utf-8', errors='ignore'): yield l
    except (EOFError, OSError): return
H = collections.defaultdict(dict); C = collections.defaultdict(collections.Counter)
starts = []
for d in DIRS:
    t0 = None
    for l in lines(d + '/summary.xml'):
        m = re.search(r'<step time="([\d.]+)"', l)
        if m: t0 = float(m.group(1)); break
    starts.append(FIX[len(starts)] if FIX[len(starts)] is not None else (t0 if t0 is not None else 1e9))
def owner(t):  # 그 시각을 맡은 폴더 번호
    k = 0
    for i, s in enumerate(starts):
        if t >= s: k = i
    return k
for k, d in enumerate(DIRS):
    for l in lines(d + '/summary.xml'):
        if '<step ' not in l: continue
        g = dict(re.findall(r'(\w+)="([^"]*)"', l)); t = float(g['time'])
        if t % 3600 == 0 and owner(t) == k: H[int(t // 3600)].update(차량=g['running'], 정체=g['halting'], 순간이동누적=g['teleports'])
    for l in lines(d + '/person_summary.xml.gz') if os.path.exists(d + '/person_summary.xml.gz') else lines(d + '/person_summary.xml'):
        if '<step ' not in l: continue
        g = dict(re.findall(r'(\w+)="([^"]*)"', l)); t = float(g['time'])
        if t % 3600 == 0 and owner(t) == k: H[int(t // 3600)].update(대기=g['waitingForRide'], 탑승중=g['riding'], 걷기=g['walking'])
    for f, key in (('replan.csv', '재탐색'), ('person_removed.csv', '뺀승객'), ('removed.csv', '뺀승용차'), ('bus_rescue.csv', '버스구하기')):
        if not os.path.exists(d + '/' + f): continue
        for r in list(csv.reader(open(d + '/' + f, errors='ignore')))[1:]:
            try: t = float(r[0])
            except (ValueError, IndexError): continue
            if owner(t) == k: C[int(t // 3600)][key] += 1
    trip = collections.defaultdict(list)
    for l in lines(d + '/stops.xml.gz'):
        if '<stopinfo' not in l or 'unloadedPersons=' not in l: continue
        g = dict(re.findall(r'(\w+)="([^"]*)"', l)); t = float(g['started'])
        if owner(t) != k: continue
        h = int(t // 3600); v = g['id']; lo = int(g['loadedPersons'])
        if v.startswith('bus_'): C[h]['버스탑승'] += lo
        if v.startswith('feeder_'): C[h]['지선탑승'] += lo
        if v.startswith(CUT): C[h]['감차노선탑승'] += lo
        if 'tram' in v: C[h]['트램탑승'] += lo
        if 'subway' in v: C[h]['지하철탑승'] += lo
        trip[v].append((t, int(g['initialPersons']) + lo - int(g['unloadedPersons'])))
    for v, e in trip.items():
        e.sort(); tf = next((t for t, n in e if n >= 57), None)
        if tf is not None and (v.startswith('bus_') or v.startswith('feeder_')): C[int(tf // 3600)]['만차운행'] += 1
cols = ['차량', '정체', '순간이동누적', '걷기', '대기', '탑승중', '버스탑승', '지선탑승', '감차노선탑승', '트램탑승', '지하철탑승', '만차운행', '재탐색', '뺀승객', '뺀승용차', '버스구하기']
hours = sorted(set(H) | set(C))
out = ['### %s' % NAME, '', '정각 값: 차량·정체·순간이동누적·걷기·대기·탑승중 / 그 1시간 동안 합: 나머지', '', '| 시 | ' + ' | '.join(cols) + ' |', '|' + '---|' * (len(cols) + 1)]
for h in hours:
    out.append('| %02d | ' % h + ' | '.join(str(H[h].get(c, C[h].get(c, ''))) if c in ('차량', '정체', '순간이동누적', '걷기', '대기', '탑승중') else str(C[h].get(c, 0)) for c in cols) + ' |')
print('\n'.join(out))
