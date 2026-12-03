"""문제제기용: 1호선·트램 정거장까지 '도로망으로' 걸어서 15분 안에 사는 인구 비율 (구별).
  전체 시민 1.0 m/s x 15분 = 900 m, 65세 이상 0.7 m/s x 15분 = 630 m
  도로망: OSM 보행 가능 도로(public/data/daejeon_map.geojson, 고속도로·공사중 제외)
  거리 = 집계구 중심 -> 가까운 도로 지점(직선) + 도로망 최단거리 -> 정거장 (가까운 도로 지점 기준)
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
d_sub, d_all = dijkstra(sub), dijkstra(sub + tram)

acc = defaultdict(lambda: [0] * 6)  # 총인구, 1호선 900, +트램 900, 노인, 1호선 630, +트램 630
for f in J("public/data/population/daejeon_population_oa.geojson")["features"]:
    p = f["properties"]
    n, off = snap(xy(centroid(f["geometry"])))
    ds = off + d_sub.get(n, math.inf) if n else math.inf
    da = off + d_all.get(n, math.inf) if n else math.inf
    t, e = p["totalPop"] or 0, p["elderlyPop"] or 0
    for k in (GU[p["oaCode"][:5]], "대전"):
        a = acc[k]
        a[0] += t; a[1] += t * (ds <= 900); a[2] += t * (da <= 900)
        a[3] += e; a[4] += e * (ds <= 630); a[5] += e * (da <= 630)

pc = lambda x, y: round(100 * x / y, 1)
rows = []
for k in ["중구", "서구", "동구", "유성구", "대덕구", "대전"]:
    a = acc[k]
    rows.append((k, pc(a[1], a[0]), pc(a[2], a[0]), pc(a[4], a[3]), pc(a[5], a[3])))
assert all(r[1] <= r[2] and r[3] <= r[4] for r in rows)  # 트램이 더해지면 줄 수 없음
assert acc["대덕구"][1] == 0  # 대덕구에는 1호선 역이 없음
print("구 | 전체 900m: 1호선, +트램 | 노인 630m: 1호선, +트램")
for r in rows:
    print(*r, sep=" | ")
json.dump({r[0]: dict(zip(["전체_1호선", "전체_트램포함", "노인_1호선", "노인_트램포함"], r[1:])) for r in rows},
          open(os.path.join(ROOT, "ppt/station_walk_result.json"), "w"), ensure_ascii=False, indent=1)
