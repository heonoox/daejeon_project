import re,collections,json,sys
S='/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad'
def load(f):
    t=open(f,encoding='utf-8').read()
    return [(re.search(r'id="([^"]+)"',a).group(1),a,b) for a,b in re.findall(r'<person ([^>]*)>(.*?)</person>',t,re.S)]
A=load(S+'/sumo_build/sim/persons_s1_eldmodel_v5t.rou.xml'); B=load(S+'/s2/persons_s2_eldmodel_v5t.rou.xml')
cut={'bus_30300051':'201','bus_30300041':'106','bus_30300072':'605','bus_30300090':'706'}
def stats(P):
    c=collections.Counter(); cel=collections.Counter(); fe=collections.Counter(); feel=collections.Counter(); el=0; feeders={}; deps=[]
    for pid,attr,body in P:
        e='elderly' in attr; el+=e; deps.append(float(re.search(r'depart="([\d.]+)"',attr).group(1)))
        rides=re.findall(r'lines="([^"]+)"',body)
        for lines in rides:
            L=lines.split()
            if L[0] in cut: c[cut[L[0]]]+=1; cel[cut[L[0]]]+=e
            for x in L:
                if x.startswith('feeder_'): fe[x]+=1; feeders[pid]=e
    return dict(사람=len(P),노인=el,첫출발=min(deps),감차노선_탑승=dict(c),감차노선_노인탑승=dict(cel),지선_탑승=dict(fe),지선_타는사람=len(feeders),지선_타는노인=sum(feeders.values())),feeders
a,_=stats(A); b,fb=stats(B)
print(json.dumps({'①':a,'②':b},ensure_ascii=False,indent=1))
# 지선 타는 노인: 출발이 어디(집 걷기 동/정류장)
D={p:(at,bd) for p,at,bd in B}
home=collections.Counter(); 
for p in fb:
    at,bd=D[p]; m=re.search(r'<walk from="([^"]+)"',bd)
    home['집에서 걸어 나옴' if m else '교통카드 정류장 근처']+=1
print(dict(home))
json.dump({'①':a,'②':b,'지선_타는사람_출발':dict(home)},open(S+'/s2/cmp12.json','w'),ensure_ascii=False,indent=1)
