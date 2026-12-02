# 원본(plain) 형태에서 차로 수를 고치고, 바뀐 도로가 닿는 교차로만 연결·신호를 새로 계산하게 함
# 사용: build_plain.py 출력폴더 수정파일1.edg.xml [수정파일2 ...]  (같은 도로가 여러 번 나오면 뒤 파일이 우선)
import re, sys, os
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
P = {}
for f in sys.argv[2:]:
    for e, n in re.findall(r'<edge id="([^"]+)" numLanes="(\d+)"', open(f).read()): P[e] = int(n)
edg = open('plain40/p.edg.xml').read()
# 바뀐 도로의 양 끝 교차로
ends = {}
for m in re.finditer(r'<edge id="([^"]+)" from="([^"]+)" to="([^"]+)"', edg): ends[m.group(1)] = (m.group(2), m.group(3))
assert all(e in ends for e in P), [e for e in P if e not in ends][:5]
N = {n for e in P for n in ends[e]}
# 1) 도로 차로 수
def fix_edge(m):
    e = m.group(1); body = m.group(0)
    if e not in P: return body
    n = P[e]
    body = re.sub(r'numLanes="\d+"', f'numLanes="{n}"', body, count=1)
    # 없어지는 차로의 lane 설정 삭제 (차로가 줄 때)
    body = re.sub(r'\s*<lane index="(\d+)"[^>]*?(?:/>|>.*?</lane>)', lambda l: '' if int(l.group(1)) >= n else l.group(0), body, flags=re.S)
    return body
edg2 = re.sub(r'<edge id="([^"]+)"[^>]*?(?:/>|>.*?</edge>)', fix_edge, edg, flags=re.S)
open(f'{OUT}/p.edg.xml', 'w').write(edg2)
# 2) 연결: 해당 교차로로 들어오는 모든 도로의 연결을 지워 새로 계산되게 함
inc = {e for e, (f, t) in ends.items() if t in N}
con = open('plain40/p.con.xml').read()
n0 = con.count('<connection ')
con2 = re.sub(r'\s*<connection from="([^"]+)"[^>]*/>', lambda m: '' if m.group(1) in inc else m.group(0), con)
open(f'{OUT}/p.con.xml', 'w').write(con2)
# 3) 신호: 해당 교차로를 맡는 신호의 프로그램과 신호 연결을 지워 새로 만들게 함
nod = open('plain40/p.nod.xml').read()
TL = set()
for m in re.finditer(r'<node id="([^"]+)"[^>]*?tl="([^"]+)"', nod):
    if m.group(1) in N: TL.add(m.group(2))
for m in re.finditer(r'<node id="([^"]+)"[^>]*?type="traffic_light[^"]*"(?![^>]*tl=)', nod):
    if m.group(1) in N: TL.add(m.group(1))
tll = open('plain40/p.tll.xml').read()
tll2 = re.sub(r'\s*<tlLogic id="([^"]+)".*?</tlLogic>', lambda m: '' if m.group(1) in TL else m.group(0), tll, flags=re.S)
tll2 = re.sub(r'\s*<connection [^>]*tl="([^"]+)"[^>]*/>', lambda m: '' if m.group(1) in TL else m.group(0), tll2)
tll2 = re.sub(r'\s*<connection from="([^"]+)"[^>]*tl="[^"]+"[^>]*/>', lambda m: '' if m.group(1) in inc else m.group(0), tll2)
open(f'{OUT}/p.tll.xml', 'w').write(tll2)
open(f'{OUT}/affected_tls.txt', 'w').write('\n'.join(sorted(TL)) + '\n')
print('고친 도로', len(P), '| 닿는 교차로', len(N), '| 연결을 새로 계산할 진입 도로', len(inc), '| 지운 연결', n0 - con2.count('<connection '), '| 새로 만들 신호', len(TL))
