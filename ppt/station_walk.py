"""문제제기용: 1호선·트램 정거장까지 '도로망으로' 걸어서 15분 안에 사는 인구 비율 (구별).
  전체 시민 1.0 m/s x 15분 = 900 m, 65세 이상 0.7 m/s x 15분 = 630 m
  도로망: OSM 보행 가능 도로(public/data/daejeon_map.geojson, 고속도로·공사중 제외)
  거리 = 집계구 중심 -> 가까운 도로 지점(직선) + 도로망 최단거리 -> 정거장 (가까운 도로 지점 기준)
  점검용으로 직선거리 x 1.3 결과, 노인도 900 m로 본 결과를 같이 낸다
실행: python3 ppt/station_walk.py   (저장소 루트에서)
"""
import heapq, json, math, os
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
LAT0 = 36.35
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110540
xy = lambda p: (p[0] * KX, p[1] * KY)
NO_WALK = {"motorway", "motorway_link", "construction", "proposed", "raceway"}
GU = {"25010": "동구", "25020": "중구", "25030": "서구", "25040": "유성구", "25050": "대덕구"}

# 도로 그래프 (좌표를 0.1 m 단위로 맞춰 교차점을 같은 노드로)
adj = defaultdict(list)
for f in J("public/data/daejeon_map.geojson")["features"]:
    hw = f["properties"].get("highway")
    if f["geometry"]["type"] != "LineString" or not hw or hw in NO_WALK:
        continue
    pts = [tuple(round(v, 1) for v in xy(p)) for p in f["geometry"]["coordinates"]]
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        adj[a].append((b, d)); adj[b].append((a, d))

CELL = 200
grid = defaultdict(list)
for n in adj:
    grid[(int(n[0] // CELL), int(n[1] // CELL))].append(n)


def snap(p):
    """가장 가까운 도로 노드와 그 직선거리 (반경 1 km 안)."""
    cx, cy = int(p[0] // CELL), int(p[1] // CELL)
    best = (None, math.inf)
    for r in range(6):
        for i in range(cx - r, cx + r + 1):
            for j in range(cy - r, cy + r + 1):
                if max(abs(i - cx), abs(j - cy)) != r:
                    continue
                for n in grid.get((i, j), ()):
                    d = math.dist(p, n)
                    if d < best[1]:
                        best = (n, d)
        if best[0] and best[1] <= r * CELL:
            break
    return best


def dijkstra(sources, cutoff=900):
    dist = {}
    pq = []
    for p in sources:
        n, d = snap(xy(p))
        if n and d < dist.get(n, math.inf):
            dist[n] = d; heapq.heappush(pq, (d, n))
    while pq:
        d, n = heapq.heappop(pq)
        if d > dist[n] or d > cutoff:
            continue
        for m, w in adj[n]:
            nd = d + w
            if nd < dist.get(m, math.inf) and nd <= cutoff:
                dist[m] = nd; heapq.heappush(pq, (nd, m))
    return dist


def centroid(g):
    r = g["coordinates"][0] if g["type"] == "Polygon" else max((p[0] for p in g["coordinates"]), key=len)
    return sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)


sub = [f["geometry"]["coordinates"] for f in J("public/data/subway/daejeon_subway_stations.geojson")["features"]]
tram = [f["geometry"]["coordinates"] for f in J("public/data/tram/daejeon_tram_stations.geojson")["features"]]
assert len(sub) == 22 and len(tram) == 45, (len(sub), len(tram))
st_snap = [snap(xy(p))[1] for p in sub + tram]
d_sub, d_all = dijkstra(sub), dijkstra(sub + tram)


def line(p, pts):  # 직선거리 (m)
    return min(math.dist(xy(p), xy(q)) for q in pts)


# 지표: (이름, 인구 종류, 역, 거리 방식, 기준 m)
M = [("전체_1호선", "t", "sub", "net", 900), ("전체_트램포함", "t", "all", "net", 900),
     ("노인_1호선", "e", "sub", "net", 630), ("노인_트램포함", "e", "all", "net", 630),
     ("노인900_트램포함", "e", "all", "net", 900),  # 걸음 속도 효과만 떼어 보기: 노인도 900 m라면
     ("직선_전체_1호선", "t", "sub", "line", 900 / 1.3), ("직선_전체_트램포함", "t", "all", "line", 900 / 1.3),
     ("직선_노인_트램포함", "e", "all", "line", 630 / 1.3)]
acc = defaultdict(lambda: defaultdict(float))
oa_snap = []
for f in J("public/data/population/daejeon_population_oa.geojson")["features"]:
    p = f["properties"]
    c = centroid(f["geometry"])
    n, off = snap(xy(c))
    oa_snap.append(off)
    d = {("sub", "net"): off + d_sub.get(n, math.inf) if n else math.inf,
         ("all", "net"): off + d_all.get(n, math.inf) if n else math.inf,
         ("sub", "line"): line(c, sub), ("all", "line"): line(c, sub + tram)}
    pop = {"t": p["totalPop"] or 0, "e": p["elderlyPop"] or 0}
    for k in (GU[p["oaCode"][:5]], "대전"):
        a = acc[k]
        a["t"] += pop["t"]; a["e"] += pop["e"]
        for name, who, st, how, lim in M:
            a[name] += pop[who] * (d[(st, how)] <= lim)

res = {k: {name: round(100 * acc[k][name] / acc[k][who], 1) for name, who, *_ in M} for k in ["중구", "서구", "동구", "유성구", "대덕구", "대전"]}
for k, r in res.items():
    r["총인구"], r["노인"] = int(acc[k]["t"]), int(acc[k]["e"])
assert all(r["전체_1호선"] <= r["전체_트램포함"] and r["노인_1호선"] <= r["노인_트램포함"] <= r["노인900_트램포함"] for r in res.values())
assert res["대덕구"]["전체_1호선"] == 0  # 대덕구에는 1호선 역이 없음
oa_snap.sort()
res["_점검"] = {"역→도로 최대 m": round(max(st_snap)), "집계구중심→도로 중앙값 m": round(oa_snap[len(oa_snap) // 2]),
              "집계구중심→도로 95% m": round(oa_snap[int(len(oa_snap) * .95)])}
for k, r in res.items():
    print(k, r)
json.dump(res, open(os.path.join(ROOT, "ppt/station_walk_result.json"), "w"), ensure_ascii=False, indent=1)
