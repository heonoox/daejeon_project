# KTDB 2025년 네트워크(EMME 형식) 도로 네트워크(2024년 기준)에서 링크별로
# 공식 계산된 용량(veh/h)·자유속도(km/h)를 뽑아 (도로등급코드, 차로수) ->
# 중앙값 용량/속도 표로 만든다.
#
# 지금까지 프로젝트 곳곳(신호현시 용량, TVOS 도로구간 용량)에서 "차로당
# 1,800대/시(포화교통류율)" 라는 임시 가정을 써왔는데, 실제로 도로등급별로
# 보면 차이가 크다(예: 고속국도 2차로는 차로당 ~893, 기타도로(107) 2차로는
# 차로당 ~416 - 거의 절반 이하). EMME 네트워크는 이걸 링크마다 공식적으로
# 계산해둔 값이라(도로등급+차로수+설계속도 등을 반영) 이걸로 교체한다.
#
# 도로등급코드(roadType)는 표준노드링크의 ROAD_RANK와 같은 체계
# (101=고속국도...108=고속도로연결램프, 999=센트로이드커넥터는 제외).
#
# shortcut: (도로등급,차로수) 쌍의 중앙값을 쓴다 - 실제로는 같은 쌍 안에서도
# VDF(상세 도로 세부등급)에 따라 값이 갈리지만(예: 103/3차로가 801~936
# 사이 등), 링크 단위 완전 매칭보다 훨씬 현실적인 근사치라 이 정도로 충분.
import json
import os
import statistics
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
EMME_PATH = os.path.join(
    ROOT,
    "raw_ktdb_2025/04_네트워크_도로_2024-2035/"
    "2025-TRNT-RO-04 (도로)대전세종충청권 네트워크(2024-2035)/01. 도로네트워크/2024_DAEJEON_도로.in",
)
OUTPUT_PATH = os.path.join(ROOT, "public/data/traffic/emme_capacity_lookup.json")


def main():
    caps = defaultdict(list)
    speeds = defaultdict(list)
    in_links = False
    with open(EMME_PATH, encoding="utf-8") as f:
        for line in f:
            if line.startswith("t links"):
                in_links = True
                continue
            if not in_links or not line.startswith("a "):
                continue
            parts = line.split()
            if len(parts) < 10:
                continue
            road_type, lanes_raw = parts[5], parts[6]
            if road_type == "999":  # 센트로이드 커넥터 - 실제 도로 아님
                continue
            try:
                lanes = int(float(lanes_raw))
                free_speed = float(parts[8])
                capacity = float(parts[9])
            except ValueError:
                continue
            key = f"{road_type}_{lanes}"
            caps[key].append(capacity)
            speeds[key].append(free_speed)

    table = {}
    for key, vals in caps.items():
        table[key] = {
            "capacityVehPerHour": round(statistics.median(vals)),
            "freeSpeedKmh": round(statistics.median(speeds[key]), 1),
            "sampleCount": len(vals),
        }

    print(f"(도로등급,차로수) 조합 {len(table)}개 추출")
    for key in sorted(table, key=lambda k: (k.split("_")[0], int(k.split("_")[1]))):
        print(f"  {key}: {table[key]}")

    output = {
        "source": "KTDB 2025년 네트워크(EMME 형식, 대전세종충청권 도로) 2024년 기준 - "
                   "(도로등급코드_차로수)별 링크 용량(veh/h)·자유속도(km/h) 중앙값",
        "note": "도로등급코드는 표준노드링크 ROAD_RANK와 동일 체계(101=고속국도...108=고속도로연결램프)",
        "table": table,
    }
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=1)
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
