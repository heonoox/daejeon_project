# KTDB 목적OD(2024, 683×683 존단위 집계)를 MATSim plans.xml(개별 에이전트)로
# "인구 합성"한다 - OD는 "이 존 쌍 사이에 하루 몇 통행"이라는 숫자일 뿐이라,
# MATSim이 요구하는 "사람 한 명 한 명의 하루 일정(home→활동→home)"으로
# 바꿔야 함.
#
# 범위 제한:
# - 출발/도착 둘 다 내부존(467개, 폴리곤 있는 것)인 통행만 씀 - 외부존(216개)은
#   경계 폴리곤이 없어서 좌표를 못 만듦(건너뛴 통행은 전부 "외부권역 관련"이라
#   대전 지역 시뮬레이션 1차 버전엔 영향 작음).
# - 귀가(목적OD 칼럼)는 뺌 - 출근/등교/업무/기타 각각이 이미 "집→활동→집"
#   왕복 하나를 이루므로, 귀가까지 더하면 왕복을 두 번 세는 꼴이 됨.
# - 수단은 전부 "car" 고정 - network.xml이 차량망만 있어서(대중교통 스케줄
#   미변환) 버스/도보까지 수단분담 맞추려면 그 작업이 먼저 끝나야 함.
#
# 샘플링: 전체(출근+등교+업무+기타) 약 1,231만 통행/일을 전부 에이전트로
# 만들면 노트북에서 못 돌릴 규모라, SAMPLE_RATE(기본 1%)만큼만 확률적으로
# 뽑음 - 기댓값 반올림(소수부를 확률로 반영)이라 통행량 적은 존쌍도 가끔
# 뽑힘. 샘플만 쓰므로 실제 돌릴 때 MATSim config의 flowCapacityFactor/
# storageCapacityFactor를 SAMPLE_RATE와 같은 값으로 맞춰야 도로가 실제
# 교통량처럼 보임(안 맞추면 도로가 텅 빈 것처럼 나옴) - config.xml 작성은
# 다음 단계.
#
# 출발/도착 시각은 통계청 등 공식 시간대별 분포를 못 구해서 목적별로
# 상식적인 범위의 정규분포 근사(출근 07:30±40분, 등교 08:00±25분,
# 업무 09~17시 균등, 기타 09~20시 균등) - shortcut: 검증된 시간대 분포
# 아님, KTDB나 가구통행실태조사에 시간대 자료 있으면 나중에 교체.
import json
import os
import random

from pyproj import Transformer

ROOT = os.path.dirname(os.path.abspath(__file__))
MODE_OD_PATH = os.path.join(ROOT, "raw_ktdb_2025/06_주수단OD_2024_2030/2024 주수단 OD.csv")
PURPOSE_OD_PATH = os.path.join(ROOT, "raw_ktdb_2025/07_목적OD_2024_2030/2024 목적 OD.csv")
ZONES_PATH = os.path.join(ROOT, "public/data/zones/daejeon_sejong_chungcheong_zones.geojson")
OUTPUT_PATH = os.path.join(ROOT, "public/data/matsim/plans.xml")

CRS_PROJ4 = "+proj=tmerc +lat_0=38 +lon_0=127 +k=1 +x_0=310580.0 +y_0=599755.7 +ellps=GRS80 +units=m +no_defs"
SAMPLE_RATE = 0.01  # 1% - 늘리려면 이 값과 MATSim config의 flowCapacityFactor를 같이 조정

PURPOSE_CONFIG = {
    # column: (activity type, duration_hours, departure 범위(시,분) 삼각분포 근사용 (min, mode, max))
    "출근": ("work", 8.0, (6.0, 7.5, 9.5)),
    "등교": ("education", 6.0, (7.0, 8.0, 9.0)),
    "업무": ("work", 4.0, (8.0, 12.0, 17.0)),
    "기타": ("other", 2.0, (9.0, 13.0, 20.0)),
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
    return (minx + maxx) / 2, (miny + maxy) / 2  # 100번 다 실패하면 bbox 중심으로 타협


def sample_departure(time_range):
    lo, mode, hi = time_range
    hour = random.triangular(lo, hi, mode)
    hour = max(0.0, min(23.98, hour))
    h = int(hour)
    m = int((hour - h) * 60)
    return f"{h:02d}:{m:02d}:00"


def add_hours(time_str, hours):
    h, m, s = map(int, time_str.split(":"))
    total_min = h * 60 + m + round(hours * 60)
    total_min = total_min % (24 * 60)
    return f"{total_min // 60:02d}:{total_min % 60:02d}:00"


def main():
    import pandas as pd

    purpose_df = pd.read_csv(PURPOSE_OD_PATH)
    zones = json.load(open(ZONES_PATH, encoding="utf-8"))
    zone_geom = {f["properties"]["zoneId"]: f["geometry"] for f in zones["features"]}
    internal_ids = set(zone_geom.keys())

    transformer = Transformer.from_crs("EPSG:4326", CRS_PROJ4, always_xy=True)

    def xy_in_zone(zone_id):
        lng, lat = random_point_in_multipolygon(zone_geom[zone_id])
        return transformer.transform(lng, lat)

    mask = purpose_df["출발"].isin(internal_ids) & purpose_df["도착"].isin(internal_ids)
    internal_od = purpose_df[mask]
    print(f"내부-내부 존쌍 {len(internal_od)}개 (전체 {len(purpose_df)}개 중)")

    person_id = 0
    purpose_counts = {k: 0 for k in PURPOSE_CONFIG}

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as out:
        out.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        out.write('<!DOCTYPE population SYSTEM "http://www.matsim.org/files/dtd/population_v6.dtd">\n')
        out.write("<population>\n")

        for row in internal_od.itertuples(index=False):
            origin, dest = row.출발, row.도착
            if origin == dest:
                continue  # 같은 존 안에서의 통행은 출발/도착 좌표가 사실상 같아져 의미 없음
            for col, (act_type, duration_h, time_range) in PURPOSE_CONFIG.items():
                daily_trips = getattr(row, col)
                if daily_trips <= 0:
                    continue
                expected_agents = daily_trips * SAMPLE_RATE
                n_agents = int(expected_agents) + (1 if random.random() < (expected_agents % 1) else 0)
                for _ in range(n_agents):
                    person_id += 1
                    purpose_counts[col] += 1
                    hx, hy = xy_in_zone(origin)
                    ax, ay = xy_in_zone(dest)
                    depart = sample_departure(time_range)
                    arrive_home = add_hours(depart, duration_h + 1.0)  # 활동시간 + 왕복 이동시간 어림(1시간)

                    out.write(f'  <person id="p{person_id}">\n')
                    out.write('    <plan selected="yes">\n')
                    out.write(f'      <activity type="home" x="{hx:.1f}" y="{hy:.1f}" end_time="{depart}"/>\n')
                    out.write('      <leg mode="car"/>\n')
                    out.write(f'      <activity type="{act_type}" x="{ax:.1f}" y="{ay:.1f}" end_time="{arrive_home}"/>\n')
                    out.write('      <leg mode="car"/>\n')
                    out.write(f'      <activity type="home" x="{hx:.1f}" y="{hy:.1f}"/>\n')
                    out.write("    </plan>\n")
                    out.write("  </person>\n")

        out.write("</population>\n")

    print(f"샘플링(SAMPLE_RATE={SAMPLE_RATE}) 후 에이전트(=사람=왕복 통행 1건) 수: {person_id}명")
    for k, v in purpose_counts.items():
        print(f"  {k}: {v}명")
    size_mb = os.path.getsize(OUTPUT_PATH) / 1024 / 1024
    print(f"저장: {OUTPUT_PATH} ({size_mb:.1f}MB)")


if __name__ == "__main__":
    main()
