# 동마다 '트램역까지 지선(24분 배차)'을 놓으면: 노인 트램역 시간이 얼마나 줄고, 버스가 몇 대 드나
import json, math
R='/home/user/daejeon_project/'
src=open(R+'analysis_target_dongs/rank.py').read().replace('os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")', repr(R))
pre=src[:src.index('# 동별 누적')]
exec(pre)
TARGET=('석교동','산성동','진잠동','산내동','신탄진동','구즉동','노은3동','학하동')
dg={f["properties"]["dong"]:f["geometry"] for f in dongs if f["properties"]["dong"] in TARGET}
P_={d:[] for d in TARGET}
for oa in oas:
    e=oa["properties"]["elderlyPop"] or 0
    if not e: continue
    c=centroid(oa["geometry"])
    d=next((k for k,g in dg.items() if inside(c[0],c[1],g)),None)
    if not d: continue
    d_tram=min(dist(c,t) for t in tram); bus=INF
    for p,sid,rids in stop_pts:
        w=dist(c,p)
        if w>WALK_M: continue
        for rid in rids:
            r=ride.get(rid,{}).get(sid,INF)
            if r<INF: bus=min(bus,w*WALK_MIN_PER_M+wait[rid]+r*BUS_MIN_PER_M)
    now=min(d_tram*WALK_MIN_PER_M,bus)
    feeder=200*WALK_MIN_PER_M+12+d_tram*1.3*BUS_MIN_PER_M   # 지선 정류장까지 200 m, 대기 24÷2분, 지선 직선×1.3
    P_[d].append((e,now,min(now,feeder),d_tram))
for d,L in P_.items():
    E=sum(x[0] for x in L); now=sum(x[0]*x[1] for x in L)/E; aft=sum(x[0]*x[2] for x in L)/E
    gain_people=sum(x[0] for x in L if x[2]<x[1]-0.01)
    s=sorted(L,key=lambda x:x[3]); acc=0
    for x in s:
        acc+=x[0]
        if acc>=0.9*E: d90=x[3]; break
    cyc=2*d90*1.3*BUS_MIN_PER_M+18; buses=math.ceil(cyc/24)
    print(f"{d}: 노인 {E}, 트램역 시간 {now:.1f}→{aft:.1f}분 (−{now-aft:.1f}), 지선이 더 빠른 노인 {gain_people}, 90%까지 {d90/1000:.1f}km, 24분 배차 버스 {buses}대")
L=P_['산내동']; print(len(L), sum(1 for x in L if x[2]<x[1]-0.01), sum(x[0] for x in L if x[2]<x[1]-0.01), sum(x[0] for x in L))
for x in sorted(L,key=lambda x:-x[0])[:8]: print([round(v,1) for v in x])
