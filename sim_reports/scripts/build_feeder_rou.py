# 팀 최종 지선 2개(ppt/대화_분석/지선_SUMO_정류장.json: 방향별 SUMO busStop)를 SUMO 노선 파일로.
# 정류장 순서 = 갈 때 → 올 때 → (처음으로), 정류장 사이는 버스가 다닐 수 있는 최단 경로(차로 방향·유턴은 SUMO 도로 연결 그대로)
# 사용: python3 build_feeder_rou.py <net.xml.gz> <bus_stops_v5.add.xml> 지선_SUMO_정류장.json feeders_final.rou.xml
import json, re, sys, sumolib
NET, ADD, JS, OUT = sys.argv[1:5]
net = sumolib.net.readNet(NET)
BS = {sid: (lane, float(sp)) for sid, lane, sp in re.findall(r'<busStop id="(stop_[^"]+)" name="[^"]*" lane="([^"]+)" startPos="([\d.]+)"', open(ADD, encoding='utf-8').read())}
D = json.load(open(JS, encoding='utf-8'))
out = ['<routes>', '    <vType id="feeder_bus" vClass="bus" length="11" personCapacity="57"/>']
for key, rid in (('석교 지선', 'feeder_seokgyo'), ('산성 지선', 'feeder_sanseong')):
    st = [(d, s['이름'], s['SUMO_busStop']) for d in ('갈때', '올때') for s in D[key][d]]
    assert all(s[2] in BS for s in st), [s for s in st if s[2] not in BS]
    edge = lambda sid: net.getLane(BS[sid][0]).getEdge()
    edges, lens = [edge(st[0][2])], {'갈때': 0.0, '올때': 0.0}
    for p, x in zip(st, st[1:]):
        a, b = edges[-1], edge(x[2])
        if a == b and BS[x[2]][1] >= BS[p[2]][1]: L = BS[x[2]][1] - BS[p[2]][1]
        else:
            path, cost = net.getShortestPath(a, b, vClass='bus') if a != b else min(
                ((pp + qq[1:], c1 + c2 - o.getLength()) for o in a.getOutgoing() for pp, c1 in [net.getShortestPath(a, o, vClass='bus')] if pp
                 for qq, c2 in [net.getShortestPath(o, b, vClass='bus')] if qq), key=lambda t: t[1], default=(None, 0))
            if path is None: raise SystemExit('끊김 %s %s -> %s' % (key, p[1], x[1]))
            edges += list(path[1:]); L = cost - BS[p[2]][1] - (b.getLength() - BS[x[2]][1])
        lens[x[0]] += L  # 종점 회차는 올 때에 들어감
    stops = '\n'.join('        <stop busStop="%s" duration="20"/>  <!-- %s %s -->' % (s[2], s[0], s[1]) for s in st)
    out.append('    <route id="%s" edges="%s">\n%s\n    </route>' % (rid, ' '.join(e.getID() for e in edges), stops))
    print(key, 'SUMO 갈 때 %.2f km · 올 때(종점 회차 포함) %.2f km, 정차 %d회' % (lens['갈때'] / 1000, lens['올때'] / 1000, len(st)))
out.append('</routes>')
open(OUT, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
