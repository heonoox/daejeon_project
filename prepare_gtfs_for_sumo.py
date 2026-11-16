# 우리 프로젝트의 정제된 GTFS(public/data/gtfs/, KTDB route_type 체계)를
# SUMO의 gtfs2pt.py가 기대하는 표준 GTFS(.txt, 국제표준 route_type)로
# 변환 - 시내버스(KTDB 0)+도시철도(KTDB 1)만 남기고(시외버스/일반철도/
# 고속철도는 대전 시내 혼잡 분석 범위 밖이라 제외), agency.txt/
# calendar.txt는 raw_ktdb_2025의 원본(agency.md/calender.md, 둘 다 KTDB가
# 이미 표준 GTFS 필드로 준 것)을 그대로 복사.
#
# KTDB -> GTFS 표준 route_type: 0(버스)->3, 1(도시철도)->1
import csv
import os
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "public/data/gtfs")
RAW = os.path.join(ROOT, "raw_ktdb_2025/12_GTFS_전국_2025_03_원본")
OUT = os.path.join(ROOT, "public/data/gtfs_sumo")

KTDB_TO_GTFS_TYPE = {"0": "3", "1": "1"}  # 버스->3, 도시철도->1(GTFS 표준)
KEEP_KTDB_TYPES = set(KTDB_TO_GTFS_TYPE)


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    os.makedirs(OUT, exist_ok=True)

    routes = read_csv(os.path.join(SRC, "routes.csv"))
    kept_routes = [r for r in routes if r["route_type"] in KEEP_KTDB_TYPES]
    for r in kept_routes:
        r["route_type"] = KTDB_TO_GTFS_TYPE[r["route_type"]]
    kept_route_ids = {r["route_id"] for r in kept_routes}
    print(f"노선: {len(routes)}개 중 버스+도시철도 {len(kept_routes)}개만 남김")
    write_csv(os.path.join(OUT, "routes.txt"), kept_routes, list(routes[0].keys()))

    trips = read_csv(os.path.join(SRC, "trips.csv"))
    kept_trips = [t for t in trips if t["route_id"] in kept_route_ids]
    kept_trip_ids = {t["trip_id"] for t in kept_trips}
    print(f"trip: {len(trips)}개 중 {len(kept_trips)}개")
    write_csv(os.path.join(OUT, "trips.txt"), kept_trips, list(trips[0].keys()))

    # stop_times.csv가 커서(33MB) 스트리밍으로 처리
    used_stop_ids = set()
    stop_times_fields = None
    with open(os.path.join(SRC, "stop_times.csv"), encoding="utf-8") as fin, \
         open(os.path.join(OUT, "stop_times.txt"), "w", newline="", encoding="utf-8") as fout:
        reader = csv.DictReader(fin)
        stop_times_fields = reader.fieldnames
        writer = csv.DictWriter(fout, fieldnames=stop_times_fields)
        writer.writeheader()
        n = 0
        for row in reader:
            if row["trip_id"] in kept_trip_ids:
                writer.writerow(row)
                used_stop_ids.add(row["stop_id"])
                n += 1
    print(f"stop_times: {n}개 행 유지, 참조된 정류장 {len(used_stop_ids)}개")

    stops = read_csv(os.path.join(SRC, "stops.csv"))
    kept_stops = [s for s in stops if s["stop_id"] in used_stop_ids]
    print(f"정류장: {len(stops)}개 중 {len(kept_stops)}개")
    write_csv(os.path.join(OUT, "stops.txt"), kept_stops, list(stops[0].keys()))

    shutil.copy(os.path.join(RAW, "agency.md"), os.path.join(OUT, "agency.txt"))
    shutil.copy(os.path.join(RAW, "calender.md"), os.path.join(OUT, "calendar.txt"))

    print(f"\n저장: {OUT}/ (routes.txt, trips.txt, stop_times.txt, stops.txt, agency.txt, calendar.txt)")


if __name__ == "__main__":
    main()
