# 지선 방향별 노약자 탄 횟수(탄 시각 기준). 사용: fe.py 출력.json 파일:시작:끝[:last] ...
import sys, re, gzip, json, collections
out=sys.argv[1]; A=re.compile(r'(\w+)="([^"]*)"'); c=collections.defaultdict(collections.Counter); seen=set()
for f,a,b,*last in (p.split(':') for p in sys.argv[2:]):
    a,b=float(a),float(b); last=bool(last); cur=None
    try:
        for line in gzip.open(f,'rt',encoding='utf-8'):
            if '<personinfo ' in line: cur=[dict(A.findall(line)),[]]
            elif cur and '<ride ' in line:
                r=dict(A.findall(line)); cur[1].append((r.get('vehicle',''),float(r.get('depart',-1))))
            elif cur and '</personinfo>' in line:
                g,rs=cur; cur=None; dep,dur=float(g['depart']),float(g['duration']); done=dur>=0
                if not((done and a<=dep+dur<b) or (last and (not done or dep+dur>=a))) or g['id'] in seen: continue
                seen.add(g['id'])
                if g.get('type')!='elderly': continue
                for v,t in rs:
                    if v.startswith('feeder_') and t>=0: c[v.rsplit('.',1)[0]][int(t//3600)]+=1
    except EOFError: pass
json.dump({k:dict(v) for k,v in c.items()},open(out,'w'))
