# 원본(plain) 형태에서 차로 수를 고치되, 원래 연결은 모두 유지(차로 번호만 범위 안으로)하고 늘어난 차로에 연결을 덧붙임
# -> 노선·경로가 쓰던 도로 사이 연결(U턴·회전 포함)이 그대로 남음. 바뀐 교차로의 신호만 새로 만듦
# 사용: build_plain2.py 출력폴더 수정.edg.xml
import re, sys, os, collections
OUT, PATCH = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
P = {e: int(n) for e, n in re.findall(r'<edge id="([^"]+)" numLanes="(\d+)"', open(PATCH).read())}
edg = open('plain40/p.edg.xml').read()
OLD, ENDS = {}, {}
for m in re.finditer(r'<edge id="([^"]+)" from="([^"]+)" to="([^"]+)"[^>]*?numLanes="(\d+)"', edg): OLD[m.group(1)] = int(m.group(4)); ENDS[m.group(1)] = (m.group(2), m.group(3))
assert all(e in OLD for e in P), [e for e in P if e not in OLD][:5]
NEW = dict(OLD); NEW.update(P)
def fix_edge(m):
    e = m.group(1); body = m.group(0)
    if e not in P: return body
    n = P[e]; body = re.sub(r'numLanes="\d+"', f'numLanes="{n}"', body, count=1)
    return re.sub(r'\s*<lane index="(\d+)"[^>]*?(?:/>|>.*?</lane>)', lambda l: '' if int(l.group(1)) >= n else l.group(0), body, flags=re.S)
open(f'{OUT}/p.edg.xml', 'w').write(re.sub(r'<edge id="([^"]+)"[^>]*?(?:/>|>.*?</edge>)', fix_edge, edg, flags=re.S))
con = open('plain40/p.con.xml').read()
# 연결 방향(우회전 r/R 등)은 원래 네트워크에서 가져옴: 늘어난 왼쪽 차로에는 우회전을 주지 않기 위해
DIR = {m.groups()[:4]: m.group(5) for m in re.finditer(r'<connection from="([^":][^"]*)" to="([^"]+)" fromLane="(\d+)" toLane="(\d+)"[^>]*?dir="(\w)"', open('osm_lean_v40.net.xml').read())}
changed_nodes = set(); added = clamped = 0
# 가장 왼쪽 차로가 우회전만 하는 도로는 예외로 우회전도 이어받게 함(안 그러면 늘어난 차로가 어디로도 못 감)
LEFT = collections.defaultdict(set)
for m in re.finditer(r'<connection from="([^"]+)" to="([^"]+)" fromLane="(\d+)" toLane="(\d+)"', con):
    f0, t0, fl0, tl0 = m.groups()
    if f0 in P and int(fl0) == OLD[f0] - 1: LEFT[f0].add(DIR.get((f0, t0, fl0, tl0), 's'))
# 차로별로 원하는 방향의 연결이 원래 가장 왼쪽 차로에 없으면, 그 차로는 가진 방향 전부를 대신 받음
FALLBACK = {}
for f0, d in LEFT.items():
    nf0, of0 = NEW[f0], OLD[f0]
    for k in range(of0, nf0):
        want = ('lLt' if k == nf0 - 1 else 's') if nf0 >= 3 else 'slLt'
        if not any(x in want for x in d): FALLBACK.setdefault(f0, {})[k] = ''.join(d)
def fix_con(m):
    global added, clamped
    line = m.group(0); f, t, fl, tl = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
    if f not in P and t not in P: return line
    changed_nodes.add(ENDS[f][1])
    of, nf, ot, nt = OLD[f], NEW[f], OLD[t], NEW[t]
    out = []
    def mk(a, b): return re.sub(r'fromLane="\d+" toLane="\d+"', f'fromLane="{a}" toLane="{b}"', line, count=1)
    a, b = min(fl, nf - 1), min(tl, nt - 1)
    if (a, b) != (fl, tl): clamped += 1
    d0 = DIR.get((f, t, str(fl), str(tl)), 's')
    # 3차로 이상으로 넓어지면 좌회전·U턴은 새 가장 왼쪽 차로로 옮김(원래 차로에서 빼야 오른쪽 차로 좌회전이 직진을 가로지르지 않음)
    moved = nf >= 3 and nf > of and fl == of - 1 and d0 in 'lLt' and (nf - 1) not in FALLBACK.get(f, {}) and any(x not in 'lLt' for x in LEFT[f])  # 원래 차로가 좌회전만 하면 옮기지 않음(갈 곳 없는 차로 방지)
    if not moved: out.append(mk(a, b))
    if nf > of and fl == of - 1:
        # 늘어난 차로(왼쪽)에 원래 가장 왼쪽 차로의 연결을 나눠 줌
        #  3차로 이상: 새 가장 왼쪽 차로 = 좌회전·U턴 전용, 다른 새 차로 = 직진 전용 (실제 도로처럼, 좌회전 대기가 직진을 막지 않게)
        #  2차로 이하: 새 차로 = 직진·좌회전·U턴 (우회전 제외). 해당 방향이 없으면 가진 것으로 대신(차로가 어디로도 못 가는 것 방지)
        d = DIR.get((f, t, str(fl), str(tl)), 's')
        for k in range(of, nf):
            if nf >= 3: want = ('lLt' if k == nf - 1 else 's')
            else: want = 'slLt'
            if d not in want and not (k in FALLBACK.get(f, {}) and d in FALLBACK[f][k]): continue
            bb = min(tl + (k - of + 1), nt - 1) if nt > ot else b  # b = 범위 안으로 맞춘 원래 도착 차로
            out.append(mk(k, bb)); added += 1
    return '\n'.join(out)
con2 = re.sub(r'    <connection from="([^"]+)" to="([^"]+)" fromLane="(\d+)" toLane="(\d+)"[^>]*/>', fix_con, con)
# 중복 줄 제거(같은 from,to,fromLane,toLane)
seen = set(); lines = []
for l in con2.split('\n'):
    k = re.match(r'\s*<connection from="([^"]+)" to="([^"]+)" fromLane="(\d+)" toLane="(\d+)"', l)
    if k:
        if k.groups() in seen: continue
        seen.add(k.groups())
    lines.append(l)
open(f'{OUT}/p.con.xml', 'w').write('\n'.join(lines))
N = {n for e in P for n in ENDS[e]} | changed_nodes
nod = open('plain40/p.nod.xml').read(); TL = set()
for m in re.finditer(r'<node id="([^"]+)"([^>]*)>', nod):
    if m.group(1) in N:
        tl = re.search(r'\stl="([^"]+)"', m.group(2))
        if tl: TL.add(tl.group(1))
        elif 'traffic_light' in m.group(2): TL.add(m.group(1))
tll = open('plain40/p.tll.xml').read()
tll = re.sub(r'\s*<tlLogic id="([^"]+)".*?</tlLogic>', lambda m: '' if m.group(1) in TL else m.group(0), tll, flags=re.S)
tll = re.sub(r'\s*<connection [^>]*tl="([^"]+)"[^>]*/>', lambda m: '' if m.group(1) in TL else m.group(0), tll)
open(f'{OUT}/p.tll.xml', 'w').write(tll)
open(f'{OUT}/p.nod.xml', 'w').write(nod)
print('고친 도로', len(P), '| 늘어난 차로에 붙인 연결', added, '| 차로 번호 맞춘 연결', clamped, '| 새로 만들 신호', len(TL))
