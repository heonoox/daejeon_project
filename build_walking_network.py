# 표준노드링크(daejeon_link.geojson, 48,752개)로 실제 도보 네트워크를 만들고,
# 집계구 중심점 -> 가장 가까운 버스/지하철 정류장까지 "직선거리"가 아니라
# "도로를 따라 걷는 거리"로 다시 계산한다(build_transit_vulnerability.cjs가
# 썼던 직선거리 근사를 대체).
#
# 인도(보도) 전용 데이터(daejeon_sidewalks.geojson)로 먼저 시도했는데, 그건
# 지형 묘사용 선 데이터라 교차로끼리 안 이어져 있어서(끝점 중앙값 210m 이격,
# 연결요소 14,592개로 쪼개짐) 라우팅이 불가능했음(build_sidewalk_data.py
# DATA_SOURCES.md 참고). 표준노드링크는 반대로 F_NODE/T_NODE로 명시적으로
# 연결된 진짜 라우팅 그래프라서 이걸로 교체.
#
# 보행 네트워크로 쓸 때 고속국도(101)·도시고속도로(102)는 제외(사람이 걸을
# 수 없음) - 나머지 도로는 전부 "인도/갓길이 있어서 걸을 수 있다"고 근사
# (실제 인도 유무를 보는 게 아니라 일반 도로망 전체를 보행 가능망으로 봄).
import datetime
import heapq
import math
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
NODELINK_PATH = os.path.join(ROOT, "public/data/nodelink/daejeon_link.geojson")
POPULATION_PATH = os.path.join(ROOT, "public/data/population/daejeon_population_oa.geojson")
BUS_STOPS_PATH = os.path.join(ROOT, "public/data/bus/bus_stops.geojson")
SUBWAY_PATH = os.path.join(ROOT, "public/data/subway/daejeon_subway_stations.geojson")
TRAM_PATH = os.path.join(ROOT, "public/data/tram/daejeon_tram_stations.geojson")
OUTPUT_PATH = os.path.join(ROOT, "public/data/analysis/transit_vulnerability.geojson")

EXCLUDED_ROAD_RANKS = {"101", "102"}  # 고속국도, 도시고속도로 - 보행 불가
SNAP_RADIUS_M = 300
THRESHOLD_M = 500


def haversine_m(lat1, lng1, lat2, lng2):
    R = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(min(1, math.sqrt(a)))


class SpatialGrid:
    CELL_DEG = 0.005  # 약 500m

    def __init__(self, node_coords):
        self.node_coords = node_coords
        self.grid = {}
        for key, (lng, lat) in node_coords.items():
            cell = (math.floor(lng / self.CELL_DEG), math.floor(lat / self.CELL_DEG))
            self.grid.setdefault(cell, []).append(key)

    def nearest(self, lng, lat, max_m):
        cx, cy = math.floor(lng / self.CELL_DEG), math.floor(lat / self.CELL_DEG)
        best_key, best_d = None, max_m
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for key in self.grid.get((cx + dx, cy + dy), []):
                    nlng, nlat = self.node_coords[key]
                    d = haversine_m(lat, lng, nlat, nlng)
                    if d < best_d:
                        best_key, best_d = key, d
        return best_key, best_d


def build_graph(nodelink_geojson):
    node_coords = {}
    adjacency = {}
    for f in nodelink_geojson["features"]:
        p = f["properties"]
        if p["ROAD_RANK"] in EXCLUDED_ROAD_RANKS:
            continue
        fn, tn = p["F_NODE"], p["T_NODE"]
        line = f["geometry"]["coordinates"][0]
        node_coords[fn] = (line[0][0], line[0][1])
        node_coords[tn] = (line[-1][0], line[-1][1])
        w = p["LENGTH"]
        if fn == tn or w <= 0:
            continue
        adjacency.setdefault(fn, {})[tn] = min(w, adjacency.get(fn, {}).get(tn, math.inf))
        adjacency.setdefault(tn, {})[fn] = min(w, adjacency.get(tn, {}).get(fn, math.inf))
    return node_coords, adjacency


def connected_components(node_coords, adjacency):
    seen = set()
    sizes = []
    for start in node_coords:
        if start in seen:
            continue
        stack, comp = [start], 0
        seen.add(start)
        while stack:
            cur = stack.pop()
            comp += 1
            for nb in adjacency.get(cur, {}):
                if nb not in seen:
                    seen.add(nb)
                    stack.append(nb)
        sizes.append(comp)
    return sorted(sizes, reverse=True)


def multi_source_dijkstra(adjacency, sources):
    dist = dict(sources)
    pq = [(d, k) for k, d in sources.items()]
    heapq.heapify(pq)
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, math.inf):
            continue
        for v, w in adjacency.get(u, {}).items():
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


def points_of(geojson_path):
    return [f["geometry"]["coordinates"] for f in json.load(open(geojson_path, encoding="utf-8"))["features"]]


def snap_sources(points, grid):
    sources = {}
    for lng, lat in points:
        key, snap_d = grid.nearest(lng, lat, SNAP_RADIUS_M)
        if key is None:
            continue
        sources[key] = min(snap_d, sources.get(key, math.inf))
    return sources


def centroid_of_multipolygon(geometry):
    polys = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    sx = sy = n = 0
    for poly in polys:
        for lng, lat in poly[0]:
            sx += lng
            sy += lat
            n += 1
    return sx / n, sy / n


def main():
    nodelink = json.load(open(NODELINK_PATH, encoding="utf-8"))
    print("표준노드링크 그래프 구축 중...")
    node_coords, adjacency = build_graph(nodelink)
    print(f"노드 {len(node_coords)}개, 간선 {sum(len(v) for v in adjacency.values())//2}개")

    comp_sizes = connected_components(node_coords, adjacency)
    print(f"연결요소 {len(comp_sizes)}개, 최대 요소 크기 {comp_sizes[0]}개 "
          f"(전체의 {comp_sizes[0]/len(node_coords)*100:.1f}%), 상위 5개: {comp_sizes[:5]}")

    grid = SpatialGrid(node_coords)

    bus_points = points_of(BUS_STOPS_PATH)
    subway_points = points_of(SUBWAY_PATH)
    tram_points = points_of(TRAM_PATH)

    current_sources = snap_sources(bus_points + subway_points, grid)
    with_tram_sources = snap_sources(bus_points + subway_points + tram_points, grid)
    print(f"현재(버스+지하철) 스냅된 정류장: {len(current_sources)}/{len(bus_points)+len(subway_points)}개")
    print(f"트램 포함 스냅된 정류장: {len(with_tram_sources)}/{len(bus_points)+len(subway_points)+len(tram_points)}개")

    print("다중출발 다익스트라 실행 중(현재)...")
    dist_current = multi_source_dijkstra(adjacency, current_sources)
    print("다중출발 다익스트라 실행 중(트램 포함)...")
    dist_with_tram = multi_source_dijkstra(adjacency, with_tram_sources)

    population = json.load(open(POPULATION_PATH, encoding="utf-8"))

    vulnerable_count = 0
    unreachable_count = 0
    vulnerable_pop = 0
    improved_count = 0
    improved_pop = 0
    features = []
    for f in population["features"]:
        lng, lat = centroid_of_multipolygon(f["geometry"])
        node_key_, snap_d = grid.nearest(lng, lat, SNAP_RADIUS_M)
        reachable = node_key_ is not None
        walk_current = walk_with_tram = None
        if reachable:
            dc = dist_current.get(node_key_, math.inf)
            dt = dist_with_tram.get(node_key_, math.inf)
            if math.isfinite(dc):
                walk_current = snap_d + dc
            if math.isfinite(dt):
                walk_with_tram = snap_d + dt
            reachable = walk_current is not None
        if not reachable:
            unreachable_count += 1

        vulnerable = walk_current is None or walk_current > THRESHOLD_M
        vulnerable_with_tram = walk_with_tram is None or walk_with_tram > THRESHOLD_M
        improved_by_tram = vulnerable and not vulnerable_with_tram
        total_pop = f["properties"]["totalPop"] or 0
        elderly_pop = f["properties"]["elderlyPop"] or 0

        if vulnerable:
            vulnerable_count += 1
            vulnerable_pop += total_pop
        if improved_by_tram:
            improved_count += 1
            improved_pop += total_pop

        features.append({
            "type": "Feature",
            "geometry": f["geometry"],
            "properties": {
                "oaCode": f["properties"]["oaCode"],
                "totalPop": total_pop,
                "elderlyPop": elderly_pop,
                "nearestStopM": round(walk_current) if walk_current is not None else None,
                "nearestStopWithTramM": round(walk_with_tram) if walk_with_tram is not None else None,
                "walkNetworkReachable": reachable,
                "vulnerable": vulnerable,
                "vulnerableWithTram": vulnerable_with_tram,
                "vulnerablePop": total_pop if vulnerable else 0,
                "improvedByTram": improved_by_tram,
            },
        })

    print(f"집계구 {len(features)}개 중 도로망 밖(도달 불가): {unreachable_count}개")
    print(f"취약(도로망 기준 {THRESHOLD_M}m 초과): {vulnerable_count}개, 인구 {vulnerable_pop:,}명")
    print(f"트램으로 해소되는 취약지역: {improved_count}개, 인구 {improved_pop:,}명")

    output = {
        "type": "FeatureCollection",
        "note": (
            f"집계구 중심점에서 가장 가까운 표준노드링크 노드까지 스냅(최대 {SNAP_RADIUS_M}m) 후, "
            f"도로망(고속국도·도시고속도로 제외, 전부 보행 가능하다고 근사)을 따라 가장 가까운 "
            f"버스/지하철 정류장까지 다익스트라 최단경로(직선거리 아님, build_walking_network.py). "
            f"인도(보도) 전용 데이터는 지형 묘사용이라 교차로끼리 연결 안 돼있어서 라우팅망으로 못 씀."
        ),
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "thresholdM": THRESHOLD_M,
        "snapRadiusM": SNAP_RADIUS_M,
        "features": features,
    }
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False)
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
