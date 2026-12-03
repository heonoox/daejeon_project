# 대상지 선정 근거 확인: 82개 동의 노인 수·비율, 트램역 도보권(직선 485 m, 노인 630 m) 밖 노인, 가장 가까운 트램역까지 거리(노인 가중)
# 인구: 집계구 인구(대표점), 동 경계, 트램 정거장 45곳. 사용: python3 dong_rank.py -> sim_reports/dong_rank.json
import json, math, collections
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
D = '/home/user/daejeon_project/public/data/'
DF = json.load(open(D + 'population/daejeon_elderly_dong_gu.json'))['dong']['features']; DP = [shape(f['geometry']) for f in DF]; tree = STRtree(DP)
def dong_of(pt):
    for i in tree.query(pt):
        if DP[i].contains(pt): return DF[i]['properties']['dong']
TS = [f['geometry']['coordinates'][:2] for f in json.load(open(D + 'tram/daejeon_tram_stations.geojson'))['features']]
SW = [f['geometry']['coordinates'][:2] for f in json.load(open(D + 'subway/daejeon_subway_stations.geojson'))['features']]
dist = lambda a, b: math.hypot((a[0] - b[0]) * 89600, (a[1] - b[1]) * 110540)
S = collections.defaultdict(lambda: dict(pop=0, el=0, el_out=0, el_out_rail=0, dsum=0))
for f in json.load(open(D + 'population/daejeon_population_oa.geojson'))['features']:
    p = f['properties']; c = shape(f['geometry']).representative_point(); d = dong_of(c)
    if not d: continue
    pop, el = p.get('totalPop') or 0, p.get('elderlyPop') or 0
    dt = min(dist((c.x, c.y), t) for t in TS); dr = min(dt, min(dist((c.x, c.y), s) for s in SW))
    s = S[d]; s['pop'] += pop; s['el'] += el; s['dsum'] += el * dt
    if dt > 485: s['el_out'] += el
    if dr > 485: s['el_out_rail'] += el
rows = []
for d, s in S.items():
    if not s['pop']: continue
    rows.append(dict(dong=d, 노인=s['el'], 노인비율=round(s['el'] / s['pop'] * 100, 1), 트램도보권밖_노인=s['el_out'], 트램도보권밖_비율=round(s['el_out'] / max(s['el'], 1) * 100),
                     철도도보권밖_노인=s['el_out_rail'], 트램까지_평균거리m=round(s['dsum'] / max(s['el'], 1))))
for k in ('노인비율', '트램도보권밖_노인', '트램까지_평균거리m', '철도도보권밖_노인'):
    for i, r in enumerate(sorted(rows, key=lambda r: -r[k]), 1): r[k + '_순위'] = i
for r in rows: r['종합점수'] = r['노인비율_순위'] + r['트램까지_평균거리m_순위']   # 둘 다 높을수록(순위 숫자 작을수록) 우선
for i, r in enumerate(sorted(rows, key=lambda r: r['종합점수']), 1): r['종합_순위'] = i
json.dump(sorted(rows, key=lambda r: r['종합_순위']), open('/home/user/daejeon_project/sim_reports/dong_rank.json', 'w'), ensure_ascii=False, indent=1)
print('동', len(rows), '| 대전 노인', sum(r['노인'] for r in rows), '| 트램 도보권 밖 노인', sum(r['트램도보권밖_노인'] for r in rows), '| 철도(트램+지하철) 도보권 밖', sum(r['철도도보권밖_노인'] for r in rows))
for r in sorted(rows, key=lambda r: r['종합_순위'])[:15] + [r for r in rows if r['dong'] in ('내동', '산성동', '진잠동')]:
    print(r['종합_순위'], r['dong'], '| 노인', r['노인'], f"{r['노인비율']}%({r['노인비율_순위']}위)", '| 트램까지', r['트램까지_평균거리m'], f"m({r['트램까지_평균거리m_순위']}위)", '| 트램 도보권 밖', r['트램도보권밖_노인'], f"({r['트램도보권밖_비율']}%, {r['트램도보권밖_노인_순위']}위)", '| 철도 밖', r['철도도보권밖_노인'])
