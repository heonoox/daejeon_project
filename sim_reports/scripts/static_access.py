# 정적 분석 2: 강사님 '대중교통의 의미' 틀에 맞춘 지표 (① 현재 / ② 지선만 / ③ 지선+트램 시간 맞춤, 출근 08시)
#  A. 경제활동 참여: 60분·45분 안에 갈 수 있는 일자리(종사자) 수 — 대상 3개 동, 일반·노약자
#  B. 약자 기회: 병원급 이상·복지관·전통시장까지 가장 가까운 곳 소요시간(노약자)
#  C. 균등 분배: 대전 모든 동의 60분 일자리 접근 변화(① -> ③), 노인 비율과의 관계
#  D. 트램역 주변(692m) 인구·노인·일자리 비율 (도심 집약, 위계 구조)
#  E. 속도 경쟁력: 대중교통 시간 / 승용차 시간 (승용차는 SUMO 경로 재탐색 실행의 08시 출발 통행)
#  F. 토지공간 절약: 1인당 도로 점유 면적 환산
# 사용: python3 static_access.py -> sim_reports/static_access.json
import json, math, re, gzip, collections, statistics, sys, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static_analysis.py')
code = open(SRC, encoding='utf-8').read()
exec(code[:code.index('rows = []')])  # shortcut: 기존 정적 분석의 망·경로 함수 정의부만 재사용(본 계산 전까지), 파일을 모듈로 나누면 import로 바꿈
from shapely.geometry import Point
def build2(case, hh, od):  # 대상 3개 동이 아니면 지선 없이 102·605 감차만
    if case in (2, 3) and od in FEED: return build(case, hh, od)
    return bus_routes(case, hh) + [('subway_dn', sw_ids, sw_tt, 5), ('subway_up', sw_ids[::-1], sw_tt[::-1], 5)] + TRAMS
def cells2(dong, size):
    c = collections.defaultdict(lambda: [0, 0, 0, 0])
    for d, (x, y), pop, el, e in oa:
        if d == dong and pop > 0:
            g = c[(int(x // size), int(y // size))]; g[0] += x * pop; g[1] += y * pop; g[2] += pop; g[3] += el
    return [((g[0] / g[2], g[1] / g[2]), g[2], g[3]) for g in c.values()]
# 일자리 칸(400m)
jc = collections.defaultdict(lambda: [0, 0, 0])
for d, (x, y), pop, el, e in oa:
    if e: g = jc[(int(x // 400), int(y // 400))]; g[0] += x * e; g[1] += y * e; g[2] += e
JOBC = [((g[0] / g[2], g[1] / g[2]), g[2]) for g in jc.values()]
JOBN = [near(p, ACCESS) for p, _ in JOBC]
TOTJ = sum(n for _, n in JOBC)
def fac(path, keep):
    out = []
    for f in J(path)['features']:
        p = f['properties']
        if keep(p) and f['geometry']: lo, la = f['geometry']['coordinates'][:2]; out.append(xy(lo, la))
    return out
FAC = {'병원급 이상': fac('medical/daejeon_hospitals.geojson', lambda p: p.get('type') in ('병원', '종합병원')),
       '복지관': fac('welfare/daejeon_welfare_centers.geojson', lambda p: p.get('orgType') == '복지관'),
       '전통시장': fac('facilities/daejeon_markets.geojson', lambda p: True)}
FACN = {k: [near(p, ACCESS) for p in v] for k, v in FAC.items()}
def reach(bs, wv, targets):
    return [min([bs[k] + d * DET / wv for k, d in nb if k in bs] or [9e9]) for nb in targets]
res = {'meta': {'일자리 총계': TOTJ, '시설 수': {k: len(v) for k, v in FAC.items()}}}
# ---- A, B: 대상 3개 동
A = {}; Bres = {}
for od in ('내동', '산성동', '진잠동'):
    O = cells(od)
    for case in (1, 2, 3):
        L = build2(case, '08', od)
        for who, wv in WALK.items():
            j60 = j45 = wsum = 0; ft = collections.defaultdict(float)
            for p, pop, el in O:
                w = el if who == '노약자' else pop
                if w <= 0: continue
                bs = dijkstra(L, [(k, d * DET / wv) for k, d in near(p, ACCESS)], wv, case, od, True)
                tt = reach(bs, wv, JOBN)
                j60 += w * sum(n for t, (_, n) in zip(tt, JOBC) if t <= 3600); j45 += w * sum(n for t, (_, n) in zip(tt, JOBC) if t <= 2700); wsum += w
                if who == '노약자':
                    for k in FAC: ft[k] += w * min(min(reach(bs, wv, FACN[k])), 9e3) / 60
            A[f'{od}|{case}|{who}'] = (round(j60 / wsum), round(j45 / wsum))
            if who == '노약자': Bres[f'{od}|{case}'] = {k: round(v / wsum, 1) for k, v in ft.items()}
        print('A/B', od, case, flush=True)
res['A_일자리접근'] = A; res['B_시설접근'] = Bres
# ---- C: 모든 동 (800m 칸, 노약자 걷기·노인 인구 가중 / 일반·전체 인구 가중), ① vs ③
dongs = sorted({d for d, *_ in oa if d})
C = {}
L1 = build2(1, '08', None); L3x = build2(3, '08', None)
for od in dongs:
    O = cells2(od, 800); L3 = build2(3, '08', od) if od in FEED else L3x
    r = {}
    for case, L in ((1, L1), (3, L3)):
        for who, wv in WALK.items():
            s = ws = 0
            for p, pop, el in O:
                w = el if who == '노약자' else pop
                if w <= 0: continue
                bs = dijkstra(L, [(k, d * DET / wv) for k, d in near(p, ACCESS)], wv, case, od, True)
                tt = reach(bs, wv, JOBN); s += w * sum(n for t, (_, n) in zip(tt, JOBC) if t <= 3600); ws += w
            r[f'{case}|{who}'] = round(s / ws) if ws else None
    pop = sum(p for d, _, p, e, _ in oa if d == od); el = sum(e for d, _, p, e, _ in oa if d == od)
    C[od] = dict(r, 인구=pop, 노인=el, 노인비율=round(el / pop * 100, 1) if pop else None)
    print('C', od, flush=True)
res['C_동별'] = C
# ---- D: 트램역·지하철역 692m 안
def cover(pts):
    tot = [0, 0, 0]; inn = [0, 0, 0]
    for d, p, pop, el, e in oa:
        tot[0] += pop; tot[1] += el; tot[2] += e
        if any(dist(p, q) <= 692 for q in pts): inn[0] += pop; inn[1] += el; inn[2] += e
    return {k: round(i / t * 100, 1) for k, i, t in zip(('인구', '노인', '일자리'), inn, tot)}
res['D_역세권'] = {'트램역': cover([stops[f'T{k}'] for k in TS]), '지하철역': cover([stops['S' + f['properties']['stationNo']] for f in SW]),
                 '트램+지하철': cover([stops[f'T{k}'] for k in TS] + [stops['S' + f['properties']['stationNo']] for f in SW])}
# ---- E: 승용차 시간 (SUMO v45rr_b 08:00~09:00 출발, 출발 동 -> 일자리 5곳 동)
from pyproj import Transformer
inv = Transformer.from_crs("+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", "EPSG:4326", always_xy=True)
net = open(SB + '/osm_lean_v45.net.xml').read()
EP = {}
for m in re.finditer(r'<edge id="([^":][^"]*)"[^>]*>\s*<lane [^>]*?shape="([^"]+)"', net):
    P = m.group(2).split(); x, y = map(float, P[len(P) // 2].split(',')); lo, la = inv.transform(x + 336545.23, y + 3996649.38); EP[m.group(1)] = (lo, la)
del net
jd = {d for d, _, _ in JOBS}; car = collections.defaultdict(list)
with gzip.open(SB + '/sim/final/v45rr_b/tripinfo.xml.gz', 'rt') as f:
    for line in f:
        m = re.search(r'<tripinfo id="([^"]+)" depart="([\d.]+)" departLane="([^"]+)"[^>]*?arrivalLane="([^"]+)"[^>]*?duration="([\d.]+)"[^>]*?vType="car"', line)
        if not m or not 28800 <= float(m.group(2)) < 32400: continue
        a = EP.get(m.group(3).rsplit('_', 1)[0]); b = EP.get(m.group(4).rsplit('_', 1)[0])
        if not a or not b: continue
        od, dd = dong_of(Point(*a)), dong_of(Point(*b))
        if od in FEED and dd in jd: car[(od, dd)].append(float(m.group(5)) / 60)
res['E_승용차'] = {f'{a}|{b}': (round(statistics.median(v), 1), len(v)) for (a, b), v in car.items() if len(v) >= 3}
json.dump(res, open(R + '/sim_reports/static_access.json', 'w'), ensure_ascii=False, indent=1)
print('done')
