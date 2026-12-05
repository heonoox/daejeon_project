# 지선 2개를 SUMO로: 경로 좌표를 100m마다 찍어 진행 방향이 같은 도로에 붙이고 버스 최단 경로로 이음(갈 때·올 때 따로).
# 정류장: 지선안 이름과 같은 SUMO 정류장이 그 방향 노선 위에 있으면 정차. 없으면 목록에 표시.
import json, re, math, sumolib, sys
S = sys.argv[1]
net = sumolib.net.readNet(S + '/pcq/sumo/net.xml.gz')
from sumolib.geomhelper import polygonOffsetWithMinimumDistanceToPoint, positionAtShapeOffset
STN = {}
for m in re.finditer(r'<busStop id="(stop_[^"]+)" name="([^"]*)" lane="([^"]+)" startPos="([\d.]+)"', open(S + '/pcq/sumo/bus_stops_v5.add.xml', encoding='utf-8').read()):
    sid, nm, lane, sp = m.groups(); STN.setdefault(net.getLane(lane).getEdge().getID(), []).append((sid, nm, float(sp)))
def sample(xy, step=100):
    out = [xy[0]]; acc = 0
    for a, b in zip(xy, xy[1:]):
        acc += math.dist(a, b)
        if acc >= step: out.append(b); acc = 0
    if out[-1] != xy[-1]: out.append(xy[-1])
    return out
def snap(p, q):  # p 근처, p→q 방향과 같은 버스 도로
    vx, vy = q[0] - p[0], q[1] - p[1]; best = None
    for e, d in net.getNeighboringEdges(p[0], p[1], 35):
        if not e.allows('bus'): continue
        sh = e.getShape(); off = polygonOffsetWithMinimumDistanceToPoint(p, sh)
        a = positionAtShapeOffset(sh, max(off - 1, 0)); b = positionAtShapeOffset(sh, min(off + 1, e.getLength()))
        if (b[0] - a[0]) * vx + (b[1] - a[1]) * vy <= 0: continue
        if best is None or d < best[1]: best = (e, d)
    return best[0] if best else None
def leg(xy):
    pts = sample(xy); edges = []; last = None
    for i, p in enumerate(pts):
        q = pts[i + 1] if i + 1 < len(pts) else p; pp = pts[i - 1] if i else p
        e = snap(p, q if q != p else (2 * p[0] - pp[0], 2 * p[1] - pp[1]))
        if e is None: continue
        if not edges: edges = [e]; last = p; continue
        if e == edges[-1]: last = p; continue
        path, c = net.getShortestPath(edges[-1], e, vClass='bus')
        if path is None or c > 3 * math.dist(last, p) + 300: continue  # 잘못 붙은 점은 건너뜀
        edges += list(path[1:]); last = p
    return edges
A = json.load(open('seokgyo.json'))['석교동']; A = A.get('방사형', A)
B = json.load(open('sanseong.json'))['산성동']['방사형']
out = {}
for key, r in (('seokgyo', A), ('sanseong', B)):
    xy = [net.convertLonLat2XY(lo, la) for lo, la in r['경로']]
    go, back = leg(xy), leg(xy[::-1])
    turn, _ = net.getShortestPath(go[-1], back[0], vClass='bus'); turn2, _ = net.getShortestPath(back[-1], go[0], vClass='bus')
    edges = go + list(turn[1:-1]) + back
    print(key, '갈 때 %.2f km, 올 때 %.2f km, 끝 회차 %.2f km, 처음으로 회차 %.2f km (지선안 편도 %s km, 경로좌표 %.2f km)' % (
        sum(e.getLength() for e in go) / 1000, sum(e.getLength() for e in back) / 1000, sum(e.getLength() for e in turn[1:-1]) / 1000,
        sum(e.getLength() for e in turn2[1:-1]) / 1000, r['도로길이_km'], sum(math.dist(a, b) for a, b in zip(xy, xy[1:])) / 1000))
    stops = []
    for d, le, names in (('go', go, r['정류장']), ('back', back, r['정류장'][::-1])):
        pos = 0
        for nm in names:
            hit = None
            for k in range(pos, len(le)):
                c = [s for s in STN.get(le[k].getID(), []) if s[1] == nm]
                if c: hit = (k, c[0][0]); break
            if hit: pos = hit[0]; stops.append((d, nm, hit[1]))
            else: stops.append((d, nm, None))
    miss = [(d, nm) for d, nm, s in stops if s is None]
    print('   정류장', len(stops) - len(miss), '/', len(stops), '못 찾음', miss)
    out[key] = dict(edges=[e.getID() for e in edges], turn_to_start=[e.getID() for e in turn2[1:-1]], stops=stops)
json.dump(out, open('feeders_mapped3.json', 'w'), ensure_ascii=False, indent=1)
