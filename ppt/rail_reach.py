"""문제제기용: 철도역(1호선 22 + 트램 45)까지 15·20분 안에 닿는 비율, 시민 vs 노인.
  걷기만 / 걷기 + 버스 한 번(갈아타지 않음) 중 빠른 쪽.
  걷기 = 직선 x 1.3 ÷ 속도 (시민 1.0 m/s, 65세 이상 0.7 m/s), 정류장은 700 m 안
  버스 = 대기(배차 ÷ 2) + 탑승(진행 방향으로 처음 만나는 '역 300 m 안 정류장'까지, 14.4 km/h)
  shortcut: 내린 정류장 -> 역 걷기(≤300 m)는 넣지 않음, 도로망 거리로 바꿀 때 같이 넣기
  계산식은 analysis_target_dongs/rank.py 의 dist·centroid·ride_to_tram 을 그대로 씀
실행: python3 ppt/rail_reach.py  (저장소 루트, 약 1분) -> ppt/rail_reach_result.json
"""
import os
import json,math
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+os.sep
INF=float('inf')
src=open(R+'analysis_target_dongs/rank.py').read()
exec(src[src.index('def dist'):src.index('def pct')])
exec(src[src.index('def ride_to_tram'):src.index('dongs = json')].replace('TRAM_STOP_M','300'))
J=lambda p:json.load(open(R+p))
oas=J('public/data/population/daejeon_population_oa.geojson')['features']
tram=[f['geometry']['coordinates'] for f in J('public/data/tram/daejeon_tram_stations.geojson')['features']]
sub=[f['geometry']['coordinates'] for f in J('public/data/subway/daejeon_subway_stations.geojson')['features']]
stops=J('public/data/bus/bus_stops.geojson')['features']
routes={r['routeId']:r for r in J('public/data/bus/bus_route_list.json')['routes']}
seqs=J('public/data/bus/bus_route_stops.json')
BUS=60/14400
dongs=J('public/data/population/daejeon_elderly_dong_gu.json')['dong']['features']
dong_of=lambda c:next((f['properties']['gu']+' '+f['properties']['dong'] for f in dongs if inside(c[0],c[1],f['geometry'])),None)
out={}
for tag,st in [('1호선만',sub),('1호선+트램',sub+tram)]:
    ride={rid:ride_to_tram(seq,st) for rid,seq in seqs.items() if routes.get(rid,{}).get('intervalMin')}
    wait={rid:routes[rid]['intervalMin']/2 for rid in ride}
    T=[]
    for o in oas:
        p=o['properties'];t=p['totalPop'] or 0;e=p['elderlyPop'] or 0
        if not t: continue
        c=centroid(o['geometry'])
        dw=min(dist(c,s) for s in st)
        opt=[]
        for f in stops:
            w=dist(c,f['geometry']['coordinates'])
            if w>700: continue
            for rid in f['properties']['routeIds']:
                r=ride.get(rid,{}).get(f['properties']['stopId'],INF)
                if r<INF: opt.append((w,wait[rid]+r*BUS))
        tm=lambda v:min([dw*1.3/v/60]+[w*1.3/v/60+x for w,x in opt])
        T.append((t,e,dw*1.3/60,tm(1.0),dw*1.3/0.7/60,tm(0.7),dong_of(c) if tag=='1호선+트램' else None))
    P=sum(x[0] for x in T);E=sum(x[1] for x in T)
    for lim in (15,20):
        r=(100*sum(x[0] for x in T if x[2]<=lim)/P,100*sum(x[0] for x in T if x[3]<=lim)/P,
           100*sum(x[1] for x in T if x[4]<=lim)/E,100*sum(x[1] for x in T if x[5]<=lim)/E)
        out[f'{tag}_{lim}분']=dict(zip(['시민_걷기','시민_걷기버스','노인_걷기','노인_걷기버스'],[round(v,1) for v in r]))
        print(tag,lim,'분 | 시민(1.0) 걷기 %.1f  걷기+버스 %.1f | 노인(0.7) 걷기 %.1f  걷기+버스 %.1f'%r)
# 1호선+트램: 버스를 타도 30분 넘는 노인이 어느 동에 몰려 있나 (T는 마지막 루프 = 1호선+트램)
from collections import defaultdict
far=defaultdict(float); tot=defaultdict(float)
for x in T:
    tot[x[6]]+=x[1]; far[x[6]]+=x[1]*(x[5]>30)
F=sum(far.values())
rank=sorted(((d,round(far[d]),round(100*far[d]/tot[d],1)) for d in far if far[d]>0),key=lambda r:-r[1])
acc=0;top=[]
for d,n,pc in rank:
    acc+=n;top.append({'동':d,'30분넘는노인':n,'동노인중비율':pc,'누적비율':round(100*acc/F,1)})
def med(i,w):  # 인구 가중 중앙값
    a=0;h=sum(x[w] for x in T)/2
    for x in sorted(T,key=lambda x:x[i]):
        a+=x[w]
        if a>=h: return round(x[i],1)
out['중앙값_분']={'시민_걷기버스':med(3,0),'노인_걷기버스':med(5,1)}
out['30분넘는노인']={'합계':round(F),'전체노인중비율':round(100*F/E,1),'동수':len(rank),'동별':top}
print('30분 넘는 노인',round(F),'명, 걸친 동',len(rank),'개')
for r in top[:15]: print(r)
assert abs(sum(far.values())-sum(x[1] for x in T if x[5]>30))<1  # 동에 빠짐없이 배정
assert None not in far or far[None]==0, far.get(None)
assert all(v['시민_걷기']<=v['시민_걷기버스'] and v['노인_걷기']<=v['노인_걷기버스'] for k,v in out.items() if k.endswith('분') and '_' in k and k[0]=='1')  # 버스를 더하면 줄 수 없음
assert out['1호선만_15분']['노인_걷기버스']<=out['1호선+트램_15분']['노인_걷기버스']  # 역이 늘면 줄 수 없음
json.dump(out,open(R+'ppt/rail_reach_result.json','w'),ensure_ascii=False,indent=1)
