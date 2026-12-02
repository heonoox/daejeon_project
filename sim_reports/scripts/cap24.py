# 출발지 쏠림 줄이기: 시간대마다 한 출발도로 최대 MAXO대, 같은 경로 최대 MAXR대. 넘치는 차는 같은 시간대 시내 후보(K, KTDB)에서 무작위로 바꿈(총 대수 유지)
import re, gzip, random, collections, sys, json, math
C = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build/sim/calib'
MAXO, MAXR = int(sys.argv[1]), int(sys.argv[2])
# 시간대별 시내 후보 모으기
loc = collections.defaultdict(list); buf = None
for line in gzip.open(C + '/cand24.rou.xml.gz', 'rt'):
    if '<vehicle id="K' in line: buf = [line]; h = int(float(re.search(r'depart="([\d.]+)"', line).group(1)) // 3600)
    elif buf is not None: buf.append(line)
    if buf is not None and '</vehicle>' in line: loc[min(h, 23)].append(re.search(r'edges="([^"]+)"', ''.join(buf)).group(1)); buf = None
rng = random.Random(150); summ = {}
for h in range(24):
    t = gzip.open(f'{C}/c24_h{h:02d}.rou.xml.gz', 'rt').read()
    V = [(re.search(r'id="([^"]+)"', b).group(1), re.search(r'depart="([\d.]+)"', b).group(1), re.search(r'edges="([^"]+)"', b).group(1)) for b in re.findall(r'<vehicle .*?</vehicle>', t, re.S)]
    import json as _j; assert abs(len(V) - _j.load(open(C + '/targets_24h.json'))[str(h)]) <= 5, (h, len(V))
    rng.shuffle(V); o = collections.Counter(); r = collections.Counter(); out = []; rep = 0
    pool = [e for e in loc[h] if e]
    for vid, dep, edges in V:
        e0 = edges.split()[0]
        if o[e0] >= MAXO or r[edges] >= MAXR:
            for _ in range(50):
                edges = rng.choice(pool); e0 = edges.split()[0]
                if o[e0] < MAXO and r[edges] < MAXR: break
            rep += 1
        o[e0] += 1; r[edges] += 1; out.append((float(dep), vid, edges))
    out.sort()
    with gzip.open(f'{C}/cap_h{h:02d}.rou.xml.gz', 'wt') as f:
        for dep, vid, edges in out: f.write(f'    <vehicle id="{vid}" type="car" depart="{dep:.2f}" departLane="best" departSpeed="max">\n        <route edges="{edges}"/>\n    </vehicle>\n')
    summ[h] = (len(out), rep, o.most_common(1)[0][1])
    print(h, '차', len(out), '바꾼 차', rep, '최다출발', o.most_common(1)[0][1], flush=True)
    assert len(out) == len(V) and o.most_common(1)[0][1] <= MAXO + 5
