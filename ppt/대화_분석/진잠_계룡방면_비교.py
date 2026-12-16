import json, math, os
# 진잠 계룡 방면: 출발(송정1통·방동4통) × 경유 × 트램역 조합의 걸어갈 수 있는 노인·빨라진 노인·기존 노선 겹침 비교. 실행: python3 ppt/대화_분석/진잠_계룡방면_비교.py
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../feeder_jinjam.py")).read()
ns={"__file__": os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../feeder_jinjam.py"))}; exec(src[:src.index("cands = []")],ns); globals().update(ns)
print("시작 후보",[n for _,n in STARTS])
print("진잠 노인 전체",sum(o["e"] for o in oas),"꼭필요",sum(o["e"] for o in oas if o["need"]))
# 시작 정류장 근처 노인
for p,n in STARTS:
    e=sum(o["e"] for o in oas if d(o["c"],p)<=WALK_M); ne=sum(o["e"] for o in oas if o["need"] and d(o["c"],p)<=NEED_M)
    if e or ne: print("  ",n,"485m 노인",round(e),"꼭필요(700m)",round(ne))
tn="진잠네거리(구봉산)"
for sn in ["송정1통","방동4통"]:
    if sn not in ST: continue
    for vn in [None,"진잠향교","원내네거리","교촌동"]:
        via=next(((p,n) for p,n in VIAS[1:] if n==vn),None) if vn else None
        if vn and not via: print("no via",vn); continue
        for t in TERMS:
            sp=next(p for p,n in STARTS if n==sn)
            if via is None: L1,pts=walk(TT[t],sp); pts=pts[::-1]
            else:
                a,p1=walk(ST[sn],via[0]); b,p2=walk(TT[t],via[0]); L1,pts=a+b,p1+p2[::-1]
            km=L1/1000; cyc=2*km/14.4*60+10; h=16 if cyc<=80 else 24
            gain,stops,per=evaluate(pts,km,h)
            cov=sum(o["e"] for o in oas if any(d(o["c"],p)<=(NEED_M if o["need"] else WALK_M) for _,n,p in stops[:-1]))
            ov=overlap(pts); top=sorted(((v,routes[r]["routeNo"]) for r,v in ov.items() if r in routes),reverse=True)[:4]
            print(sn,vn,t,round(km,1),round(cyc),h,"정류장",len(stops),"걸어갈수있는노인",round(cov),"빨라진",round(sum(q['노인'] for q in per.values())),"겹침",[(n,round(100*v)) for v,n in top])
