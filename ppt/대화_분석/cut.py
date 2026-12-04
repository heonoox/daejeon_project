import json, math
B='public/data/bus/'
L={r['routeId']:r for r in json.load(open(B+'bus_route_list.json'))['routes']}
RS=json.load(open(B+'route_stop_ridership.json'))['routes']
OB=json.load(open(B+'route_stop_onboard_real.json'))['routes']
ov={r['노선']:r for r in json.load(open('ppt/route_overlap_result.json'))['노선별']} if 1 else {}
WD=['월','화','수','목','금']
out=[]
for rid,r in L.items():
    if rid not in RS or rid not in OB or not r['intervalMin'] or not r['runTimeMin']: continue
    h=r['intervalMin']
    # 평일 하루 승차
    board=sum(v['board'] for s in RS[rid]['stops'].values() for d in WD if d in s['byDay'] for v in s['byDay'][d].values())/len(WD)
    # 시간당 최대 재차(정류장·시간 중 최대), 평일 평균
    pk=max(sum(OB[rid].get(d,{}).get(i,{}).get(t,0) for d in WD)/5 for i in OB[rid].get('월',{}) for t in OB[rid]['월'][i])
    out.append(dict(no=r['routeNo'],h=h,run=r['runTimeMin'],board=round(board),pk=round(pk),bus=math.ceil(2*r['runTimeMin']/h)))
print(len(out))
for o in sorted(out,key=lambda o:-o['board'])[:8]: print(o)
for o in out:
    if o['no'] in('102','605'): print(o)
