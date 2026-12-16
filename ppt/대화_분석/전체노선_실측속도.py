# 동적분석 3장: 대전 전체 버스 노선 평일 시간대별 실측 속도(교통포털 구간 속도, 노선마다 조화평균) + 전체 노선 시간표 속도(BIS 운행거리 ÷ 운행시간)
import json, statistics as st
d = json.load(open('public/data/bus/route_segment_speed.json'))['routes']
L = [x for x in json.load(open('public/data/bus/bus_route_list.json'))['routes'] if x.get('runDistKm') and x.get('runTimeMin')]
def hourly(rid):
    out = {}
    for h in range(6, 24):
        v = [w for s in d[rid]['segments'].values() for k, w in (s.get('평일') or {}).items() if k.startswith(f'{h:02d}') and w]
        if v: out[h] = len(v) / sum(1 / x for x in v)
    return out
H = {h: [] for h in range(6, 24)}
for rid in d:
    for h, v in hourly(rid).items(): H[h].append(v)
for h, v in H.items():
    q = st.quantiles(v, n=4); print(f"{h}시 노선 {len(v)} 중앙 {st.median(v):.1f} 하위25% {q[0]:.1f} 상위25% {q[2]:.1f}")
sch = [x['runDistKm'] / x['runTimeMin'] * 60 for x in L]
q = st.quantiles(sch, n=4)
print(f"시간표 속도 노선 {len(L)} 중앙 {st.median(sch):.1f} (25~75% {q[0]:.1f}~{q[2]:.1f}), 전체 거리÷전체 시간 {sum(x['runDistKm'] for x in L) / sum(x['runTimeMin'] for x in L) * 60:.1f}")
