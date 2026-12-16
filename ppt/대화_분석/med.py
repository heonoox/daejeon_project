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
R='/home/user/daejeon_project/'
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
        T.append((t,e,dw*1.3/60,tm(1.0),dw*1.3/0.7/60,tm(0.7)))
    P=sum(x[0] for x in T);E=sum(x[1] for x in T)
    def med(i,w):
        s=sorted((x[i],x[w]) for x in T);tot=sum(x[w] for x in T);a=0
        for v,ww in s:
            a+=ww
            if a>=tot/2: return v
    print(tag,"중앙값 시민 걷기+버스 %.1f분 노인 %.1f분"%(med(3,0),med(5,1)),"| 30분 넘음 시민 %.1f%% 노인 %.1f%%"%(100*sum(x[0] for x in T if x[3]>30)/P,100*sum(x[1] for x in T if x[5]>30)/E),"| 걷기만 30분넘음 노인 %.1f%%"%(100*sum(x[1] for x in T if x[4]>30)/E))
    for lim in ():
        r=(100*sum(x[0] for x in T if x[2]<=lim)/P,100*sum(x[0] for x in T if x[3]<=lim)/P,
           100*sum(x[1] for x in T if x[4]<=lim)/E,100*sum(x[1] for x in T if x[5]<=lim)/E)
        out[f'{tag}_{lim}분']=dict(zip(['시민_걷기','시민_걷기버스','노인_걷기','노인_걷기버스'],[round(v,1) for v in r]))
        print(tag,lim,'분 | 시민(1.0) 걷기 %.1f  걷기+버스 %.1f | 노인(0.7) 걷기 %.1f  걷기+버스 %.1f'%r)
