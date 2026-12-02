# routeSampler 입력 만들기
#  1) 경로 후보: rr2 vehroute(차마다 최종 경로) + 거기 없는 차는 처음 경로(cars_rr)  -> calib/routes.xml
#  2) 실측 카운트(시간 단위, 06~09시): VDS 133구간 + 교차로 67곳  -> calib/counts.xml
#     교차로는 '교차로 전체' 실측이라 유입도로별로 나눌 때 시뮬의 유입도로 비율을 씀(교차로끼리는 합치지 않음)
import os, re, gzip, glob, json, collections, sys
import xml.etree.ElementTree as ET
SIM = os.path.dirname(os.path.abspath(__file__)); RR = SIM + '/rr2'; OUT = SIM + '/calib'
TRAF = '/home/user/daejeon_project/public/data/traffic/'
os.makedirs(OUT, exist_ok=True)

def items(files):
    for f in files:
        try: yield from ET.iterparse(gzip.open(f) if f.endswith('.gz') else f)
        except (ET.ParseError, EOFError): pass

# ---- 1) 경로 ----
route = {}
for _, el in items(sorted(glob.glob(RR + '/seg*_vehroute.xml.gz'))):
    if el.tag == 'vehicle':
        if el.get('type') == 'car' and el.get('id') not in route:
            r = el.find('route')
            if r is None:
                rd = el.find('routeDistribution'); r = rd.findall('route')[-1] if rd is not None else None
            if r is not None: route[el.get('id')] = (float(el.get('depart')), r.get('edges'))
        el.clear()
n_rr = len(route)
for _, el in items([SIM + '/rr/cars_rr.rou.xml.gz']):
    if el.tag == 'vehicle':
        if el.get('id') not in route:
            route[el.get('id')] = (float(el.get('depart')), el.find('route').get('edges'))
        el.clear()
with open(OUT + '/routes.xml', 'w') as f:
    f.write('<routes>\n    <vType id="car" vClass="passenger"/>\n')
    for vid, (dep, edges) in sorted(route.items(), key=lambda kv: kv[1][0]):
        f.write(f'    <vehicle id="{vid}" type="car" depart="{dep:.0f}" departLane="best" departSpeed="max"><route edges="{edges}"/></vehicle>\n')
    f.write('</routes>\n')
print(f'경로 {len(route):,}대 (재탐색 결과 {n_rr:,}, 나머지는 처음 경로)')

# ---- 2) 카운트 ----
sim = collections.Counter()  # (edge, 시) -> 시뮬 진입대수
for _, el in items(sorted(glob.glob(RR + '/seg*_edgedata.xml'))):
    if el.tag == 'interval':
        h = int(float(el.get('begin')) // 3600)
        for ed in el: sim[(ed.get('id'), h)] += float(ed.get('entered', 0))
        el.clear()
F = json.load(open(TRAF + 'intersection_traffic_volume.geojson'))['features']
shares = [f['properties']['amPeak']['car'] / f['properties']['amPeak']['total'] for f in F if (f['properties'].get('amPeak') or {}).get('total')]
CAR = sum(shares) / len(shares)
j2no = json.load(open(SIM + '/intersection_edges.json'))['junction_to_no']
NOJ = collections.defaultdict(set)
for j, nos in j2no.items():
    for n in nos: NOJ[n].add(j)
INC = collections.defaultdict(set)
for m in re.finditer(r'<edge id="([^":][^"]*)" from="([^"]+)" to="([^"]+)"', open(SIM + '/../osm_lean_v39.net.xml').read()):
    e, fr, to = m.groups()
    for n in j2no.get(to, []):
        if fr not in NOJ[n]: INC[n].add(e)
cnt = collections.defaultdict(dict)  # 시 -> edge -> 실측 승용차
src = collections.Counter()
for f in F:
    p = f['properties']; pk = p.get('amPeak') or {}
    if not pk.get('total'): continue
    for hs, v in (p.get('hourlyVolume') or {}).items():
        h = int(hs)
        if h not in (7, 8) or not v: continue
        obs = v * pk['car'] / pk['total']
        es = sorted(INC[p['no']]); tot = sum(sim[(e, h)] for e in es)
        if tot <= 0: continue
        for e in es:
            if sim[(e, h)] > 0: cnt[h][e] = cnt[h].get(e, 0) + obs * sim[(e, h)] / tot; src['교차로'] += 1
VE = json.load(open(SIM + '/vds_edges.json'))
V = {f['properties']['sectionId']: f['properties'] for f in json.load(open(TRAF + 'vds_hourly_volume.geojson'))['features']}
for sid, m in VE.items():
    for h in (6, 7, 8):
        d = V[sid]['weekday'].get(f'{h:02d}')
        if d and d.get('vol') and m['edge'] not in cnt[h]:  # 교차로 유입도로와 겹치면 교차로 값 사용
            cnt[h][m['edge']] = d['vol'] * CAR; src['VDS'] += 1
with open(OUT + '/counts.xml', 'w') as f:
    f.write('<data>\n')
    for h in sorted(cnt):
        f.write(f'    <interval id="h{h:02d}" begin="{h*3600}" end="{(h+1)*3600}">\n')
        for e, v in sorted(cnt[h].items()): f.write(f'        <edge id="{e}" count="{v:.0f}"/>\n')
        f.write('    </interval>\n')
    f.write('</data>\n')
print('카운트', dict(src), '승용차비율', round(CAR, 3), {h: len(v) for h, v in cnt.items()})
assert len(route) > 300000 and src['VDS'] > 300 and src['교차로'] > 300
