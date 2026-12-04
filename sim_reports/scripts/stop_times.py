# 각 (정류장, 노선)에 차가 실제로 서는 시각 전체(하루) = 차 출발시각 + 그 정류장까지 걸린 시간(t69a3c 실측 중앙값)
import re,collections,statistics,sys,json
S='/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad'
dep={}; 
for l in open(S+'/sumo_build/sim/schedule_weekday_day_norr_cap57.rou.xml'):
    m=re.search(r'<vehicle id="([^"]+)"[^>]*depart="([\d.]+)"[^>]*line="([^"]+)"',l)
    if m: dep[m.group(1)]=(float(m.group(2)),m.group(3))
off=collections.defaultdict(list)
for l in open(S+'/sumo_build/sim/final/t69a3c/stops.xml'):
    m=re.search(r'id="([^"]+)".*?started="([\d.]+)".*?busStop="([^"]+)"',l)
    if m and m.group(1) in dep: d,L=dep[m.group(1)]; off[(m.group(3),L)].append(float(m.group(2))-d)
off={k:statistics.median(v) for k,v in off.items()}
byline=collections.defaultdict(list)
for v,(d,L) in dep.items(): byline[L].append(d)
T={}
for (bs,L),o in off.items(): T[f'{bs}|{L}']=sorted(d+o for d in byline[L])
json.dump(T,open(S+'/stop_times.json','w'))
print('정류장-노선',len(T),'노선',len(byline))
