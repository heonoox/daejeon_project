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
    for lim in (15,20):
        r=(100*sum(x[0] for x in T if x[2]<=lim)/P,100*sum(x[0] for x in T if x[3]<=lim)/P,
           100*sum(x[1] for x in T if x[4]<=lim)/E,100*sum(x[1] for x in T if x[5]<=lim)/E)
        print(tag,lim,'분 | 시민(1.0) 걷기 %.1f  걷기+버스 %.1f | 노인(0.7) 걷기 %.1f  걷기+버스 %.1f'%r)
