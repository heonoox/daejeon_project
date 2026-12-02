# 한 단계에서 같은 도착 차로로 가는 'G' 연결이 2개 이상이면 하나만 G, 나머지는 g(양보)로 바꿈
import re, sys, collections
NET, F = sys.argv[1], sys.argv[2]
s = open(NET).read()
TGT = collections.defaultdict(dict)
for m in re.finditer(r'<connection from="[^":][^"]*" to="([^"]+)" fromLane="\d+" toLane="(\d+)"[^>]*?tl="([^"]+)" linkIndex="(\d+)"', s):
    TGT[m.group(3)][int(m.group(4))] = f'{m.group(1)}_{m.group(2)}'
del s
t = open(F).read(); n = [0]
def fix_tl(m):
    tid = m.group(1); T = TGT.get(tid, {})
    def fix_ph(p):
        st = list(p.group(2)); by = collections.defaultdict(list)
        for i, c in enumerate(st):
            if c == 'G' and i in T: by[T[i]].append(i)
        for lane, idx in by.items():
            for i in idx[1:]: st[i] = 'g'; n[0] += 1
        return p.group(1) + ''.join(st) + p.group(3)
    return re.sub(r'(<phase [^>]*?state=")([^"]+)(")', fix_ph, m.group(0))
t = re.sub(r'<tlLogic id="([^"]+)".*?</tlLogic>', fix_tl, t, flags=re.S)
open(F, 'w').write(t); print('G -> g 바꾼 연결', n[0])
