# 교차로가 커져 정차 공간이 줄어든 정류장: 원래 길이를 유지하도록 교차로 반대쪽으로 최소한 옮김. 옮긴 거리 보고
import re, math, sys
A, B, OLD, NEW = sys.argv[1:5]
def tags(f): return {(re.search(r'\sid="([^"]+)"', t).group(1)): t for t in re.findall(r'<busStop [^>]*>', open(f, encoding='utf-8').read())}
g = lambda t, k: (re.search(r'\s%s="([^"]*)"' % k, t) or [None, ''])[1]
a, b = tags(OLD), tags(NEW)
cut = [i for i in a if (float(g(a[i], 'endPos')) - float(g(a[i], 'startPos'))) - (float(g(b[i], 'endPos')) - float(g(b[i], 'startPos'))) > 1.0]
ids = {g(a[i], 'lane') for i in cut}
def lanes(f): s = open(f).read(); return {m.group(1): [tuple(map(float, p.split(','))) for p in m.group(2).split()] for m in re.finditer(r'<lane id="([^"]+)"[^>]*?shape="([^"]+)"', s) if m.group(1) in ids}
LA, LB = lanes(A), lanes(B)
L = lambda P: sum(math.dist(p, q) for p, q in zip(P, P[1:]))
def at(P, d):
    for p, q in zip(P, P[1:]):
        l = math.dist(p, q)
        if d <= l: return (p[0] + (q[0] - p[0]) * d / (l or 1), p[1] + (q[1] - p[1]) * d / (l or 1))
        d -= l
    return P[-1]
s = open(NEW, encoding='utf-8').read()
for i in cut:
    ln = g(a[i], 'lane'); sp, ep = float(g(a[i], 'startPos')), float(g(a[i], 'endPos')); s1 = float(g(b[i], 'startPos')); Ln = L(LB[ln])
    want = min(ep - sp, Ln); ns = max(0.0, min(s1, Ln - want)); ne = ns + want
    sh = math.dist(at(LA[ln], (sp + ep) / 2), at(LB[ln], (ns + ne) / 2))
    t2 = re.sub(r'startPos="[^"]+"', f'startPos="{ns:.2f}"', b[i]); t2 = re.sub(r'endPos="[^"]+"', f'endPos="{ne:.2f}"', t2)
    s = s.replace(b[i], t2)
    print(f'  {g(a[i], "name")} ({i}): 정차 길이 {ep - sp:.1f}m 유지, 중심 {sh:.1f}m 이동')
open(NEW, 'w', encoding='utf-8').write(s)
