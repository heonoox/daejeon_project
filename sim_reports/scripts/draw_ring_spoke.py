# 링앤스포크 지도: 지하철 1호선 + 트램 2호선 순환선(링) + 노약자 지선 3개(스포크, SUMO 도로망 경로) + 대상 동 + 감차 노선(102·605)
# 사용: python3 draw_ring_spoke.py <feeder_routes.rou.xml> <net.xml> <out.png>
import json, re, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from pyproj import Transformer
rou, net, out = sys.argv[1:4]
D = '/home/user/daejeon_project/public/data/'; T = '/home/user/daejeon_project/team/지선초안/'
fp = [f for f in font_manager.findSystemFonts() if 'NotoSansCJK-Regular' in f][0]
font_manager.fontManager.addfont(fp); plt.rcParams['font.family'] = font_manager.FontProperties(fname=fp).get_name()
inv = Transformer.from_crs("+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", "EPSG:4326", always_xy=True)
R = {m.group(1): m.group(2).split() for m in re.finditer(r'<vehicle id="(f\d)".*?<route edges="([^"]+)"', open(rou).read(), re.S)}
need = {e for v in R.values() for e in v}; SH = {}
for line in open(net):
    m = re.match(r'\s*<lane id="([^"]+)_0" index="0"[^>]*?shape="([^"]+)"', line)
    if m and m.group(1) in need:
        SH[m.group(1)] = [inv.transform(float(x) + 336545.23, float(y) + 3996649.38) for x, y in (p.split(',') for p in m.group(2).split())]
fig, ax = plt.subplots(figsize=(11, 11), dpi=200)
TARGET = {'내동': '#e8590c', '산성동': '#c92a2a', '진잠동': '#2b8a3e'}
for f in json.load(open(D + 'population/daejeon_elderly_dong_gu.json'))['dong']['features']:
    g = f['geometry']; polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']; nm = f['properties']['dong']
    for poly in polys:
        xs, ys = zip(*poly[0])
        if nm in TARGET: ax.fill(xs, ys, color=TARGET[nm], alpha=0.18, zorder=1); ax.plot(xs, ys, color=TARGET[nm], lw=1.2, zorder=2)
        else: ax.plot(xs, ys, color='#ced4da', lw=0.4, zorder=1)
for f in json.load(open(D + 'bus/bus_route_lines.geojson'))['features']:
    p = f['properties']
    if str(p.get('routeNo') or p.get('routeName') or '') in ('102', '605') or str(p.get('routeId')) in ('30300037', '30300072'):
        g = f['geometry']; parts = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
        for c in parts: xs, ys = zip(*c); ax.plot(xs, ys, color='#868e96', lw=1.6, ls=(0, (4, 2)), zorder=3)
sl = json.load(open(D + 'subway/daejeon_subway_line_shape.json'))['toBanseok']['line']
xs, ys = zip(*sl); ax.plot(xs, ys, color='#5f3dc4', lw=3.2, solid_capstyle='round', zorder=4)
for f in json.load(open(D + 'subway/daejeon_subway_stations.geojson'))['features']:
    x, y = f['geometry']['coordinates'][:2]; ax.scatter(x, y, s=16, marker='s', color='white', edgecolor='#5f3dc4', lw=1, zorder=5)
tl = json.load(open(D + 'tram/daejeon_tram_line_shape.json'))
for k, lw in (('mainline', 5), ('yeonchuk', 3), ('jinjam', 3)):
    xs, ys = zip(*tl[k]['line']); ax.plot(xs, ys, color='#1c7ed6', lw=lw, solid_capstyle='round', zorder=4)
TS = json.load(open(D + 'tram/daejeon_tram_stations.geojson'))['features']
for f in TS:
    x, y = f['geometry']['coordinates'][:2]; ax.scatter(x, y, s=14, color='white', edgecolor='#1c7ed6', lw=1, zorder=5)
COL = {'f1': '#e8590c', 'f2': '#c92a2a', 'f3': '#2b8a3e'}; NAME = {'f1': '지선1 내동 → 도마네거리 (16분, 6.5km)', 'f2': '지선2 산성동 → 버드내네거리 (24분, 약 10km)', 'f3': '지선3 진잠동 → 관저네거리 (24분, 13.6km)'}
for k, es in R.items():
    for e in es:
        if e in SH: xs, ys = zip(*SH[e]); ax.plot(xs, ys, color=COL[k], lw=3.2, solid_capstyle='round', zorder=6)
import csv
rows = list(csv.DictReader(open(T + '지선초안_정류장.csv', encoding='utf-8-sig')))
g2 = [r for r in rows if r['지선'] == '지선2']
ax.plot([float(g2[0]['경도']), float(g2[1]['경도'])], [float(g2[0]['위도']), float(g2[1]['위도'])], color=COL['f2'], lw=2.5, ls=(0, (2, 1.5)), zorder=6)   # 검바위마을(SUMO에 정류장 없음)은 직선 점선
for r in rows:
    k = {'지선1': 'f1', '지선2': 'f2', '지선3': 'f3'}[r['지선']]; x, y = float(r['경도']), float(r['위도'])
    if '종점' in r['역할']:
        ax.scatter(x, y, s=170, marker='*', color='#1c7ed6', edgecolor='white', lw=1.2, zorder=8)
        nm = r['정류장명'].split('(')[0]; off = {'도마네거리': (-78, -16), '버드내네거리': (8, 6), '관저네거리': (8, -14)}.get(nm, (7, -12))
        ax.annotate(nm, (x, y), xytext=off, textcoords='offset points', fontsize=10, weight='bold', color='#1864ab', zorder=9, bbox=dict(facecolor='white', alpha=0.75, edgecolor='none', pad=1))
    else: ax.scatter(x, y, s=28, color='white', edgecolor=COL[k], lw=1.6, zorder=7)
for nm, (x, y) in {'내동': (127.373, 36.326), '산성동': (127.398, 36.296), '진잠동': (127.293, 36.297)}.items():
    ax.text(x, y, nm, fontsize=13, weight='bold', color=TARGET[nm], ha='center', zorder=9, bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', pad=1.5))
from matplotlib.lines import Line2D
h = [Line2D([], [], color='#1c7ed6', lw=5, label='링: 트램 2호선 순환선 (8분 배차)'),
     Line2D([], [], color='#1c7ed6', lw=3, label='트램 지선 (연축·진잠)'),
     Line2D([], [], color='#5f3dc4', lw=3.2, marker='s', mfc='white', ms=5, label='지하철 1호선 (판암~반석, 22개 역)')] + \
    [Line2D([], [], color=COL[k], lw=3.2, label='스포크 ' + NAME[k]) for k in ('f1', 'f2', 'f3')] + \
    [Line2D([], [], marker='*', color='#1c7ed6', ls='', ms=12, label='지선 → 트램 환승 정거장'),
     Line2D([], [], color='#868e96', lw=1.6, ls=(0, (4, 2)), label='102·605번 (배차 8→12분, 11→16분으로 감축)')]
ax.legend(handles=h, loc='upper left', fontsize=9.5, framealpha=0.92)
ax.set_title('링앤스포크 대전: 트램 순환선(링) + 노약자 지선(스포크) + 지하철 1호선', fontsize=17, weight='bold', pad=12)
fig.text(0.98, 0.02, '지선 경로: 지환님 지선 초안(11/23) 정류장 순서를 SUMO 도로망에서 실제 도로로 연결. 지선2 기점(검바위마을)~사정교는 직선 점선.\n대상 동 색칠: 내동·산성동·진잠동. 자료: 대전 트램 노선·정거장, 지하철 1호선 노선·역, 버스노선정보 API, 행정동 경계',
        ha='right', va='bottom', fontsize=7.5, color='#495057')
ax.set_aspect(1 / 0.806); ax.set_xlim(127.25, 127.50); ax.set_ylim(36.262, 36.44); ax.axis('off')
plt.savefig(out, bbox_inches='tight', facecolor='white'); print('saved', out)
