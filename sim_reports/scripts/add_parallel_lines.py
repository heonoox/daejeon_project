# 승객 버스 탑승에 '같이 탈 수 있는 노선' 추가: 탄 정류장 → 내릴 정류장을 같은 순서로 지나고, 거치는 정류장 수가
# 원래 노선의 1.3배 + 2개 이내인 다른 버스 노선을 lines에 함께 적음 → SUMO에서 먼저 오는(자리 있는) 차를 탐.
# 정원(57명)이 차면 같은 방향 다른 노선으로 가는 실제 행동을 반영. 트램·지하철은 그대로.
# 사용: python3 add_parallel_lines.py <시간표.rou.xml> <승객.rou.xml> <출력 승객.rou.xml>
import re, sys, collections
SCH, PERS, OUT = sys.argv[1:4]
sch = open(SCH, encoding='utf-8').read()
R = {rid: re.findall(r'(?:busStop|trainStop)="([^"]+)"', body) for rid, body in re.findall(r'<route id="([^"]+)"[^>]*>(.*?)</route>', sch, re.S)}
line_of = {m.group(1): m.group(2) for m in re.finditer(r'route="([^"]+)"[^>]*line="([^"]+)"', sch)}
LS = collections.defaultdict(list)
for rid, st in R.items(): LS[line_of.get(rid, rid)].append(st)
stop_lines = collections.defaultdict(set)
for ln, seqs in LS.items():
    for st in seqs:
        for s in st: stop_lines[s].add(ln)
def serves(ln, a, b):
    for st in LS[ln]:
        if a in st and b in st:
            i, j = st.index(a), len(st) - 1 - st[::-1].index(b)
            if i < j: return j - i
    return None
stat = collections.Counter()
def fix(m):
    prev, b, ln = m.group(2), m.group(4), m.group(5)
    if ' ' in ln or not ln.startswith('bus'): return m.group(0)
    stat['버스 탑승'] += 1; base = serves(ln, prev, b)
    if base is None: return m.group(0)
    al = sorted(l for l in stop_lines[prev] & stop_lines[b] if l != ln and l.startswith('bus') and (k := serves(l, prev, b)) is not None and k <= base * 1.3 + 2)
    if not al: return m.group(0)
    stat['대안 추가'] += 1; stat['추가 노선 수'] += len(al)
    return m.group(1) + m.group(3) + f'<ride busStop="{b}" lines="{" ".join([ln] + al)}"'
txt = open(PERS, encoding='utf-8').read()
out = re.sub(r'(<(?:stop|walk|ride)[^>]*busStop="([^"]+)"[^>]*/>)(\s*)<ride busStop="([^"]+)" lines="([^"]+)"', fix, txt)
open(OUT, 'w', encoding='utf-8').write(out)
print(dict(stat), f"| 대안 있는 탑승 {stat['대안 추가'] / stat['버스 탑승'] * 100:.0f}%")
assert out.count('<person ') == txt.count('<person ') and stat['대안 추가'] > 0
