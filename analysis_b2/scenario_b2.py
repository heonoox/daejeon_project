import json, math, sys, numpy as np
from collections import defaultdict
import os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','public','data')+os.sep
J=lambda p: json.load(open(D+p,encoding='utf-8'))
routes={r['routeId']:r for r in J('bus/bus_route_list.json')['routes']}
seqs=J('bus/bus_route_stops.json')
stops={f['properties']['stopId']:f for f in J('bus/bus_stops.geojson')['features']}
tram=[f['geometry']['coordinates'] for f in J('tram/daejeon_tram_stations.geojson')['features']]
overlap=J('analysis/bus_tram_overlap.json')['routes']
ride=J('bus/route_stop_ridership.json')['routes']
pop=J('population/daejeon_population_oa.geojson')['features']

LAT0=36.35; KX=111320*math.cos(math.radians(LAT0)); KY=110540
def xy(lng,lat): return np.array([lng*KX, lat*KY])
tramxy=np.array([xy(*c) for c in tram])
def dtram(lng,lat): return np.min(np.hypot(*(tramxy-xy(lng,lat)).T))

# tram line densified points
shape=J('tram/daejeon_tram_line_shape.json')
pts=[]
def walk(o):
    if isinstance(o,dict):
        for v in o.values(): walk(v)
    elif isinstance(o,list):
        if len(o)==2 and all(isinstance(x,(int,float)) for x in o): pts.append(o)
        else:
            for v in o: walk(v)
walk(shape)
P=np.array(pts,float)
if P[:,0].mean()<90: P=P[:,::-1]   # ensure lng,lat
dense=[]
for a,b in zip(P[:-1],P[1:]):
    A,B=xy(*a),xy(*b); n=max(1,int(np.hypot(*(B-A))/20))
    for t in np.linspace(0,1,n,endpoint=False): dense.append(A+(B-A)*t)
dense=np.array(dense)
def dline(lng,lat): return np.min(np.hypot(*(dense-xy(lng,lat)).T))

TH=float(sys.argv[1]) if len(sys.argv)>1 else 15
STATION_R=300; LINE_R=100; TRAM_HW=8.0; DETOUR=1.3

cand=[o['routeId'] for o in overlap if o['overlapPercent']>=TH]

# A: route-stop service sets (unique per stop)
serve=defaultdict(set)
for rid,seq in seqs.items():
    if rid not in routes: continue
    for s in seq: serve[s['stopId']].add(rid)

removed=defaultdict(set)   # rid -> stopIds
newhw={rid:routes[rid]['intervalMin'] for rid in routes}
info=[]
for rid in cand:
    seq=seqs[rid]; rem=set()
    for s in seq:
        if dtram(s['lng'],s['lat'])<=STATION_R and dline(s['lng'],s['lat'])<=LINE_R: rem.add(s['stopId'])
    # length share removed (straight segments, both ends removed)
    tot=cut=0
    for a,b in zip(seq[:-1],seq[1:]):
        d=np.hypot(*(xy(a['lng'],a['lat'])-xy(b['lng'],b['lat'])))
        if d>3000: continue
        tot+=d
        if a['stopId'] in rem and b['stopId'] in rem: cut+=d
    ratio=cut/tot if tot else 0
    r=routes[rid]; buses=r['runTimeMin']/r['intervalMin']
    newhw[rid]=r['intervalMin']*(1-ratio)
    removed[rid]=rem
    # affected riders weekday 07-09
    rb=ra=0
    for sid in rem:
        st=ride.get(rid,{}).get('stops',{}).get(sid)
        if not st: continue
        for h in ('07:00','08:00'):
            v=st['byDay'].get('평일',{}).get(h)
            if v: rb+=v['board']; ra+=v['alight']
    info.append(dict(routeId=rid,routeNo=r['routeNo'],stopsTotal=len(seq),stopsRemoved=sum(1 for s in seq if s['stopId'] in rem),
        cutShare=round(ratio*100,1),buses=round(buses,1),hwOld=r['intervalMin'],hwNew=round(newhw[rid],1),
        board0709=round(rb,1),alight0709=round(ra,1)))

def stop_hw(sid, scen):
    rs=serve[sid]
    if scen=='B': rs={r for r in rs if sid not in removed.get(r,())}
    inv=sum(1/(newhw[r] if scen=='B' else routes[r]['intervalMin']) for r in rs if routes[r]['intervalMin'])
    return 1/inv if inv>0 else None

sids=[s for s in serve if s in stops]
SXY=np.array([xy(*stops[s]['geometry']['coordinates']) for s in sids])
hwA=np.array([stop_hw(s,'A') or 1e9 for s in sids]); hwB=np.array([stop_hw(s,'B') or 1e9 for s in sids])
def cent(g):
    c=g['coordinates']; ring=c[0][0] if g['type']=='MultiPolygon' else c[0]
    a=np.array(ring); return a[:,0].mean(),a[:,1].mean()
rows=[]
for f in pop:
    p=f['properties']; lng,lat=cent(f['geometry']); o=xy(lng,lat)
    d=np.hypot(*(SXY-o).T)*DETOUR; dt=np.hypot(*(tramxy-o).T)*DETOUR
    res={}
    for spd,tag in ((1.0,'g'),(0.7,'e')):
        w=d/spd/60; wt=dt/spd/60
        tramc=np.min(wt+TRAM_HW/2)
        res['A'+tag]=min(np.min(w+hwA/2),tramc); res['B'+tag]=min(np.min(w+hwB/2),tramc)
    rows.append((p['totalPop'],p['elderlyPop'],res))
def summ(th=1.0):
    out={}
    for tag,wkey in (('g',0),('e',1)):
        worse=better=0; wsum=0; n=0; meanA=meanB=0; W=0
        for r in rows:
            pw=r[wkey] or 0; dA=r[2]['A'+tag]; dB=r[2]['B'+tag]
            meanA+=pw*dA; meanB+=pw*dB; W+=pw
            if dB-dA>th: worse+=pw
            if dA-dB>th: better+=pw
        out['all' if tag=='g' else 'elderly']=dict(worse=int(worse),better=int(better),meanA=round(meanA/W,2),meanB=round(meanB/W,2))
    return out
res=dict(rule=dict(overlapThreshold=TH,stationRadius=STATION_R,lineRadius=LINE_R,tramHeadwayPeak=TRAM_HW,detour=DETOUR,walk='1.0 m/s, elderly 0.7 m/s'),
    routes=info, summary_1min=summ(1.0), summary_3min=summ(3.0))
print(json.dumps(res,ensure_ascii=False,indent=1))
json.dump(res,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','public','data','final',f'scenario_b2_th{int(TH)}.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
