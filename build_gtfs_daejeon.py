# KTDB 전국 GTFS(2025년 3월 기준) - 사용자가 routes/trips/stops/transfers는
# 전국 원본을, stop_times는 route_id에 "DJB"(대전 시내버스 TAGO 코드) 또는
# 이름에 "대전" 들어간 것 기준으로 1차로 거른 걸 올려줌(public/data/GTFS_DATA/).
#
# 근데 "이름에 대전" 기준이 가짜를 섞어옴 - 예: 담양군에 "대전면"이라는
# 동네가 있어서 그 지역 버스(BR_3651_...)가 걸려 들어옴(정류장 좌표 확인해
# 보니 전남 35.2~35.3도, 대전과 무관). 그래서 route_id 텍스트 매칭 대신,
# 그 노선이 실제로 대전권역(위도 36.1~36.6, 경도 127.1~127.7) 안의 정류장을
# 하나라도 지나는지 좌표로 재검증함 - 275개 중 250개만 진짜(대전 시내버스
# 113, 시외버스 126, 일반철도 6, 도시철도 2, 고속철도 2 - 나머지 25개는
# 지명 우연히 겹친 다른 지역 노선이라 제외).
#
# KTDB route_type은 GTFS 국제표준과 다름(자료 PDF에 명시):
#   0=시내/마을/농어촌버스 1=도시철도/경전철 2=해운 3=시외버스
#   4=일반철도 5=공항리무진버스 6=고속철도 7=항공
import csv
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(ROOT, "raw_ktdb_2025/12_GTFS_전국_2025_03_원본")
CLEAN_DIR = os.path.join(ROOT, "public/data/gtfs")
ZONES_PATH = os.path.join(ROOT, "public/data/zones/daejeon_sejong_chungcheong_zones.geojson")
TRANSFER_CENTERS_PATH = os.path.join(ROOT, "public/data/transit/transfer_centers.geojson")

DAEJEON_BBOX = (36.1, 36.6, 127.1, 127.7)  # lat_min, lat_max, lon_min, lon_max
ROUTE_TYPE_LABEL = {
    "0": "시내/마을/농어촌버스", "1": "도시철도/경전철", "2": "해운", "3": "시외버스",
    "4": "일반철도", "5": "공항리무진버스", "6": "고속철도", "7": "항공",
}


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.reader(f))


def in_bbox(lat, lon):
    lat_min, lat_max, lon_min, lon_max = DAEJEON_BBOX
    return lat_min <= lat <= lat_max and lon_min <= lon <= lon_max


def main():
    stops_rows = read_csv(os.path.join(RAW_DIR, "stops.md"))
    stop_coord = {r[0]: (float(r[2]), float(r[3])) for r in stops_rows[1:]}
    stop_name = {r[0]: r[1] for r in stops_rows[1:]}

    # stop_times.md는 헤더가 없음(사용자가 PowerShell로 거르면서 빠짐)
    stop_times_rows = read_csv(os.path.join(RAW_DIR, "stop_times.md"))
    route_has_daejeon = {}
    for row in stop_times_rows:
        trip_id, stop_id = row[0], row[3]
        route_id = re.sub(r"_Ord\d+$", "", trip_id)
        route_has_daejeon.setdefault(route_id, False)
        coord = stop_coord.get(stop_id)
        if coord and in_bbox(*coord):
            route_has_daejeon[route_id] = True

    verified_routes = {r for r, ok in route_has_daejeon.items() if ok}
    dropped = len(route_has_daejeon) - len(verified_routes)
    print(f"route_id 1차 후보 {len(route_has_daejeon)}개 중 대전권역 정류장 실제 통과: {len(verified_routes)}개 "
          f"(가짜 제외: {dropped}개)")

    stop_times_clean = [r for r in stop_times_rows if re.sub(r"_Ord\d+$", "", r[0]) in verified_routes]
    used_stop_ids = {r[3] for r in stop_times_clean}
    used_trip_ids = {r[0] for r in stop_times_clean}

    routes_rows = read_csv(os.path.join(RAW_DIR, "routes.md"))
    routes_clean = [routes_rows[0]] + [r for r in routes_rows[1:] if r[0] in verified_routes]

    trips_rows = read_csv(os.path.join(RAW_DIR, "trips.md"))
    trips_clean = [trips_rows[0]] + [r for r in trips_rows[1:] if r[2] in used_trip_ids]

    stops_clean = [stops_rows[0]] + [r for r in stops_rows[1:] if r[0] in used_stop_ids]

    transfers_rows = read_csv(os.path.join(RAW_DIR, "transfers.md"))
    transfers_clean = [transfers_rows[0]] + [r for r in transfers_rows[1:] if r[0] in used_stop_ids or r[1] in used_stop_ids]

    os.makedirs(CLEAN_DIR, exist_ok=True)
    for name, rows in [
        ("routes.csv", routes_clean), ("trips.csv", trips_clean),
        ("stops.csv", stops_clean), ("transfers.csv", transfers_clean),
    ]:
        with open(os.path.join(CLEAN_DIR, name), "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(rows)
    with open(os.path.join(CLEAN_DIR, "stop_times.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "pickup_type", "drop_off_type", "timepoint"])
        w.writerows(stop_times_clean)

    print(f"저장: {CLEAN_DIR} (routes {len(routes_clean)-1}, trips {len(trips_clean)-1}, "
          f"stops {len(stops_clean)-1}, stop_times {len(stop_times_clean)}, transfers {len(transfers_clean)-1})")

    # 노선별 요약(하루 운행횟수, 첫차/막차) - 팝업에 바로 쓰기 위한 가벼운 집계
    trips_by_route = {}
    for r in trips_rows[1:]:
        if r[0] in verified_routes:
            trips_by_route.setdefault(r[0], []).append(r[2])

    first_stop_time = {}  # trip_id -> departure_time at its first stop(=lowest stop_sequence)
    trip_stop_rows = {}
    for row in stop_times_clean:
        trip_stop_rows.setdefault(row[0], []).append(row)
    for trip_id, rows in trip_stop_rows.items():
        rows.sort(key=lambda r: int(r[4]))
        first_stop_time[trip_id] = rows[0][2]

    route_name = {r[0]: {"shortName": r[2], "longName": r[3], "type": r[4]} for r in routes_rows[1:]}
    route_summary = {}
    for route_id in sorted(verified_routes):
        trip_ids = trips_by_route.get(route_id, [])
        times = sorted(first_stop_time[t] for t in trip_ids if t in first_stop_time)
        info = route_name.get(route_id, {})
        route_summary[route_id] = {
            "shortName": info.get("shortName"),
            "longName": info.get("longName"),
            "type": info.get("type"),
            "typeLabel": ROUTE_TYPE_LABEL.get(info.get("type"), "기타"),
            "dailyTrips": len(times),
            "firstDeparture": times[0] if times else None,
            "lastDeparture": times[-1] if times else None,
        }

    with open(os.path.join(CLEAN_DIR, "route_summary.json"), "w", encoding="utf-8") as f:
        json.dump({
            "source": "KTDB GTFS(2025년 3월 평일 기준, 전국) - 대전권역(위도36.1~36.6,경도127.1~127.7) "
                      "정류장을 하나라도 지나는 노선만, 좌표로 검증해서 추림",
            "note": "dailyTrips/firstDeparture/lastDeparture는 2025-03 평일 1일 기준(토/일 구분 없이 "
                    "모든 요일 동일 운행으로 코딩돼 있음 - KTDB 자체 설명자료 참고)",
            "routes": route_summary,
        }, f, ensure_ascii=False, indent=1)
    print(f"노선 요약 저장: {len(route_summary)}개")

    # 기존 환승센터(5곳: 대전역/대전복합터미널/유성복합터미널/서대전역/신탄진역)에
    # 가장 가까운 GTFS 정류장(300m 이내)을 찾아서, 그 정류장 지나는 시외버스/
    # 철도 노선 요약을 붙임(시내버스는 기존 데이터와 중복이라 제외)
    centers = json.load(open(TRANSFER_CENTERS_PATH, encoding="utf-8"))

    # 시외버스/철도는 상행·하행이 route_id 끝 글자(U/D)만 다른 별개 route로
    # 잡혀있음(예: BR_ACC3_1100-2500-01_01U/...01D = 서울-대전 왕복) - 둘을
    # 합쳐서 "노선 1개(왕복)"로 보여줌(안 그러면 왕복인 걸 노선 2개로 세서
    # 개수가 실제의 2배로 부풀려짐 - 도시철도 1호선 상행/하행을 "노선 2개"로
    # 셌던 것과 같은 함정).
    def base_route_id(route_id):
        return route_id[:-1] if route_id[-1] in ("U", "D") else route_id

    stop_routes = {}  # stop_id -> set(base_route_id)
    base_to_raw = {}  # base_route_id -> set(raw route_id)
    for row in stop_times_clean:
        route_id = re.sub(r"_Ord\d+$", "", row[0])
        # 시내버스(0)·도시철도(1)는 기존 데이터(버스 시뮬레이션, 지하철 시뮬레이션)와
        # 그대로 중복이라 제외 - 시외버스/일반철도/고속철도만 새로운 정보
        if route_summary.get(route_id, {}).get("type") in ("0", "1"):
            continue
        base = base_route_id(route_id)
        stop_routes.setdefault(row[3], set()).add(base)
        base_to_raw.setdefault(base, set()).add(route_id)

    def merge_directions(raw_ids):
        infos = [route_summary[r] for r in sorted(raw_ids)]
        times = [t for info in infos for t in (info["firstDeparture"], info["lastDeparture"]) if t]
        short = next((i["shortName"] for i in infos if i["shortName"] and i["shortName"] != "-"), infos[0]["shortName"])
        return {
            "shortName": short,
            "longName": infos[0]["longName"],
            "type": infos[0]["type"],
            "typeLabel": infos[0]["typeLabel"],
            "directions": len(infos),
            "dailyTrips": sum(i["dailyTrips"] for i in infos),
            "firstDeparture": min(times) if times else None,
            "lastDeparture": max(times) if times else None,
        }

    def haversine_m(lat1, lon1, lat2, lon2):
        import math
        R = 6371000
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * R * math.asin(min(1, a ** 0.5))

    matched = 0
    for f in centers["features"]:
        lng, lat = f["geometry"]["coordinates"]
        nearest_stop, nearest_dist = None, 400
        for stop_id in stop_routes:
            slat, slon = stop_coord[stop_id]
            d = haversine_m(lat, lng, slat, slon)
            if d < nearest_dist:
                nearest_dist, nearest_stop = d, stop_id
        if nearest_stop is None:
            continue
        base_ids = sorted(stop_routes[nearest_stop])
        routes_here = [merge_directions(base_to_raw[b]) for b in base_ids]
        matched += 1
        f["properties"]["gtfsIntercity"] = {
            "nearestStop": stop_name[nearest_stop],
            "distanceM": round(nearest_dist),
            "routeCount": len(routes_here),
            "routes": routes_here,
        }
    print(f"환승센터 중 GTFS 시외/철도 정류장 매칭: {matched}개")

    with open(TRANSFER_CENTERS_PATH, "w", encoding="utf-8") as f:
        json.dump(centers, f, ensure_ascii=False)
    print(f"저장: {TRANSFER_CENTERS_PATH}")


if __name__ == "__main__":
    main()
