# 24시간 실측 카운트(전 차종, 46만 기준과 같은 단위): VDS 133구간 x 24시간 + 교차로 67곳(07·08·12·13·17·18시)
# 교차로 실측은 교차로 전체 합계 -> 유입도로별로 차로 수 비율로 나눔(교차로끼리 합치지 않음). VDS 도로와 겹치면 교차로 값 사용
import re, json, collections
SIM = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build/sim'
TRAF = '/home/user/daejeon_project/public/data/traffic/'
net = open(SIM + '/../osm_lean_v40.net.xml').read()
j2no = json.load(open(SIM + '/intersection_edges.json'))['junction_to_no']
NOJ = collections.defaultdict(set)
for j, nos in j2no.items():
    for n in nos: NOJ[n].add(j)
INC = collections.defaultdict(dict)
for m in re.finditer(r'<edge id="([^":][^"]*)" from="([^"]+)" to="([^"]+)"[^>]*>(.*?)</edge>', net, re.S):
    e, fr, to, body = m.groups()
    for n in j2no.get(to, []):
        if fr not in NOJ[n]: INC[n][e] = body.count('<lane ')
del net
cnt = collections.defaultdict(dict)
for f in json.load(open(TRAF + 'intersection_traffic_volume.geojson'))['features']:
    p = f['properties']
    for hs, v in (p.get('hourlyVolume') or {}).items():
        es = INC[p['no']]; L = sum(es.values())
        if v and L:
            for e, k in es.items(): cnt[int(hs)][e] = cnt[int(hs)].get(e, 0) + v * k / L
VE = json.load(open(SIM + '/vds_edges.json'))
V = {f['properties']['sectionId']: f['properties'] for f in json.load(open(TRAF + 'vds_hourly_volume.geojson'))['features']}
for sid, m in VE.items():
    for h in range(24):
        d = V[sid]['weekday'].get(f'{h:02d}')
        if d and d.get('vol') and m['edge'] not in cnt[h]: cnt[h][m['edge']] = d['vol']
for h in range(24):
    with open(f'{SIM}/calib/counts24_h{h:02d}.xml', 'w') as f:
        f.write(f'<data>\n    <interval id="h{h:02d}" begin="{h*3600}" end="{(h+1)*3600}">\n')
        for e, v in sorted(cnt[h].items()): f.write(f'        <edge id="{e}" count="{v:.0f}"/>\n')
        f.write('    </interval>\n</data>\n')
print({h: len(cnt[h]) for h in range(24)})
assert all(len(cnt[h]) >= 100 for h in range(24))
