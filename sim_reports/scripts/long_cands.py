# 긴 통과 경로 후보: 경계↔경계(통과), 경계↔시내 간선, 시내 간선↔간선(8km 이상). 출발·도착은 간선도로(골목 쏠림 방지)
# 사용: long_cands.py 시(6) 개수 -> calib/long_hHH.trips.xml (duarouter로 경로 계산은 따로)
import re, sys, math, random
from pyproj import Transformer
SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
H, N = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(1000 + H)
inv = Transformer.from_crs("+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", "EPSG:4326", always_xy=True)
gate, inner = [], []
for m in re.finditer(r'<edge id="([^":][^"]*)" from="[^"]+" to="[^"]+"[^>]*?type="highway\.(trunk|primary|secondary)"[^>]*>\s*<lane [^>]*?length="([\d.]+)" shape="([\d.\-]+),([\d.\-]+)', open(SB + '/osm_lean_v40.net.xml').read()):
    eid, t, L, x, y = m.group(1), m.group(2), float(m.group(3)), float(m.group(4)), float(m.group(5))
    if L < 50: continue
    lon, lat = inv.transform(x + 336545.23, y + 3996649.38)
    (gate if (lon < 127.20 or lon > 127.58 or lat < 36.13 or lat > 36.72) else inner).append((eid, x, y))
print('경계 간선', len(gate), '시내 간선', len(inner))
assert len(gate) > 50 and len(inner) > 1000
trips = []
while len(trips) < N:
    r = rng.random()
    a, b = (rng.choice(gate), rng.choice(gate)) if r < 0.4 else ((rng.choice(gate), rng.choice(inner)) if r < 0.55 else ((rng.choice(inner), rng.choice(gate)) if r < 0.7 else (rng.choice(inner), rng.choice(inner))))
    if a[0] == b[0] or math.hypot(a[1] - b[1], a[2] - b[2]) < 8000: continue
    trips.append(((H + rng.random()) * 3600, a[0], b[0]))
trips.sort()
with open(f'{SB}/sim/calib/long_h{H:02d}.trips.xml', 'w') as f:
    f.write('<routes>\n    <vType id="car" vClass="passenger"/>\n')
    for i, (t, a, b) in enumerate(trips): f.write(f'    <trip id="L{H:02d}_{i}" type="car" depart="{t:.0f}" from="{a}" to="{b}"/>\n')
    f.write('</routes>\n')
print('후보', len(trips))
