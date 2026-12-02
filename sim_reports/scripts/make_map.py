# 대전 전체 차로 수 확인 지도(HTML): 시뮬레이션(v43) 차로 수, 국가표준(2025), 도로구간 마스터(2019), 공식 교차로 이름
import re, json, pickle
from pyproj import Transformer
inv = Transformer.from_crs("+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", "EPSG:4326", always_xy=True)
OFF = (336545.23, 3996649.38)
cmp = {r['e']: r for r in pickle.load(open('lanecheck/compare.pkl', 'rb'))}
P43 = dict((e, int(n)) for e, n in re.findall(r'<edge id="([^"]+)" numLanes="(\d+)"', open('lanecheck/v43.edg.xml').read()))
net = open('osm_lean_v43.net.xml').read()
feats = []
for m in re.finditer(r'<edge id="([^":][^"]*)" from="[^"]+" to="[^"]+"[^>]*?type="highway\.([^"]+)"[^>]*>(.*?)</edge>', net, re.S):
    e, ty, body = m.groups()
    if ty in ('footway', 'path', 'steps', 'pedestrian', 'cycleway', 'track', 'service', 'busway', 'living_street'): continue
    lanes = re.findall(r'<lane [^>]*>', body); n = len(lanes)
    r = cmp.get(e, {})
    if ty in ('residential', 'unclassified') and n < 2 and not (r.get('moct') or 0) >= 2 and not (r.get('sec') or 0) >= 2: continue
    sh = re.search(r'shape="([^"]+)"', lanes[n // 2]).group(1).split()
    pts = [inv.transform(float(p.split(',')[0]) + OFF[0], float(p.split(',')[1]) + OFF[1]) for p in sh]
    if len(pts) > 2: pts = [pts[0], pts[len(pts) // 2], pts[-1]]
    feats.append([[[round(y, 5), round(x, 5)] for x, y in pts], n, r.get('moct') or 0, r.get('sec') or 0, r.get('name') or r.get('sec_name') or '', 1 if e in P43 else 0, ty[:3]])
del net
U = '/root/.claude/uploads/754fb04c-8122-53e4-a358-9f54dfd38aa0/'
L = re.split(r'\r\n|\r|\n', open(U + 'da246d90-road-node-master-_____________2019-12-04.csv', encoding='utf-8').read()); H = L[0].split('|')
t = Transformer.from_crs('EPSG:5181', 'EPSG:4326', always_xy=True); J = []
for l in L[1:]:
    if l.count('|') != len(H) - 1: continue
    r = dict(zip(H, l.split('|')))
    if r['NODE_TYPE'] == '3601' and re.search('네거리|삼거리|오거리|사거리|교차로|로터리|광장|IC|JC|육교|교$', r['NODE_NM'].strip()):
        x, y = t.transform(float(r['POSX']), float(r['POSY'])); J.append([round(y, 5), round(x, 5), r['NODE_NM'].strip()])
html = open('lanecheck/map_template.html', encoding='utf-8').read().replace('__ROADS__', json.dumps(feats, ensure_ascii=False, separators=(',', ':'))).replace('__NODES__', json.dumps(J, ensure_ascii=False, separators=(',', ':')))
open('/home/user/daejeon_project/sim_reports/차로수_확인지도_대전전체.html', 'w', encoding='utf-8').write(html)
print('도로', len(feats), '교차로', len(J))
