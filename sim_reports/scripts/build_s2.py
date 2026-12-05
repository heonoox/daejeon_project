# ② 시간표·정류장 시각 만들기: ① 시간표(schedule_weekday_day_norr_cap57) + 감차 4개 노선 + 지선 2개(feeders_final.rou.xml)
#  감차: 팀 확정안(감차안_확정.md) 배차 201 8→9분, 106 11→13, 605 11→13, 706 15→17분.
#   SUMO 시간표의 실제 배차는 팀 표와 조금 달라(201 9분, 605 12분, 706 16분 등) 운행 횟수를 같은 비율(옛 배차÷새 배차)로 줄이고,
#   첫차·막차와 시간대별 모양은 그대로 두도록 원래 출발시각 곡선에서 고르게 다시 뽑음.
#  정류장 시각: ① stop_offsets.json(노선|정류장 → 출발 뒤 걸린 시간, t69a3c 실측 중앙값) + 지선은 빈 도로 SUMO 시험의 걸린 시간
# 사용: python3 build_s2.py <① 시간표> <feeders_final.rou.xml> <stop_offsets.json> <지선 시험 stops.xml> <출력 폴더>
import re, sys, json, collections, statistics
SCH, FEED, OFFS, FTEST, OUT = sys.argv[1:6]
CUT = {'30300051': ('201', 8, 9), '30300041': ('106', 11, 13), '30300072': ('605', 11, 13), '30300090': ('706', 15, 17)}
src = open(SCH, encoding='utf-8').read()
head, body = src.split('<vehicle', 1)[0], src
veh = re.findall(r'(    <vehicle id="([^"]+)"[^>]*depart="(\d+)"[^>]*/>)', src)
tail = src.rsplit('/>', 1)[1]  # </routes>
assert tail.strip() == '</routes>', tail[:80]
rep, keep, byroute = {}, [], collections.defaultdict(list)
for line, vid, dep in veh:
    rid = vid.rsplit('.', 1)[0].replace('bus_', '')
    if rid in CUT: byroute[rid].append(int(dep))
    else: keep.append((int(dep), line))
for rid, (no, old, new) in CUT.items():
    t = sorted(byroute[rid]); n = len(t); m = round(n * old / new)
    nt = [round((t[int(x)] + (x - int(x)) * (t[min(int(x) + 1, n - 1)] - t[int(x)])) / 60) * 60 for x in (j * (n - 1) / (m - 1) for j in range(m))]
    assert nt[0] == t[0] and nt[-1] == t[-1] and nt == sorted(nt)
    keep += [(d, '    <vehicle id="bus_%s.%d" type="bus" route="bus_%s" depart="%d" line="bus_%s"/>' % (rid, i, rid, d, rid)) for i, d in enumerate(nt)]
    hw = lambda x: statistics.median(b - a for a, b in zip(x, x[1:])) / 60
    rep[no] = dict(노선=rid, 운행_전=n, 운행_후=m, 줄어듦=n - m, 배차중앙_전=hw(t), 배차중앙_후=hw(nt), 첫차=t[0], 막차=t[-1],
                   시간대별_전=dict(sorted(collections.Counter(x // 3600 for x in t).items())), 시간대별_후=dict(sorted(collections.Counter(x // 3600 for x in nt).items())))
fd = open(FEED, encoding='utf-8').read()
froutes = re.findall(r'    <route id="feeder_.*?</route>', fd, re.S)
fveh = re.findall(r'(    <vehicle id="(feeder_[^"]+)"[^>]*depart="(\d+)"[^>]*/>)', fd)
keep += [(int(d), l) for l, v, d in fveh]
keep.sort(key=lambda x: x[0])  # SUMO는 출발 순서대로 읽음
open(OUT + '/schedule_s2.rou.xml', 'w', encoding='utf-8').write(head + '\n'.join(froutes) + '\n' + '\n'.join(l for _, l in keep) + '\n</routes>\n')
# 정류장 시각(노선|정류장 → 출발 뒤 걸린 시간): 지선은 시험 실행 중앙값
OM = json.load(open(OFFS, encoding='utf-8'))
fdep = {v: int(d) for l, v, d in fveh}
fo = collections.defaultdict(list)
for m in re.finditer(r'<stopinfo id="(feeder_[^"]+)"[^>]*started="([\d.]+)"[^>]*busStop="([^"]+)"', open(FTEST, encoding='utf-8').read()):
    v, st, bs = m.groups(); fo['%s|%s' % (v.rsplit('.', 1)[0], bs)].append(float(st) - fdep[v])
for k, v in fo.items(): OM[k] = statistics.median(v)
json.dump(OM, open(OUT + '/stop_offsets_s2.json', 'w', encoding='utf-8'))
dep = {}
for d, l in keep:
    m = re.search(r'id="([^"]+)"[^>]*line="([^"]+)"', l); dep[m.group(1)] = (d, m.group(2))
byline = collections.defaultdict(list)
for v, (d, L) in dep.items(): byline[L].append(d)
T = {}
for k, o in OM.items():
    L, bs = k.split('|')
    if L in byline: T['%s|%s' % (bs, L)] = sorted(d + o for d in byline[L])
json.dump(T, open(OUT + '/stop_times_s2.json', 'w'))
rep['지선'] = dict(노선=4, 운행=len(fveh), 정류장시각=len(fo))
rep['전체_운행'] = dict(전=len(veh), 후=len(keep))
json.dump(rep, open(OUT + '/s2_schedule_report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(rep, ensure_ascii=False, indent=1))
