# 허브 후보지 스코어링 - 지금까지 "환승센터(계획)" 15곳은 대전시 계획을 그대로
# 가져온 것일 뿐, 우리 데이터로 직접 계산한 게 아니었음. 이 스크립트는 모아둔
# 레이어(정류장 중심성/인구/생활시설/대중교통 취약지역)로 "어디에 새 환승
# 허브를 두면 좋을지" 독립적으로 계산한다.
#
# 후보지 전체 집합(universe): 기존 버스정류장(3,492개, 중심성 계산된 것) -
# 완전히 새로운 부지가 아니라 "지금 있는 정류장 중 허브로 키울 만한 곳"을
# 찾는 접근. 이미 계획된 환승센터·지하철역 300m 이내는 "이미 있다"고 보고
# 제외(새로 추천할 필요 없음 - 중복 추천 방지).
#
# 점수 구성(5개, 각 0~1로 정규화 후 가중합):
#   연결성(30%)   - 버스 노선 매개중심성(betweenness, build_stop_network.cjs)
#   인구(25%)     - 반경 500m 안 총인구
#   생활시설(15%) - 반경 500m 안 학교/병원약국/시장/마트/복지시설/공원/관공서/
#                   산후조리원 개수 합 + 주요상권 폴리곤 안이면 가산
#   형평성(15%)   - 반경 500m 안에 "대중교통 취약" 집계구가 있으면 가산
#                   (이미 서비스 좋은 곳보다 취약지역 해소 효과가 큰 곳 우대)
#   고령인구(15%) - 반경 500m 안 65세 이상 인구(교통약자 배려)
#
# shortcut: 가중치는 "대충 비슷하게 중요하다"는 가정의 1차 근사(검증된 계수
# 아님) - 실제 정책 결정엔 전문가 가중치 재조정이 필요. 그래도 "그냥 계획을
# 베낀" 것보다는 데이터 기반 1차 스크리닝으로 의미 있음.
#
# 최종 출력은 점수 상위 후보를 500m 최소 간격으로 솎아낸(greedy NMS) 것만.
import argparse
import json
import math
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(ROOT, "public/data")
OUTPUT_PATH = os.path.join(PUB, "analysis/hub_candidates.geojson")

# what-if 분석용: --centrality로 다른 stop_centrality.geojson(노선 제외해서
# 다시 계산한 것) 쓰고, --add-hub-lng/lat로 "여기에 허브를 추가했다"를
# 가정(기존 환승센터/지하철역 취급 - 300m 안 후보는 중복 제외됨), --output
# 으로 기본 산출물(hub_candidates.geojson)을 안 덮어쓰게 함
parser = argparse.ArgumentParser()
parser.add_argument("--centrality", default=None)
parser.add_argument("--output", default=None)
parser.add_argument("--add-hub", action="append", default=[], metavar="LNG,LAT", help="이 좌표에 허브가 이미 있다고 가정(여러 번 줄 수 있음)")
ARGS, _ = parser.parse_known_args()

CENTRALITY_PATH = os.path.abspath(ARGS.centrality) if ARGS.centrality else os.path.join(PUB, "bus/stop_centrality.geojson")
FINAL_OUTPUT_PATH = os.path.abspath(ARGS.output) if ARGS.output else OUTPUT_PATH
ADDED_HUBS = [tuple(map(float, s.split(","))) for s in ARGS.add_hub]

RADIUS_M = 500
EXCLUSION_RADIUS_M = 300  # 이미 계획된 허브/지하철역과 이 안이면 제외
MIN_SPACING_M = 500  # 최종 후보끼리 이 안이면 더 낮은 점수는 버림
TOP_N = 20

WEIGHTS = {
    "connectivity": 0.30,
    "population": 0.25,
    "facilities": 0.15,
    "equity": 0.15,
    "elderly": 0.15,
}


def haversine_m(lat1, lng1, lat2, lng2):
    R = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(min(1, math.sqrt(a)))


class SpatialGrid:
    CELL_DEG = 0.01  # 약 1km - 500m 반경 조회에 3x3로 충분히 커버

    def __init__(self, items):
        """items: [(lng, lat, payload), ...]"""
        self.items = items
        self.grid = {}
        for i, (lng, lat, _) in enumerate(items):
            cell = (math.floor(lng / self.CELL_DEG), math.floor(lat / self.CELL_DEG))
            self.grid.setdefault(cell, []).append(i)

    def within(self, lng, lat, radius_m):
        cx, cy = math.floor(lng / self.CELL_DEG), math.floor(lat / self.CELL_DEG)
        out = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in self.grid.get((cx + dx, cy + dy), []):
                    ilng, ilat, payload = self.items[i]
                    d = haversine_m(lat, lng, ilat, ilng)
                    if d <= radius_m:
                        out.append((d, payload))
        return out

    def nearest_dist(self, lng, lat, max_m):
        best = max_m
        for d, _ in self.within(lng, lat, max_m):
            if d < best:
                best = d
        return best


def load_points(path, payload_fn=lambda p: 1):
    feats = json.load(open(path, encoding="utf-8"))["features"]
    return [(f["geometry"]["coordinates"][0], f["geometry"]["coordinates"][1], payload_fn(f["properties"])) for f in feats]


def centroid_of_multipolygon(geometry):
    polys = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    sx = sy = n = 0
    for poly in polys:
        for lng, lat in poly[0]:
            sx += lng
            sy += lat
            n += 1
    return sx / n, sy / n


def normalize(values):
    lo, hi = min(values), max(values)
    if hi - lo < 1e-9:
        return [0.0 for _ in values]
    return [(v - lo) / (hi - lo) for v in values]


def main():
    bus_stops = {f["properties"]["stopId"]: f for f in json.load(open(os.path.join(PUB, "bus/bus_stops.geojson"), encoding="utf-8"))["features"]}
    centrality = json.load(open(CENTRALITY_PATH, encoding="utf-8"))["features"]

    population = json.load(open(os.path.join(PUB, "population/daejeon_population_oa.geojson"), encoding="utf-8"))["features"]
    pop_points = []
    for f in population:
        lng, lat = centroid_of_multipolygon(f["geometry"])
        pop_points.append((lng, lat, {
            "totalPop": f["properties"]["totalPop"] or 0,
            "elderlyPop": f["properties"]["elderlyPop"] or 0,
        }))
    pop_grid = SpatialGrid(pop_points)

    vulnerability = json.load(open(os.path.join(PUB, "analysis/transit_vulnerability.geojson"), encoding="utf-8"))["features"]
    vuln_points = []
    for f in vulnerability:
        if f["properties"]["vulnerable"]:
            lng, lat = centroid_of_multipolygon(f["geometry"])
            vuln_points.append((lng, lat, f["properties"]["totalPop"]))
    vuln_grid = SpatialGrid(vuln_points)

    facility_paths = [
        "facilities/daejeon_schools.geojson",
        "medical/daejeon_hospitals.geojson",
        "facilities/daejeon_markets.geojson",
        "facilities/daejeon_large_retail_stores.geojson",
        "welfare/daejeon_welfare_facilities.geojson",
        "welfare/daejeon_welfare_centers.geojson",
        "park/daejeon_parks.geojson",
        "facilities/daejeon_government_offices.geojson",
        "facilities/daejeon_postpartum_centers.geojson",
    ]
    facility_points = []
    for rel in facility_paths:
        facility_points += load_points(os.path.join(PUB, rel))
    facility_grid = SpatialGrid(facility_points)

    commercial = json.load(open(os.path.join(PUB, "commerce/daejeon_commercial_districts.geojson"), encoding="utf-8"))["features"]

    def in_commercial_district(lng, lat):
        for f in commercial:
            polys = [f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"]
            for poly in polys:
                if point_in_ring(lng, lat, poly[0]):
                    return True
        return False

    existing_hub_points = (
        load_points(os.path.join(PUB, "transit/transfer_centers.geojson"))
        + load_points(os.path.join(PUB, "subway/daejeon_subway_stations.geojson"))
        + [(lng, lat, 1) for lng, lat in ADDED_HUBS]
    )
    existing_hub_grid = SpatialGrid(existing_hub_points)

    print(f"후보(정류장) {len(centrality)}개 평가 중...")
    candidates = []
    excluded_existing = 0
    for c in centrality:
        stop_id = c["properties"]["stopId"]
        stop = bus_stops.get(stop_id)
        if not stop:
            continue
        lng, lat = stop["geometry"]["coordinates"]

        if existing_hub_grid.nearest_dist(lng, lat, EXCLUSION_RADIUS_M) < EXCLUSION_RADIUS_M:
            excluded_existing += 1
            continue

        pop_nearby = pop_grid.within(lng, lat, RADIUS_M)
        total_pop = sum(p["totalPop"] for _, p in pop_nearby)
        elderly_pop = sum(p["elderlyPop"] for _, p in pop_nearby)

        facility_count = len(facility_grid.within(lng, lat, RADIUS_M))
        if in_commercial_district(lng, lat):
            facility_count += 5  # 주요상권 안이면 가산(폴리곤 전체를 "시설 여러 개"로 근사)

        vuln_pop_nearby = sum(p for _, p in vuln_grid.within(lng, lat, RADIUS_M))

        candidates.append({
            "stopId": stop_id,
            "name": stop["properties"]["name"],
            "lng": lng,
            "lat": lat,
            "routeCount": stop["properties"].get("routeCount", 0),
            "degree": c["properties"]["degree"],
            "betweenness": c["properties"]["betweenness"],
            "totalPop": total_pop,
            "elderlyPop": elderly_pop,
            "facilityCount": facility_count,
            "vulnerablePopNearby": vuln_pop_nearby,
        })

    print(f"이미 계획된 환승센터·지하철역 {EXCLUSION_RADIUS_M}m 안이라 제외: {excluded_existing}개")
    print(f"평가 대상 후보: {len(candidates)}개")

    betweenness_n = normalize([c["betweenness"] for c in candidates])
    population_n = normalize([c["totalPop"] for c in candidates])
    facilities_n = normalize([c["facilityCount"] for c in candidates])
    equity_n = normalize([c["vulnerablePopNearby"] for c in candidates])
    elderly_n = normalize([c["elderlyPop"] for c in candidates])

    for i, c in enumerate(candidates):
        c["score"] = round(100 * (
            WEIGHTS["connectivity"] * betweenness_n[i]
            + WEIGHTS["population"] * population_n[i]
            + WEIGHTS["facilities"] * facilities_n[i]
            + WEIGHTS["equity"] * equity_n[i]
            + WEIGHTS["elderly"] * elderly_n[i]
        ), 1)
        c["scoreBreakdown"] = {
            "connectivity": round(betweenness_n[i], 3),
            "population": round(population_n[i], 3),
            "facilities": round(facilities_n[i], 3),
            "equity": round(equity_n[i], 3),
            "elderly": round(elderly_n[i], 3),
        }

    candidates.sort(key=lambda c: -c["score"])

    # greedy NMS: 점수 높은 순으로 뽑되, 이미 뽑힌 것과 MIN_SPACING_M 안이면 건너뜀
    selected = []
    for c in candidates:
        too_close = any(haversine_m(c["lat"], c["lng"], s["lat"], s["lng"]) < MIN_SPACING_M for s in selected)
        if not too_close:
            selected.append(c)
        if len(selected) >= TOP_N:
            break

    print(f"\n상위 {len(selected)}개 후보지(간격 {MIN_SPACING_M}m 이상):")
    for i, c in enumerate(selected, 1):
        print(f"  {i}. {c['name']} - 점수 {c['score']} (노선 {c['routeCount']}개, 인구 {c['totalPop']:,}명, "
              f"시설 {c['facilityCount']}개, 취약인구 {c['vulnerablePopNearby']:,}명)")

    features = []
    for rank, c in enumerate(selected, 1):
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [c["lng"], c["lat"]]},
            "properties": {"rank": rank, **{k: v for k, v in c.items() if k not in ("lng", "lat")}},
        })

    output = {
        "type": "FeatureCollection",
        "source": "허브 후보지 독립 스코어링(build_hub_candidates.py) - 대전시 계획(환승센터 15곳)을 "
                   "그대로 쓴 게 아니라, 버스정류장 3,492곳을 정류장 중심성·인구·생활시설·대중교통 "
                   "취약지역·고령인구로 직접 평가해서 새로 뽑음. 기존 환승센터·지하철역 300m 안은 제외.",
        "note": f"반경 {RADIUS_M}m 기준 집계, 가중치 connectivity30%/population25%/facilities15%/"
                f"equity15%/elderly15%(1차 근사, 검증된 계수 아님). 최종 후보끼리 최소 {MIN_SPACING_M}m 간격.",
        "weights": WEIGHTS,
        "features": features,
    }
    os.makedirs(os.path.dirname(FINAL_OUTPUT_PATH), exist_ok=True)
    with open(FINAL_OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False)
    print(f"\n저장: {FINAL_OUTPUT_PATH}")


def point_in_ring(x, y, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


if __name__ == "__main__":
    main()
