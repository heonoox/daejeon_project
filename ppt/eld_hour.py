# 노인(type=elderly) 시간대별: 탄 횟수(버스·지선·트램·지하철), 전체 대비 비중, 출발 시각별 통행·기다림·걸린 시간
import sys, re, gzip, json, collections, statistics as S
# 사용: eld_hour.py 출력.json 파일:시작:끝[:last] ...
out=sys.argv[1]; parts=[p.split(':') for p in sys.argv[2:]]
cat=lambda v: '지선' if v.startswith('feeder_') else '트램' if v.startswith('rail_tram') else '지하철' if v.startswith('rail_subway') else '버스'
ride=collections.defaultdict(collections.Counter)   # (eld,cat) -> hour -> n
trip=collections.defaultdict(list)                   # hour -> [(wait,dur)] 노인 끝난 통행
ntrip=collections.Counter(); seen=set()
A=re.compile(r'(\w+)="([^"]*)"')
for f,a,b,*last in parts:
    a,b=float(a),float(b); last=bool(last); cur=None
    try:
        for line in gzip.open(f,'rt',encoding='utf-8'):
            if '<personinfo ' in line: cur=[dict(A.findall(line)),[]]
            elif cur and '<ride ' in line:
                r=dict(A.findall(line)); cur[1].append((r.get('vehicle',''),float(r.get('depart',-1))))
            elif cur and '</personinfo>' in line:
                g,rs=cur; cur=None
                dep,dur=float(g['depart']),float(g['duration']); done=dur>=0; arr=dep+dur
                if not((done and a<=arr<b) or (last and (not done or arr>=a))): continue
                if g['id'] in seen: continue
                seen.add(g['id']); e=g.get('type')=='elderly'
                for v,t in rs:
                    if t>=0: ride[(e,cat(v))][int(t//3600)]+=1
                if e:
                    h=int(dep//3600); ntrip[h]+=1
                    if done and rs: trip[h].append((float(g.get('waitingTime',0))/60,dur/60))
    except EOFError: print('잘림',f)
res={'ride':{f'{int(e)}|{c}':dict(v) for (e,c),v in ride.items()},
     'trip':{h:{'n':ntrip[h],'wait':S.median([w for w,_ in L]) if L else None,'dur':S.median([d for _,d in L]) if L else None,'wait20':sum(w>20 for w,_ in L)/len(L) if L else None} for h,L in ((h,trip[h]) for h in sorted(ntrip))}}
json.dump(res,open(out,'w'),ensure_ascii=False); print('승객',len(seen))
