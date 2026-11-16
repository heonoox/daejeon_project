# what-if: 버스 노선 하나를 없앴을 때, "트램 도보권 밖이라 승용차로 갈아탄
# 것으로 가정"한 승객만큼 car 에이전트를 추가한 plans.xml 변형본을 만든다.
# (트램 도보권 안 승객은 analyze_route_removal_impact.cjs에서 이미 트램
# 흡수로 계산했으니 여기선 안 더함 - 중복 방지)
#
# 기존 76,842명 에이전트(build_matsim_population.py 산출물)는 그대로 복사
# 하고, 새 에이전트만 끝에 추가 - 원본 plans.xml은 안 건드림.
#
# 새 에이전트의 출발/도착 위치: 그 노선의 실제 정류장 좌표(seq 순서상 다른
# 정류장과 짝지음 - "그 구간을 타던 사람이 이제 직접 운전해서 간다"는
# 근사). 출발 시각: 그 정류장의 실측 평일 시간대별 승차인원 분포를 그대로
# 씀(build_matsim_population.py의 목적별 일반 분포보다 더 데이터에 근거).
#
# shortcut: 목적지를 "노선 안 다른 정류장 중 무작위"로 근사(실제 각
# 승객의 진짜 목적지 데이터 없음) - 왕복통행 가정도 기존 스크립트와 동일.
#
# 사용법: python inject_route_removal_car_demand.py <routeId>
import json
import os
import random
import sys

from pyproj import Transformer

ROOT = os.path.dirname(os.path.abspath(__file__))
PLANS_PATH = os.path.join(ROOT, "public/data/matsim/plans.xml")
ROUTE_STOPS_PATH = os.path.join(ROOT, "public/data/bus/bus_route_stops.json")
RIDERSHIP_PATH = os.path.join(ROOT, "public/data/bus/route_stop_ridership.json")
OVERLAP_PATH = os.path.join(ROOT, "public/data/analysis/bus_tram_overlap.json")

CRS_PROJ4 = "+proj=tmerc +lat_0=38 +lon_0=127 +k=1 +x_0=310580.0 +y_0=599755.7 +ellps=GRS80 +units=m +no_defs"
SAMPLE_RATE = 0.01  # build_matsim_population.py와 반드시 동일하게 맞춤

random.seed(42)


def main():
    if len(sys.argv) < 2:
        print("사용법: python inject_route_removal_car_demand.py <routeId>")
        sys.exit(1)
    route_id = sys.argv[1]

    route_stops = json.load(open(ROUTE_STOPS_PATH, encoding="utf-8")).get(route_id)
    ridership = json.load(open(RIDERSHIP_PATH, encoding="utf-8"))["routes"].get(route_id)
    overlap_data = json.load(open(OVERLAP_PATH, encoding="utf-8"))["routes"]
    overlap = next((r for r in overlap_data if r["routeId"] == route_id), None)
    if not route_stops or not ridership:
        print(f"routeId {route_id}: bus_route_stops.json 또는 route_stop_ridership.json에 없음")
        sys.exit(1)

    overlap_pct = overlap["overlapPercent"] if overlap else 0
    car_share = 1 - overlap_pct / 100  # 트램 도보권 밖(=차로 전환 가정) 비율

    transformer = Transformer.from_crs("EPSG:4326", CRS_PROJ4, always_xy=True)
    other_stops = [s for s in route_stops if len(route_stops) > 1]

    output_path = os.path.join(ROOT, f"public/data/matsim/plans_route{route_id}_removed.xml")

    person_id_start = 90000000  # 기존 에이전트(최대 수만 명대)와 안 겹치게 큰 번호대에서 시작
    person_id = person_id_start
    new_person_count = 0

    new_persons_xml = []
    for stop in route_stops:
        stop_data = ridership["stops"].get(stop["stopId"])
        if not stop_data:
            continue
        hx, hy = transformer.transform(stop["lng"], stop["lat"])
        for hour_label, counts in stop_data.get("byDay", {}).get("평일", {}).items():
            board = counts.get("board", 0) * car_share
            expected = board * SAMPLE_RATE
            n_agents = int(expected) + (1 if random.random() < (expected % 1) else 0)
            if n_agents <= 0:
                continue
            h = int(hour_label.split(":")[0])
            for _ in range(n_agents):
                dest_stop = random.choice([s for s in other_stops if s["stopId"] != stop["stopId"]])
                ax, ay = transformer.transform(dest_stop["lng"], dest_stop["lat"])
                m = random.randint(0, 59)
                depart = f"{h:02d}:{m:02d}:00"
                total_min = (h * 60 + m + 60) % (24 * 60)  # 활동 1시간 가정 후 귀가
                arrive_home = f"{total_min // 60:02d}:{total_min % 60:02d}:00"

                person_id += 1
                new_person_count += 1
                new_persons_xml.append(
                    f'  <person id="r{route_id}-{person_id}">\n'
                    '    <plan selected="yes">\n'
                    f'      <activity type="home" x="{hx:.1f}" y="{hy:.1f}" end_time="{depart}"/>\n'
                    '      <leg mode="car"/>\n'
                    f'      <activity type="other" x="{ax:.1f}" y="{ay:.1f}" end_time="{arrive_home}"/>\n'
                    '      <leg mode="car"/>\n'
                    f'      <activity type="home" x="{hx:.1f}" y="{hy:.1f}"/>\n'
                    "    </plan>\n"
                    "  </person>\n"
                )

    print(f"노선 {ridership['routeNo']}번 제거 - 트램 도보권 밖 추정 비율 {car_share*100:.1f}% 적용")
    print(f"추가 car 에이전트(샘플링 {SAMPLE_RATE*100:.0f}%): {new_person_count}명")

    with open(PLANS_PATH, encoding="utf-8") as f:
        original = f.read()
    if "</population>" not in original:
        print("plans.xml 형식이 예상과 달라서 중단(</population> 못 찾음)")
        sys.exit(1)
    combined = original.replace("</population>", "".join(new_persons_xml) + "</population>")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(combined)
    print(f"저장: {output_path}")
    print(
        "\n이 파일을 MATSim config.xml의 inputPlansFile로 바꿔서 돌리면,\n"
        "지금 결과(output_counts.xml)와 비교해서 그 노선 제거가 도로 혼잡에\n"
        "미치는 영향을 볼 수 있습니다. network.xml/config.xml은 그대로 써도 됩니다."
    )


if __name__ == "__main__":
    main()
