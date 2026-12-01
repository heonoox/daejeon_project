# 대전시 VDS 구간 교통량(raw_vds_2022, 2022-05-25~06-15 20일, 1시간 단위)을 VDS 구간별로 정리한다.
#  - 한 구간이 표준노드링크 링크 여러 개에 걸쳐 같은 값이 반복되므로 (날짜, 시, 구간) 단위로 한 번만 셈
#  - 평일(월~금)/주말(토·일) 시간대별 평균 교통량(대/시)·평균 속도(km/h), 평일 하루 교통량
#  - 선형 = 구간에 속한 표준노드링크(public/data/nodelink/daejeon_link.geojson) 링크들, 못 찾은 링크는 건너뜀
import csv, glob, io, json, os, re, statistics, zipfile, collections
ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = glob.glob(os.path.join(ROOT, 'raw_vds_2022', '*.zip'))[0]
OUT = os.path.join(ROOT, 'public/data/traffic/vds_hourly_volume.geojson')
WEEKEND = {'1501', '1507'}  # DAY_CLS: 1501=일 ... 1507=토
HOLIDAYS = {'20220601', '20220606'}  # 제8회 지방선거일, 현충일 - 평일에서 빼고 휴일(weekend)로 묶음

rec = {}       # (날짜, 시, 구간) -> (교통량, 속도, 요일코드)
meta = collections.defaultdict(lambda: {'links': set()})
outer = zipfile.ZipFile(RAW)
for info in outer.infolist():
    inner = zipfile.ZipFile(io.BytesIO(outer.read(info)))
    for j in inner.infolist():
        rows = csv.DictReader(io.TextIOWrapper(io.BytesIO(inner.read(j)), encoding='utf-8-sig'), delimiter='|')
        for r in rows:
            s = r['VDS_SECTN_ID']
            rec[(r['YMD_ID'], r['HH_ID'], s)] = (float(r['TR_VOL']), float(r['TRVL_SPD']), r['DAY_CLS'])
            m = meta[s]; m['vds'] = r['VDS_ID']; m['route'] = r['ROAD_ROUTE_ID']; m['dir'] = r['ROUTE_DIR']; m['links'].add(r['LINK_ID'])

links = {f['properties']['LINK_ID']: f for f in json.load(open(os.path.join(ROOT, 'public/data/nodelink/daejeon_link.geojson'), encoding='utf-8'))['features']}
acc = collections.defaultdict(lambda: collections.defaultdict(list))
days = collections.defaultdict(set)
for (d, h, s), (v, sp, dc) in rec.items():
    kind = 'weekend' if (dc in WEEKEND or d in HOLIDAYS) else 'weekday'
    acc[(s, kind)][h].append((v, sp)); days[kind].add(d)

features = []; missing = 0
for s, m in sorted(meta.items()):
    lines = [links[l]['geometry'] for l in sorted(m['links']) if l in links]
    missing += sum(1 for l in m['links'] if l not in links)
    if not lines: continue
    coords = []
    for g in lines: coords += [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
    props = {'sectionId': s, 'vdsId': m['vds'], 'roadRouteId': m['route'], 'dir': m['dir'], 'linkIds': sorted(m['links']),
             'roadName': next((links[l]['properties'].get('ROAD_NAME') for l in sorted(m['links']) if l in links), None)}
    for kind in ('weekday', 'weekend'):
        hv = acc[(s, kind)]
        props[kind] = {h: {'vol': round(statistics.mean(x[0] for x in hv[h])), 'spd': round(statistics.mean(x[1] for x in hv[h]), 1), 'n': len(hv[h])} for h in sorted(hv)}
        props[kind + 'DailyVol'] = sum(v['vol'] for v in props[kind].values())
    features.append({'type': 'Feature', 'geometry': {'type': 'MultiLineString', 'coordinates': coords}, 'properties': props})

out = {'type': 'FeatureCollection', 'name': 'daejeon_vds_hourly_volume', 'source': 'raw_vds_2022 (TR182000250001 대전시 VDS 구간 교통량, 2022-05-25~06-15)',
       'weekdayDays': len(days['weekday']), 'weekendDays': len(days['weekend']),
       'holidaysAsWeekend': sorted(HOLIDAYS), 'note': '주말(weekend)=토·일·공휴일. 지점(구간) 교통량(대/시, 전 차종)이라 구간끼리 더하면 같은 차가 여러 번 세짐. 한 구간의 값은 그 구간에 속한 링크들에 공통.', 'features': features}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
assert features and all(f['properties']['weekdayDailyVol'] > 0 for f in features)
print(f"구간 {len(meta)}개 중 선형 찾은 것 {len(features)}개 (표준노드링크에 없는 링크 {missing}개 건너뜀) | 평일 {len(days['weekday'])}일, 주말 {len(days['weekend'])}일 -> {OUT}")
