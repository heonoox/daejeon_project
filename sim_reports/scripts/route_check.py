# 네트워크가 바뀐 뒤 모든 노선·경로가 이어지는지 확인: 연속한 두 도로 사이에 그 차종이 갈 수 있는 연결이 있는지
import re, sys, gzip, collections
NET = sys.argv[1]
s = open(NET).read()
# 차로별 허용 차종
allow = {}
for m in re.finditer(r'<lane id="([^"]+)" index="\d+"([^>]*)', s):
    a = m.group(2); al = re.search(r'\sallow="([^"]*)"', a); dis = re.search(r'\sdisallow="([^"]*)"', a)
    allow[m.group(1)] = (set(al.group(1).split()) if al else None, set(dis.group(1).split()) if dis else set())
def ok(lane, vc):
    al, dis = allow.get(lane, (None, set()))
    return (vc in al) if al is not None else (vc not in dis)
CON = collections.defaultdict(set)
for m in re.finditer(r'<connection from="([^":][^"]*)" to="([^"]+)" fromLane="(\d+)" toLane="(\d+)"', s):
    f, t, fl, tl = m.groups(); CON[(f, t)].add((f'{f}_{fl}', f'{t}_{tl}'))
del s
def linked(a, b, vc): return any(ok(x, vc) and ok(y, vc) for x, y in CON.get((a, b), ()))
bad = collections.Counter(); badpairs = collections.defaultdict(set); total = collections.Counter()
sch = open('sim/schedule_weekday_day.rou.xml', encoding='utf-8').read()
for rid, edges in re.findall(r'<route id="([^"]+)" edges="([^"]+)"', sch):
    vc = 'bus' if rid.startswith('bus_') else ('tram' if 'tram' in rid else 'subway')
    E = edges.split(); total['노선(' + vc + ')'] += 1
    br = [(a, b) for a, b in zip(E, E[1:]) if not linked(a, b, vc)]
    if br: bad['노선(' + vc + ')'] += 1; badpairs[rid] |= set(br)
pairs = set()
with gzip.open('sim/final/cars_46cap_vt_24h.rou.xml.gz', 'rt') as f:
    for line in f:
        m = re.search(r'edges="([^"]+)"', line)
        if m: E = m.group(1).split(); pairs |= set(zip(E, E[1:])); total['승용차 경로'] += 1
cb = [p for p in pairs if not linked(p[0], p[1], 'passenger')]
print(NET.split('/')[-1], dict(total), '| 끊긴 노선', dict(bad), '| 승용차 경로에 쓰이는 도로쌍', len(pairs), '중 끊긴 것', len(cb))
for r, p in list(badpairs.items())[:10]: print('  ', r, sorted(p)[:3])
import pickle; pickle.dump((dict(badpairs), cb), open(NET + '.routecheck.pkl', 'wb'))
