import json,math,os
R='/home/user/daejeon_project/'
src=open(R+'analysis_target_dongs/rank.py').read()
exec(src[src.index('def dist'):src.index('def pct')])
dongs=json.load(open(R+"public/data/population/daejeon_elderly_dong_gu.json"))["dong"]["features"]
oas=json.load(open(R+"public/data/population/daejeon_population_oa.geojson"))["features"]
TS=json.load(open(R+"public/data/tram/daejeon_tram_stations.geojson"))["features"]

tram=[f['geometry']['coordinates'] for f in TS]
for dn in ('석교동','산성동','진잠동','산내동','신탄진동','구즉동','노은3동','학하동','전민동'):
    g=next(f for f in dongs if f['properties']['dong']==dn)['geometry']
    pts=[]
    for oa in oas:
        e=oa['properties']['elderlyPop'] or 0
        if not e: continue
        c=centroid(oa['geometry'])
        if inside(c[0],c[1],g): pts.append((min(dist(c,t) for t in tram),e,c))
    pts.sort(key=lambda x:x[0]); tot=sum(p[1] for p in pts); acc=0; q={}
    for d,e,_ in pts:
        acc+=e
        for p in (0.5,0.9):
            if p not in q and acc>=p*tot: q[p]=d
    print(dn,'노인',tot,'중앙',round(q[0.5]),'90%',round(q[0.9]),'최대',round(pts[-1][0]),'2km넘는',sum(p[1] for p in pts if p[0]>2000),'3km넘는',sum(p[1] for p in pts if p[0]>3000))
