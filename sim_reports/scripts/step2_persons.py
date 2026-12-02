# 2단계: 평일 승하차 데이터 -> SUMO 승객(person). 승객은 승차 정류장에서 기다렸다 자기 노선(line)을 타고 하류 정류장에서 내림.
import json, re, random, collections, math
D='/home/user/daejeon_project/public/data'
SB='/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
rng=random.Random(20261201)
sched=open(SB+'/sim/schedule_weekday_day.rou.xml',encoding='utf-8').read()
RS={rid:re.findall(r'(?:busStop|trainStop)="([^"]+)"',body) for rid,body in re.findall(r'<route id="([^"]+)" edges="[^"]+">(.*?)</route>',sched,re.S)}
sid={m.group(1):m.group(2) for m in re.finditer(r'<busStop id="([^"]+)"[^>]*>\s*<param key="stopId" value="([^"]+)"',open(SB+'/bus_stops.add.xml',encoding='utf-8').read())}
P=[]; stat=collections.Counter()
def n_of(x): return int(x)+(1 if rng.random()<x-int(x) else 0)
def pick(c,w):
    s=sum(w)
    if s<=0: return rng.choice(c)
    r=rng.random()*s
    for x,y in zip(c,w):
        r-=y
        if r<=0: return x
    return c[-1]
LEGS=[]
def add(line,o,d,t,tag,xfer=False):
    LEGS.append(dict(line=line,o=o,d=d,t=t,tag=tag,x=xfer))
# 버스
BR=json.load(open(D+'/bus/route_stop_ridership.json'))['routes']
for rid,S in RS.items():
    if not rid.startswith('bus_'): continue
    r=BR.get(rid[4:])
    if not r: stat['자료 없는 버스노선']+=1; continue
    ids=[sid.get(s) for s in S]; day={k:v['byDay'].get('평일',{}) for k,v in r['stops'].items()}
    seen=set()
    for i,k in enumerate(ids):
        if k in seen or k not in day or i==len(S)-1: continue
        seen.add(k)
        down=list(range(i+1,len(S)))
        for h,v in day[k].items():
            H=int(h[:2]); n=n_of(v['board'])
            if not n: continue
            w=[sum(day.get(ids[j],{}).get(f'{x:02d}:00',{}).get('alight',0) for x in (H,H+1)) for j in down]
            xf=min(1,v.get('transfer',0)/v['board']) if v['board'] else 0
            for _ in range(n): add(rid,S[i],S[pick(down,w)],H*3600+rng.random()*3600,'pb',rng.random()<xf); stat['버스']+=1
# 지하철
SR=json.load(open(D+'/subway/subway_station_ridership.json'))['stations']
def rail_idx(rid):  # 역번호 -> 그 방향 경로에서의 정차 인덱스
    out={}
    for i,s in enumerate(RS[rid]):
        st=s.split('_')[2] if s.endswith('_start') else s.split('_')[3]
        out.setdefault(st,[]).append(i)
    return out
dn,up='rail_subway1_하행_판암_반석','rail_subway1_상행_반석_판암'; Idn,Iup=rail_idx(dn),rail_idx(up)
for st,v in SR.items():
    day=v['byDay'].get('평일',{}); others=[x for x in SR if x!=st]
    for h,b in day.items():
        H=int(h[:2]); n=n_of(b['board'])
        w=[sum(SR[x]['byDay'].get('평일',{}).get(f'{y:02d}:00',{}).get('alight',0) for y in (H,H+1)) for x in others]
        for _ in range(n):
            d=pick(others,w); line,I=(dn,Idn) if int(d)>int(st) else (up,Iup)
            add(line,RS[line][I[st][0]],RS[line][I[d][-1]],H*3600+rng.random()*3600,'ps'); stat['지하철']+=1
# 트램: 웹 지도(TransitMap.jsx tramOccupancyContext/peakAdjustedBoardFrac)와 같은 방식
#  역별 하루 승차 = realisticEstimate, 시간대 비중 = 지하철 평일 시간대 승차 비중, 첨두(07,08,17,18시)/비첨두 몫만 역별 boardPeakSharePct로 재배분
#  내릴 역 가중치 = 그 역 하루 추정치(웹의 alight = 하루치 x 시간대 하차비중과 같은 시간대면 비례)
#  운행(05:30~00:30)이 없는 00~04시 몫은 05~23시로 비례 재배분. 같은 노선(본선/연축/진잠) 안에서만 이동.
bf=collections.Counter()
for v in SR.values():
    for h,b in v['byDay'].get('평일',{}).items(): bf[int(h[:2])]+=b['board']
tb=sum(bf.values()); bf={h:x/tb for h,x in bf.items()}
PEAK={7,8,17,18}; cityPeak=sum(bf.get(h,0) for h in PEAK)
TF={str(f['properties']['stationId']):f['properties'] for f in json.load(open(D+'/tram/tram_ridership_estimate.geojson'))['features']}
def frac(h,ps):
    c=bf.get(h,0)
    return ps*c/cityPeak if h in PEAK else (1-ps)*c/(1-cityPeak)
lines={'본선':['rail_tram2_본선_하행_서대전역순환','rail_tram2_본선_상행_서대전역순환'],'연축':['rail_tram2_연축지선_하행_용전_연축','rail_tram2_연축지선_상행_연축_용전'],'진잠':['rail_tram2_진잠지선_하행_관저네거리_진잠네거리','rail_tram2_진잠지선_상행_진잠네거리_관저네거리']}
home={**{str(i):'본선' for i in range(201,241)},**{x:'연축' for x in ('241','242','243','244')},'245':'진잠'}
for st,pr in TF.items():
    grp=home[st]; L2=lines[grp]; I={l:rail_idx(l) for l in L2}
    sts=sorted(set(I[L2[0]])|set(I[L2[1]])); others=[x for x in sts if x!=st]
    fr={h:frac(h,pr['boardPeakSharePct']) for h in range(24)}; z=sum(fr[h] for h in range(5,24))
    for H in range(5,24):
        for _ in range(n_of(pr['realisticEstimate']*fr[H]/z)):
            d=pick(others,[TF[x]['realisticEstimate'] for x in others]); best=None
            for l in L2:
                if st in I[l] and d in I[l]:
                    a=I[l][st][0]; bb=[j for j in I[l][d] if j>a]
                    if bb and (best is None or bb[0]-a<best[2]): best=(l,a,bb[0]-a,bb[0])
            if best: add(best[0],RS[best[0]][best[1]],RS[best[0]][best[3]],H*3600+rng.random()*3600,'pt'); stat['트램']+=1
            else: stat['트램 한 운행 안에 못 가는 쌍']+=1
# 환승 잇기: 환승 표시된 버스 구간마다, 승차 정류장 300m 안에서 다른 노선으로 내린 구간(같은 시간대 또는 1시간 전 출발)을 찾아 한 사람으로 이음
import math
net=open(SB+'/osm_lean_v39.net.xml').read()
LS={m.group(1):[tuple(map(float,q.split(','))) for q in m.group(2).split()] for m in re.finditer(r'<lane id="([^"]+)"[^>]*shape="([^"]+)"',net)}
def at(P,d):
    for a_,b_ in zip(P,P[1:]):
        l=math.dist(a_,b_)
        if d<=l: return (a_[0]+(b_[0]-a_[0])*d/(l or 1),a_[1]+(b_[1]-a_[1])*d/(l or 1))
        d-=l
    return P[-1]
XY={}
for f in (SB+'/bus_stops.add.xml',SB+'/rail_stops.add.xml'):
    for m in re.finditer(r'<(?:busStop|trainStop) id="([^"]+)"[^>]*lane="([^"]+)" startPos="([^"]+)" endPos="([^"]+)"',open(f,encoding='utf-8').read()):
        XY[m.group(1)]=at(LS[m.group(2)],(float(m.group(3))+float(m.group(4)))/2)
grid=collections.defaultdict(list)
for k,(x,y) in XY.items(): grid[(int(x//300),int(y//300))].append(k)
def near(sid):
    x,y=XY[sid]; return {k for gx in (-1,0,1) for gy in (-1,0,1) for k in grid[(int(x//300)+gx,int(y//300)+gy)] if math.dist(XY[k],(x,y))<=300}
# 보행 연결 성분: 보행 가능한 도로를 노드(교차로)로 묶어, 같은 성분 안의 정류장끼리만 걸어서 갈아탈 수 있다고 봄
par={}
def fnd(x):
    while par.get(x,x)!=x: par[x]=par.get(par[x],par[x]); x=par[x]
    return x
def uni(a,b): par[fnd(a)]=fnd(b)
def pedok(a):
    al=re.search(r' allow="([^"]*)"',a); di=re.search(r' disallow="([^"]*)"',a)
    return ('pedestrian' in al.group(1)) if al else not (di and 'pedestrian' in di.group(1))
for m in re.finditer(r'<edge id="([^":][^"]*)" from="([^"]+)" to="([^"]+)"[^>]*>(.*?)</edge>',net,re.S):
    if any(pedok(x) for x in re.findall(r'<lane [^>]*>',m.group(4))): uni(m.group(2),m.group(3)); uni('E:'+m.group(1),m.group(2))
stopedge={}
for f in (SB+'/bus_stops.add.xml',SB+'/rail_stops.add.xml'):
    t=open(f,encoding='utf-8').read()
    for m in re.finditer(r'<busStop id="([^"]+)"[^>]*lane="([^"]+)_\d+"',t): stopedge[m.group(1)]=m.group(2)
    for m in re.finditer(r'<trainStop id="([^"]+)"[^>]*>\s*<access lane="([^"]+)_\d+"',t): stopedge[m.group(1)]=m.group(2)
comp=lambda sid: fnd('E:'+stopedge[sid]) if sid in stopedge else None
for i,L in enumerate(LEGS): L['i']=i; L['prev']=None; L['next']=None
feed=collections.defaultdict(list)   # (내린 정류장, 출발 시간대) -> 구간
for L in sorted(LEGS,key=lambda z:z['t']): feed[(L['d'],int(L['t']//3600))].append(L)
ptr=collections.Counter(); linked=0; tried=0
for L in sorted(LEGS,key=lambda z:z['t']):
    if not L['x']: continue
    tried+=1; H=int(L['t']//3600); got=None
    for st in near(L['o']):
        for h in (H,H-1):
            for c in feed.get((st,h),()):
                if c['next'] is None and c['line']!=L['line'] and c['t']<L['t'] and c is not L and (c['d']==L['o'] or (comp(c['d']) is not None and comp(c['d'])==comp(L['o']))):
                    got=c; break
            if got: break
        if got: break
    if got: got['next']=L; L['prev']=got; linked+=1
stat['환승 표시된 버스 승차']=tried; stat['앞 구간과 이어진 환승']=linked
# 버스→지하철·트램: 철도 승차엔 환승 표시가 없음. 역마다 (철도→버스 환승 수)만큼 반대 방향도 있다고 보고(왕복 대칭),
#  그 역에서 타는 철도 구간 중 앞 구간이 없는 것에, 300m 안·보행 연결·1시간 안에 다른 노선 버스에서 내린 구간을 이어 붙임
def stn(s): return s.split('_')[2] if s.endswith('_start') else s.split('_')[3]
target=collections.Counter(stn(L['d']) for L in LEGS if L['tag'] in ('ps','pt') and L['next'] is not None)
done=collections.Counter(); rl=[L for L in LEGS if L['tag'] in ('ps','pt') and L['prev'] is None]; rng.shuffle(rl)
for L in rl:
    s=stn(L['o'])
    if done[s]>=target[s]: continue
    H=int(L['t']//3600); chain=set(); z=L
    while z is not None: chain.add(z['i']); z=z['next']
    got=None
    for st in near(L['o']):
        for h in (H,H-1):
            for c in feed.get((st,h),()):
                if c['tag']=='pb' and c['next'] is None and c['t']<L['t'] and c['i'] not in chain and comp(c['d']) is not None and comp(c['d'])==comp(L['o']):
                    got=c; break
            if got: break
        if got: break
    if got: got['next']=L; L['prev']=got; done[s]+=1
stat['버스→철도 목표(철도→버스 대칭)']=sum(target.values()); stat['버스→철도 이은 환승']=sum(done.values())
stat['버스→트램']=sum(1 for L in LEGS if L['tag']=='pt' and L['prev'] is not None and L['prev']['tag']=='pb')
stat['버스→지하철']=sum(1 for L in LEGS if L['tag']=='ps' and L['prev'] is not None and L['prev']['tag']=='pb')
P=[]
for L in LEGS:
    if L['prev'] is not None: continue
    chain=[L]
    while chain[-1]['next'] is not None: chain.append(chain[-1]['next'])
    body=[f'        <stop busStop="{chain[0]["o"]}" duration="0"/>']
    for k,c in enumerate(chain):
        if k and c['o']!=chain[k-1]['d']: body.append(f'        <walk busStop="{c["o"]}"/>')
        body.append(f'        <ride busStop="{c["d"]}" lines="{c["line"]}"/>')
    pid=f"{chain[0]['tag']}{len(P)}"+('x' if len(chain)>1 else '')
    P.append((chain[0]['t'],f'    <person id="{pid}" depart="{chain[0]["t"]:.0f}">\n'+'\n'.join(body)+'\n    </person>'))
stat['사람 수(환승 이은 뒤)']=len(P); stat['2번 이상 탄 사람']=sum(1 for _,x in P if '<ride' in x and x.count('<ride')>1)
P.sort(key=lambda x:x[0])
open(SB+'/sim/persons_weekday_day.rou.xml','w',encoding='utf-8').write('<routes>\n'+'\n'.join(x for _,x in P)+'\n</routes>\n')
print(dict(stat),'| 총 구간',len(LEGS))
