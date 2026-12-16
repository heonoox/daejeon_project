"""지선을 실제 도로(국가 표준노드링크) 최단 경로로 잇고, 그 길에서 30 m 안 기존 정류장을 모두 셈 (지나는 정류장 = 실제로 서는 곳).
입력: ppt/feeder_life_result.json(진잠은 4대안 정류장도 비교)  출력: ppt/feeder_road_stops_result.json   실행: python3 ppt/feeder_road_stops.py
shortcut: 도로는 양방향으로 봄(일방통행 무시), 정류장은 도로 꼭짓점 30 m 안 — 길 건너편 같은 이름은 하나로 셈.
"""
import heapq, json, math, os
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
d = lambda a, b: math.hypot((a[0] - b[0]) * 89900, (a[1] - b[1]) * 110540)
G = defaultdict(list); XY = {}
for f in J("public/data/nodelink/daejeon_link.geojson")["features"]:
    p = f["properties"]; line = [q for part in f["geometry"]["coordinates"] for q in part]
    if p["ROAD_RANK"] in ("101", "102"): continue   # 고속도로·도시고속도로는 지선이 못 다님
    XY[p["F_NODE"]], XY[p["T_NODE"]] = tuple(line[0]), tuple(line[-1])
    G[p["F_NODE"]].append((p["T_NODE"], p["LENGTH"], line)); G[p["T_NODE"]].append((p["F_NODE"], p["LENGTH"], line[::-1]))
cell = defaultdict(list)
for n, p in XY.items(): cell[(round(p[0], 2), round(p[1], 2))].append(n)
def snap(p):
    c = (round(p[0], 2), round(p[1], 2))
    return min((n for dx in (-0.01, 0, 0.01) for dy in (-0.01, 0, 0.01) for n in cell[(round(c[0] + dx, 2), round(c[1] + dy, 2))]), key=lambda n: d(XY[n], p))
def path(a, b):
    s, t = snap(a), snap(b); dist = {s: 0}; prev = {}; pq = [(0, s)]
    while pq:
        x, u = heapq.heappop(pq)
        if u == t: break
        if x > dist[u]: continue
        for v, w, line in G[u]:
            if x + w < dist.get(v, 1e18): dist[v] = x + w; prev[v] = (u, line); heapq.heappush(pq, (x + w, v))
    pts, u = [], t
    while u != s: u, line = prev[u]; pts = line + pts
    return dist[t], pts
def near_line(p, line):  # 점 p에서 꺾은선까지 거리(m)와 선 위 위치(시작부터 m) — 도로 꼭짓점이 듬성한 직선 구간도 맞게
    best, run = (1e18, 0.0), 0.0
    for a, b in zip(line, line[1:]):
        L = d(a, b)
        if L:
            k = 89900; ax, ay, bx, by = (a[0] - p[0]) * k, (a[1] - p[1]) * 110540, (b[0] - p[0]) * k, (b[1] - p[1]) * 110540
            t = max(0, min(1, -(ax * (bx - ax) + ay * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
            best = min(best, (math.hypot(ax + t * (bx - ax), ay + t * (by - ay)), run + t * L))
        run += L
    return best
STOPS = [(tuple(f["geometry"]["coordinates"]), f["properties"]["name"]) for f in J("public/data/bus/bus_stops.geojson")["features"]]
TRAM = {f["properties"]["name"]: tuple(f["geometry"]["coordinates"]) for f in J("public/data/tram/daejeon_tram_stations.geojson")["features"]}
def on_road(stops, tn):
    pts = stops + [(tn, TRAM[tn])]; km = 0; seq = [pts[0][0]]
    for (na, a), (nb, b) in zip(pts, pts[1:]):
        L, line = path(a, b); km += L
        box = (min(q[0] for q in line) - 0.001, max(q[0] for q in line) + 0.001, min(q[1] for q in line) - 0.001, max(q[1] for q in line) + 0.001)
        hit = {}
        for p, n in STOPS:
            if box[0] <= p[0] <= box[1] and box[2] <= p[1] <= box[3]:
                k, m = near_line(p, line)
                if k <= 30 and n not in seq and n != nb and (n not in hit or m < hit[n]): hit[n] = m
        seq += [n for n, _ in sorted(hit.items(), key=lambda t: t[1])] + [nb]
    return dict(도로길이_km=round(km / 1000, 1), 정류장수=len(seq), 평균간격_m=round(km / (len(seq) - 1)), 정류장=seq)
r = J("ppt/feeder_life_result.json")["지선"]
out = {x["동"]: on_road([(s["정류장"], tuple(s["좌표"])) for s in x["정류장"]], x["종점"]) for x in r}
pick = lambda n: min(((n, p) for p, m in STOPS if m == n), key=lambda t: d(t[1], (127.31, 36.30)))
out["진잠동_4대안"] = on_road([pick(n) for n in ["제이파크아파트", "선암초등학교", "교도소"]], "원앙네거리(어린이재활병원)")
json.dump(out, open(os.path.join(ROOT, "ppt/feeder_road_stops_result.json"), "w"), ensure_ascii=False, indent=1)
for k, v in out.items(): print(k, v["도로길이_km"], "km", v["정류장수"], "곳", v["평균간격_m"], "m", " → ".join(v["정류장"]))
