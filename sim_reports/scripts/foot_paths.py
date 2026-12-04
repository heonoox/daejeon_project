# 재탐색용 걷는 길 미리 계산: 버스 정류장끼리 직선 300m 안 쌍마다 보행 가능한 도로로 실제 걷는 길(양방향 허용)과 길이
# SUMO 실행 중 findIntermodalRoute를 부르면 SUMO가 대중교통 포함 경로 계산기를 통째로 만들어 메모리가 4GB 넘게 늘어(06:09 메모리 부족) 미리 계산함
# 사용: python3 foot_paths.py net.xml bus_stops.add.xml out.json
import sys, re, json, math, collections, sumolib
NET, ADD, OUT = sys.argv[1:4]
net = sumolib.net.readNet(NET, withInternal=False)
st = {}
for m in re.finditer(r'<busStop id="([^"]+)"[^>]*lane="([^"]+)" startPos="([^"]+)" endPos="([^"]+)"', open(ADD, encoding='utf-8').read()):
    sid, lane, a, b = m.groups(); e = lane.rsplit('_', 1)[0]
    x, y = sumolib.geomhelper.positionAtShapeOffset(net.getLane(lane).getShape(), (float(a) + float(b)) / 2)
    st[sid] = (e, x, y)
grid = collections.defaultdict(list)
for s, (e, x, y) in st.items(): grid[(int(x // 300), int(y // 300))].append(s)
out = {}; n = 0
for s, (e, x, y) in st.items():
    for gx in (-1, 0, 1):
        for gy in (-1, 0, 1):
            for k in grid[(int(x // 300) + gx, int(y // 300) + gy)]:
                if k == s or math.dist(st[k][1:], (x, y)) > 300: continue
                n += 1
                if st[k][0] == e: out[f'{s}|{k}'] = [[e], round(math.dist(st[k][1:], (x, y)))]; continue
                path, cost = net.getShortestPath(net.getEdge(e), net.getEdge(st[k][0]), maxCost=900, vClass='pedestrian', ignoreDirection=True)
                if path and cost <= 600: out[f'{s}|{k}'] = [[p.getID() for p in path], round(cost)]
json.dump(out, open(OUT, 'w'))
print('정류장', len(st), '직선 300m 쌍', n, '걷는 길 찾음', len(out))
assert len(out) > n * 0.5, '걷는 길을 절반도 못 찾음: 보행 허용 확인'
