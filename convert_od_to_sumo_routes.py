# KTDB 목적OD(build_matsim_population.py와 같은 원본)를 SUMO trip 파일로
# 변환 - SUMO Web Wizard가 만드는 랜덤 교통량 대신, 우리가 MATSim에도 쓴
# 실제 수요로 SUMO를 돌리기 위함(그래야 "허브/노선 바꾸면 혼잡도가
# 바뀐다"는 비교가 랜덤 노이즈가 아니라 의미 있는 비교가 됨).
#
# 필요한 것: SUMO에서 만든 네트워크 파일(osmWebWizard.py로 대전 지역을
# 받으면 나오는 *.net.xml). 그 안의 도로(edge) 좌표계로 변환해야 해서
# network 옵션이 필수.
#
# 결과(trips.xml)는 바로 못 돌리고, SUMO의 duarouter로 한 번 더 변환해야
# 실제 경로(route)가 생김:
#   duarouter -n <net.xml> -t daejeon.trips.xml -o daejeon.rou.xml
# 그 다음 sumo-gui -n <net.xml> -r daejeon.rou.xml 로 실행.
#
# 사용법: python convert_od_to_sumo_routes.py --network <net.xml>
import argparse
import json
import os
import random

import sumolib
from pyproj import Transformer

ROOT = os.path.dirname(os.path.abspath(__file__))
PURPOSE_OD_PATH = os.path.join(ROOT, "raw_ktdb_2025/07_목적OD_2024_2030/2024 목적 OD.csv")
ZONES_PATH = os.path.join(ROOT, "public/data/zones/daejeon_sejong_chungcheong_zones.geojson")

SAMPLE_RATE = 0.01  # build_matsim_population.py와 동일 - MATSim 결과와 규모 비교 가능하게

PURPOSE_CONFIG = {
    "출근": (8.0, (6.0, 7.5, 9.5)),
    "등교": (6.0, (7.0, 8.0, 9.0)),
    "업무": (4.0, (8.0, 12.0, 17.0)),
    "기타": (2.0, (9.0, 13.0, 20.0)),
}

random.seed(42)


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


def random_point_in_multipolygon(geometry):
    polys = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    rings = [poly[0] for poly in polys]
    xs = [p[0] for ring in rings for p in ring]
    ys = [p[1] for ring in rings for p in ring]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    for _ in range(100):
        x = random.uniform(minx, maxx)
        y = random.uniform(miny, maxy)
        if any(point_in_ring(x, y, ring) for ring in rings):
            return x, y
    return (minx + maxx) / 2, (miny + maxy) / 2


def sample_hour(time_range):
    lo, mode, hi = time_range
    h = random.triangular(lo, hi, mode)
    return max(0.0, min(23.98, h))


def nearest_car_edge(net, x, y):
    for r in (50, 150, 400, 1000):
        candidates = [e for e in net.getNeighboringEdges(x, y, r) if e[0].allows("passenger")]
        if candidates:
            candidates.sort(key=lambda e: e[1])
            return candidates[0][0].getID()
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--network", required=True, help="SUMO *.net.xml 경로(osmWebWizard.py로 만든 것)")
    parser.add_argument("--output", default="daejeon_od.trips.xml")
    args = parser.parse_args()

    print(f"네트워크 로딩: {args.network}")
    net = sumolib.net.readNet(args.network)

    import pandas as pd
    purpose_df = pd.read_csv(PURPOSE_OD_PATH)
    zones = json.load(open(ZONES_PATH, encoding="utf-8"))
    zone_geom = {f["properties"]["zoneId"]: f["geometry"] for f in zones["features"]}
    internal_ids = set(zone_geom.keys())

    mask = purpose_df["출발"].isin(internal_ids) & purpose_df["도착"].isin(internal_ids)
    internal_od = purpose_df[mask]
    print(f"내부-내부 존쌍 {len(internal_od)}개 (전체 {len(purpose_df)}개 중)")

    trip_id = 0
    skipped_no_edge = 0
    written = 0

    with open(args.output, "w", encoding="utf-8") as out:
        out.write('<?xml version="1.0" encoding="UTF-8"?>\n<routes>\n')
        out.write('  <vType id="car" vClass="passenger"/>\n')

        trips = []
        for row in internal_od.itertuples(index=False):
            origin, dest = row.출발, row.도착
            if origin == dest:
                continue
            for col, (duration_h, time_range) in PURPOSE_CONFIG.items():
                daily_trips = getattr(row, col)
                if daily_trips <= 0:
                    continue
                expected = daily_trips * SAMPLE_RATE
                n_agents = int(expected) + (1 if random.random() < (expected % 1) else 0)
                for _ in range(n_agents):
                    lng1, lat1 = random_point_in_multipolygon(zone_geom[origin])
                    lng2, lat2 = random_point_in_multipolygon(zone_geom[dest])
                    hour = sample_hour(time_range)
                    trips.append((hour, lng1, lat1, lng2, lat2))

        trips.sort(key=lambda t: t[0])  # SUMO route 파일은 depart 시각 오름차순이어야 함

        for hour, lng1, lat1, lng2, lat2 in trips:
            x1, y1 = net.convertLonLat2XY(lng1, lat1)
            x2, y2 = net.convertLonLat2XY(lng2, lat2)
            from_edge = nearest_car_edge(net, x1, y1)
            to_edge = nearest_car_edge(net, x2, y2)
            if not from_edge or not to_edge or from_edge == to_edge:
                skipped_no_edge += 1
                continue
            trip_id += 1
            depart_sec = round(hour * 3600)
            out.write(f'  <trip id="t{trip_id}" type="car" depart="{depart_sec}" from="{from_edge}" to="{to_edge}"/>\n')
            written += 1

        out.write("</routes>\n")

    print(f"작성: {written}개, 네트워크 범위 밖이라 건너뜀: {skipped_no_edge}개")
    print(f"저장: {args.output}")
    print(
        "\n다음 단계:\n"
        f"  duarouter -n {args.network} -t {args.output} -o daejeon.rou.xml\n"
        f"  sumo-gui -n {args.network} -r daejeon.rou.xml"
    )


if __name__ == "__main__":
    main()
