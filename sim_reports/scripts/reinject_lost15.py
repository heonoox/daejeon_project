# ② 15:00 재시작으로 빠진 승객(lost15.json)을 15:00 저장본에 다시 넣을 승객 파일로 만듦
#  15:00에 어디 있었나: ① 같은 사람의 탑승 기록(탄 시각·내린 시각, ①·② 경로가 같은 승객)으로 판정
#   - 다음 탑승을 기다리던 중 → 15:00에 그 정류장에서 기다림
#   - 버스 안 → ① 하차 시각에 내릴 정류장에 나타나 남은 경로 이어감(남은 경로가 없으면 넣지 않음 = 그 시각 도착)
#   - 걷는 중 → 걷기 끝 정류장에 ① 다음 탑승 직전 시각에 나타남
#  ① 기록이 없거나 경로가 다른 승객(노약자 일부·추가 노약자): 지나간 시간 ÷ (① 또는 ② 같은 종류 중앙값) 비율로 몇 번째 탑승인지 정함
#  남은 경로는 ② 승객 파일 그대로. 새 id = 원래 id + '~15'(원래 id는 15:00 전 출발이라 SUMO가 건너뜀)
#  버스 안이던 승객은 그 버스가 15:00 뒤 처음 닿을 정류장(① 탄 시각 + 노선 정류장 시각표)에서 같은 노선을 기다리게 넣음(버스 안 인원 유지)
# 사용: python3 reinject_lost15.py <lost15.json> <② 승객 파일> <① tripinfo.xml.gz(08~25시)> <imputed15.csv.gz> <출력 rou.xml> <schedule_s2.rou.xml> <stop_offsets_s2.json>
import sys, json, re, gzip, csv, collections
LOST, PERS, T1, IMP, OUT = sys.argv[1:6]
T0 = 54000.0
lost = set(json.load(open(LOST)))
P = {}
for m in re.finditer(r'(<person ([^>]*)>)(.*?)</person>', open(PERS, encoding='utf-8').read(), re.S):
    i = re.search(r'id="([^"]+)"', m.group(2)).group(1)
    if i in lost: P[i] = (m.group(1), re.findall(r'<(stop|walk|ride) [^>]*/>', m.group(3)), re.findall(r'<(?:stop|walk|ride) [^>]*/>', m.group(3)))
R1 = collections.defaultdict(list)  # ① 같은 사람 탑승 (탄 시각, 내린 시각)
cur = None
for l in gzip.open(T1, 'rt', encoding='utf-8'):
    if '<personinfo ' in l:
        i = re.search(r' id="([^"]+)"', l).group(1); cur = i if i in lost else None
    elif cur and '<ride ' in l:
        g = dict(re.findall(r'(\w+)="([^"]*)"', l)); R1[cur].append((float(g['depart']), float(g['arrival']), g.get('vehicle', '').rsplit('.', 1)[0]))
    elif '</personinfo>' in l: cur = None
imp = {r['id']: r for r in csv.DictReader(gzip.open(IMP, 'rt'))}
SCH, OFFS = sys.argv[6], sys.argv[7]
RS = {rid: re.findall(r'(?:busStop|trainStop)="([^"]+)"', b) for rid, b in re.findall(r'<route id="([^"]+)" edges="[^"]+">(.*?)</route>', open(SCH, encoding='utf-8').read(), re.S)}
OM = json.load(open(OFFS, encoding='utf-8'))
def onboard_stop(line, a, b, board_t):  # 15:00에 그 버스가 막 지나갈 정류장(탄 곳 a ~ 내릴 곳 b 사이)
    st = RS.get(line, []); 
    if a not in st or b not in st: return None
    ia, ib = st.index(a), st.index(b)
    if ib <= ia: return None
    oa = OM.get('%s|%s' % (line, a))
    if oa is None: return None
    for s_ in st[ia + 1:ib + 1]:
        o = OM.get('%s|%s' % (line, s_))
        if o is not None and board_t + (o - oa) >= T0: return s_
    return b
out, st = [], collections.Counter()
for i in sorted(lost):
    tag, kinds, els = P[i]
    rides = [k for k, e in enumerate(els) if kinds[k] == 'ride']
    if not rides: st['탈 버스 없음(건너뜀)'] += 1; continue
    dep = float(re.search(r'depart="([\d.]+)"', tag).group(1))
    rt = R1.get(i)
    same = rt and len(rt) == len(rides) and imp.get(i, {}).get('ln_same') == '1'
    if same:
        k = next((n for n, (a, b, _) in enumerate(rt) if b > T0), None)   # 15:00에 아직 안 끝난 첫 탑승
        if k is None: st['①에선 15:00 전 모두 내림 → 다음 탑승 대기로'] += 1; k = len(rides) - 1; mode, t = 'wait', T0
        elif rt[k][0] <= T0: mode, t = 'ride', rt[k][1]       # 버스 안
        else: mode, t = 'wait', T0                            # 정류장 대기(또는 걷는 중 → 아래에서 시각 조정)
    else:
        tot = float(imp.get(i, {}).get('duration') or -1)
        if tot <= 0: tot = 1200 + 900 * len(rides)   # ①에도 기록 없음: 20분 + 탑승마다 15분(가정)
        fr = min(max((T0 - dep) / tot, 0), 0.999); k = int(fr * len(rides)); mode, t = 'wait', T0
    ri = rides[k]
    if mode == 'ride':
        prev = [e for e in els[:ri] if 'busStop="' in e]
        a = re.search(r'busStop="([^"]+)"', prev[-1]).group(1) if prev else None
        b = re.search(r'busStop="([^"]+)"', els[ri]).group(1)
        nx = onboard_stop(rt[k][2], a, b, rt[k][0]) if a else None
        if nx and nx != b:
            start = nx; rest = els[ri:]; t = T0; mode = 'onbus'
        else:
            if not any(kinds[n] == 'ride' for n in range(ri + 1, len(els))): st['버스 안, 내릴 곳 직전 마지막 탑승 → ① 시각에 도착(넣지 않음)'] += 1; continue
            start = b; rest = els[ri + 1:]
    else:
        prev = [e for e in els[:ri] if 'busStop="' in e]
        start = re.search(r'busStop="([^"]+)"', prev[-1]).group(1) if prev else None
        if start is None: st['출발 정류장 모름(건너뜀)'] += 1; continue
        if same and k > 0 and rt[k - 1][1] > T0: t = rt[k - 1][1]
        rest = els[ri:]
    rest = [e for e in rest if not e.startswith('<stop ')]
    newtag = re.sub(r'depart="[\d.]+"', 'depart="%d"' % max(t, T0), tag).replace('id="%s"' % i, 'id="%s~15"' % i)
    out.append((max(t, T0), newtag + '\n        <stop busStop="%s" duration="0"/>\n        ' % start + '\n        '.join(rest) + '\n    </person>'))
    st[{'ride': '버스 안 → 내릴 정류장에서 이어감', 'onbus': '버스 안 → 15:00 뒤 그 노선 다음 정류장에서 다시 탐', 'wait': '정류장 대기'}[mode] + ('' if same else '(비율로 판정)')] += 1
out.sort(key=lambda x: x[0])
open(OUT, 'w', encoding='utf-8').write('<routes>\n' +  # vType elderly는 ② 승객 파일에 있음(이 파일을 그 뒤에 불러옴)
                                      '\n'.join('    ' + s for _, s in out) + '\n</routes>\n')
print(dict(st), '| 다시 넣는 승객', len(out))
