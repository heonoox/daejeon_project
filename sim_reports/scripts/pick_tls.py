# 시간 범위의 막힘 상위 지점(80m 묶음)에서 그 지점 60m 안 신호 ID 고르기
import re, sys, math, collections
NET, T0, T1, TOP = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); LOGS = sys.argv[5:]
s = open(NET).read()
TO = {m.group(1): m.group(2) for m in re.finditer(r'<edge id="([^":][^"]*)" from="[^"]+" to="([^"]+)"', s)}
JX = {m.group(1): (float(m.group(2)), float(m.group(3))) for m in re.finditer(r'<junction id="([^"]+)" type="[^"]+" x="([\d.\-]+)" y="([\d.\-]+)"', s)}
TLJ = collections.defaultdict(set)  # 신호 -> 맡은 교차로
for m in re.finditer(r'<connection from="([^":][^"]*)" to="[^"]+"[^>]*?tl="([^"]+)"', s): TLJ[m.group(2)].add(TO.get(m.group(1)))
del s
C = collections.Counter(); XY = {}
for f in LOGS:
    for lane, tm in re.findall(r"Teleporting vehicle '[^']+'; [^,]+, lane='([^']+)', time=(\d+)", open(f, errors='ignore').read()):
        if not T0 <= int(tm) < T1: continue
        e = lane.rsplit('_', 1)[0]; j = e[1:].rsplit('_', 1)[0] if e.startswith(':') else TO.get(e)
        if j in JX: k = (round(JX[j][0] / 80), round(JX[j][1] / 80)); C[k] += 1; XY[k] = JX[j]
pick = []
for k, n in C.most_common(TOP):
    x, y = XY[k]
    for t, js in TLJ.items():
        if t not in pick and any(j in JX and math.hypot(JX[j][0] - x, JX[j][1] - y) < 60 for j in js): pick.append(t)
print(' '.join(pick))
