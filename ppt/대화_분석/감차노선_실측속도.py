# 동적분석 3장: 감차 4개 노선·전체 노선 평일 시간대별 실측 버스 속도 (교통포털 구간 속도 조화평균)
import json, statistics as st
d=json.load(open('public/data/bus/route_segment_speed.json'))['routes']
L={x['routeId']:x for x in json.load(open('public/data/bus/bus_route_list.json'))['routes']}
def hourly(rid):
    out={}
    for h in range(5,24):
        v=[w for s in d[rid]['segments'].values() for k,w in (s.get('평일') or {}).items() if k.startswith(f'{h:02d}') and w]
        out[h]=len(v)/sum(1/x for x in v) if v else None   # 조화평균 = 같은 길이 구간 시간 기준
    return out
for no,rid in [('102','30300037'),('201','30300051'),('106','30300041'),('605','30300072'),('706','30300090')]:
    h=hourly(rid); r=L[rid]
    print(no, f"시간표 {r['runDistKm']:.1f}km/{r['runTimeMin']}분={r['runDistKm']/r['runTimeMin']*60:.1f}", ' '.join(f"{k}:{v:.1f}" for k,v in h.items() if v))
allh={h:[] for h in range(5,24)}
for rid in d:
    for h,v in hourly(rid).items():
        if v: allh[h].append(v)
print('전체중앙', ' '.join(f"{h}:{st.median(v):.1f}" for h,v in allh.items() if v))
