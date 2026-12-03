# 시간대별 속도·교통량: SUMO(VDS 지점 도로) vs VDS 실측 평일
# 사용: python3 speed_cmp.py 이름=edgedata1,edgedata2 [이름=...]
import sys, json, re, ast, collections
SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build/sim'
vmap = json.load(open(f'{SB}/vds_edges.json'))
vds = {f['properties']['sectionId']: f['properties']['weekday']
       for f in json.load(open('/home/user/daejeon_project/public/data/traffic/vds_hourly_volume.geojson'))['features']}
e2s = collections.defaultdict(list)
for s, v in vmap.items(): e2s[v['edge']].append(s)
def load(files):
    agg = collections.defaultdict(lambda: [0.0, 0.0, 0])   # (hour, section) -> distance, sampledSeconds, entered
    seen = set()
    for fn in files:
        h = None
        for l in open(fn):
            m = re.search(r'<interval begin="([\d.]+)"', l)
            if m: b = float(m.group(1)); h = int(b // 900); dup = b in seen; seen.add(b); continue
            if h is None or dup or '<edge ' not in l: continue
            eid = re.search(r'id="([^"]+)"', l).group(1)
            if eid not in e2s: continue
            d = float(re.search(r'distance="([\d.]+)"', l).group(1)); ss = float(re.search(r'sampledSeconds="([\d.]+)"', l).group(1))
            en = int(re.search(r'entered="(\d+)"', l).group(1))
            for s in e2s[eid]: a = agg[(h, s)]; a[0] += d; a[1] += ss; a[2] += en
    return agg
runs = [(a.split('=')[0], load(a.split('=')[1].split(','))) for a in sys.argv[1:]]
print('시 | VDS실측 속도 | ' + ' | '.join(f'{n} 속도 / 실측비 / 교통량비' for n, _ in runs))
for h in range(24, 40):
    k = f'{h//4:02d}'; cells = []; any_ = False
    for n, agg in runs:
        sp, vs, sv, vv = [], [], 0, 0
        for s in vmap:
            a = agg.get((h, s)); o = vds.get(s, {}).get(k)
            if not a or not o or a[1] < 60: continue
            any_ = True; sp.append(a[0] / a[1] * 3.6); vs.append(o['spd']); sv += a[2]; vv += o['vol']
        cells.append(f'{sum(sp)/len(sp):.1f} km/h / {sum(sp)/sum(vs):.2f} / {sv/vv:.2f} (n={len(sp)})' if sp else '-')
    if any_:
        allo = [vds[s][k]['spd'] for s in vmap if s in vds and k in vds[s]]
        print(f'{h//4:02d}:{h%4*15:02d} | {sum(allo)/len(allo):.1f} | ' + ' | '.join(cells))
