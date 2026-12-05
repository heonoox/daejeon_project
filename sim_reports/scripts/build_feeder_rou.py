# 팀 최종 지선 2개(ppt/대화_분석/지선_SUMO_정류장.json: 방향별 SUMO busStop)를 SUMO 노선·운행표로.
# 갈 때·올 때를 따로 된 운행(끝 유턴 길 없음), 정류장 사이는 버스가 다닐 수 있는 최단 경로(차로 방향은 SUMO 도로 연결 그대로)
# 운행: 05:30~23:30, 8분 배차, 양 끝에서 각각 출발 → 방향마다 136회 (팀 Q&A 65, 트램 운행 시간에 맞춤)
# 차량 형식은 기존 시간표(schedule_weekday_day_norr_cap57.rou.xml)와 같음: type="bus"(그 파일에 정의), stop 20초, line=노선 id
# 사용: python3 build_feeder_rou.py <net.xml.gz> <bus_stops_v5.add.xml> 지선_SUMO_정류장.json feeders_final.rou.xml
import json, re, sys, sumolib
NET, ADD, JS, OUT = sys.argv[1:5]
FIRST, LAST, HW = 5 * 3600 + 1800, 23 * 3600 + 1800, 480
net = sumolib.net.readNet(NET)
BS = {sid: (lane, float(sp), float(ep)) for sid, lane, sp, ep in re.findall(r'<busStop id="(stop_[^"]+)" name="[^"]*" lane="([^"]+)" startPos="([\d.]+)" endPos="([\d.]+)"', open(ADD, encoding='utf-8').read())}
D = json.load(open(JS, encoding='utf-8'))
edge = lambda sid: net.getLane(BS[sid][0]).getEdge()
routes, veh = [], []
for key, rid in (('석교 지선', 'feeder_seokgyo'), ('산성 지선', 'feeder_sanseong')):
    for d, tag in (('갈때', 'go'), ('올때', 'back')):
        st = [(s['이름'], s['SUMO_busStop']) for s in D[key][d]]
        assert all(s[1] in BS for s in st), [s for s in st if s[1] not in BS]
        edges = [edge(st[0][1])]
        for p, x in zip(st, st[1:]):
            a, b = edges[-1], edge(x[1])
            if a == b and BS[x[1]][1] >= BS[p[1]][1]: continue
            path, _ = net.getShortestPath(a, b, vClass='bus')
            if path is None: raise SystemExit('끊김 %s %s %s -> %s' % (key, d, p[0], x[0]))
            edges += list(path[1:])
        r = '%s_%s' % (rid, tag)
        dpos, apos = max(BS[st[0][1]][1] - 5, 0), BS[st[-1][1]][2]  # 첫 정류장 바로 앞에서 출발, 끝 정류장에서 끝(정류장 앞뒤 빈 주행 없음)
        stops = '\n'.join('        <stop busStop="%s" duration="20"/>  <!-- %s -->' % (s[1], s[0]) for s in st)
        routes.append('    <route id="%s" edges="%s">\n%s\n    </route>' % (r, ' '.join(e.getID() for e in edges), stops))
        veh += [(t, '    <vehicle id="%s.%d" type="bus" route="%s" depart="%d" departPos="%.1f" arrivalPos="%.1f" line="%s"/>' % (r, i, r, t, dpos, apos, r)) for i, t in enumerate(range(FIRST, LAST + 1, HW))]
        print(r, '정류장 %d곳, 엣지 %d개, 운행 %d회' % (len(st), len(edges), len(range(FIRST, LAST + 1, HW))))
veh.sort(key=lambda v: v[0])
open(OUT, 'w', encoding='utf-8').write('<routes>\n' + '\n'.join(routes) + '\n' + '\n'.join(v for _, v in veh) + '\n</routes>\n')
