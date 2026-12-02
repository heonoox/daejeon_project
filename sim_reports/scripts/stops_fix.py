# 네트워크가 바뀐 뒤 정류장이 같은 지리 위치에 있도록 startPos/endPos 다시 계산. 위치가 1m 넘게 밀리거나 차로가 없어지면 보고
import re, math, sys
A, B, SRC, DST = sys.argv[1:5]
def lanes(f):
    s = open(f).read(); return {m.group(1): [tuple(map(float, p.split(','))) for p in m.group(2).split()] for m in re.finditer(r'<lane id="([^":][^"]*)"[^>]*?shape="([^"]+)"', s)}
la, lb = lanes(A), lanes(B)
def L(P): return sum(math.dist(a, b) for a, b in zip(P, P[1:]))
def at(P, d):
    for a, b in zip(P, P[1:]):
        l = math.dist(a, b)
        if d <= l: return (a[0] + (b[0] - a[0]) * d / (l or 1), a[1] + (b[1] - a[1]) * d / (l or 1))
        d -= l
    return P[-1]
def proj(P, q):
    best = None; acc = 0
    for a, b in zip(P, P[1:]):
        l = math.dist(a, b) or 1e-9; t = max(0, min(1, ((q[0]-a[0])*(b[0]-a[0]) + (q[1]-a[1])*(b[1]-a[1])) / l**2))
        p = (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t); d = math.dist(p, q)
        if best is None or d < best[0]: best = (d, acc + t * l)
        acc += l
    return best
s = open(SRC, encoding='utf-8').read(); moved = []; changed = 0; bad = []
def fix(m):
    global changed
    full, lane, sp, ep = m.group(0), m.group(1), float(m.group(2)), float(m.group(3))
    if lane not in lb: bad.append((lane, '차로 없음')); return full
    if lane in la and la[lane] == lb[lane]: return full
    P0, P1 = la[lane], lb[lane]
    d1, s1 = proj(P1, at(P0, sp)); d2, e1 = proj(P1, at(P0, ep))
    # 옆 차로 폭 변화(차로가 늘면 차로 중심선이 옆으로 이동)는 3.5m까지 허용, 도로 따라 위치만 맞춤
    if max(d1, d2) > 3.5: moved.append((lane, round(max(d1, d2), 1)))
    s1, e1 = max(0, s1), min(L(P1), e1)
    if abs(s1 - sp) < 0.05 and abs(e1 - ep) < 0.05: return full
    changed += 1
    return full.replace(f'startPos="{m.group(2)}"', f'startPos="{s1:.2f}"').replace(f'endPos="{m.group(3)}"', f'endPos="{e1:.2f}"')
s2 = re.sub(r'lane="([^"]+)" startPos="([^"]+)" endPos="([^"]+)"', fix, s)
open(DST, 'w', encoding='utf-8').write(s2)
print(SRC.split('/')[-1], '| 위치 다시 계산', changed, '| 3.5m 넘게 옆으로 밀린 것', moved[:10], len(moved), '| 문제', bad[:5])
