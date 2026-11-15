# KTDB EMME 도로 네트워크(2024_DAEJEON_도로.in, 대전세종충청권 전체 - 노드
# ~9만개·링크 ~21만개)를 MATSim network.xml(network_v2 DTD)로 그대로 변환.
#
# EMME 노드 좌표(X,Y)는 이미 미터 단위 투영좌표계("지역좌표계" - TVOS/
# 표준노드링크와 같은 계열)라서 위경도로 바꿀 필요 없이 그대로 MATSim
# x/y로 씀(MATSim은 특정 좌표계를 요구하지 않고, 미터 단위 평면좌표면 됨).
#
# 필드 매핑(EMME "a fromNode toNode length(km) modes roadType lanes VDF
# freeSpeed(km/h) capacity(veh/h) futureYear" -> MATSim link):
#   length(m)   = length(km) * 1000
#   freespeed(m/s) = freeSpeed(km/h) / 3.6
#   capacity    = capacity(veh/h) 그대로(MATSim capperiod 기본값이 1시간이라 단위 그대로 맞음)
#   permlanes   = lanes 그대로
#   oneway      = 1 고정(EMME 링크가 이미 방향별로 따로 있어서 항상 참)
#   modes       = "car" 고정 - 대중교통 전용 네트워크는 별도(트램/버스/지하철
#                 스케줄 변환은 이 스크립트 범위 밖, pt2matsim 등으로 따로 해야 함)
#
# 센트로이드 커넥터(도로등급 999, 존 중심점↔네트워크 연결용)도 그대로 포함
# - MATSim 수요 배정(에이전트가 존에서 출발/도착)에 필수적인 구조라서 뺴면 안 됨.
#
# shortcut: 이건 "네트워크"만 변환한 것 - 수요(인구/통행계획, plans.xml)는
# KTDB OD가 존 단위 집계치라 개별 에이전트로 바꾸는 인구 합성(population
# synthesis)이 따로 필요하고, 대중교통 스케줄도 따로 변환해야 함. 둘 다
# 이 스크립트 다음 단계.
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
EMME_PATH = os.path.join(
    ROOT,
    "raw_ktdb_2025/04_네트워크_도로_2024-2035/"
    "2025-TRNT-RO-04 (도로)대전세종충청권 네트워크(2024-2035)/01. 도로네트워크/2024_DAEJEON_도로.in",
)
OUTPUT_DIR = os.path.join(ROOT, "public/data/matsim")
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "network.xml")


def main():
    nodes = []  # (id, x, y)
    links = []  # (id, from, to, length_m, freespeed_mps, capacity, permlanes)
    section = None
    link_id = 0

    with open(EMME_PATH, encoding="utf-8") as f:
        for line in f:
            if line.startswith("t nodes"):
                section = "nodes"
                continue
            if line.startswith("t links"):
                section = "links"
                continue
            if not line.startswith("a"):
                continue

            if section == "nodes":
                parts = line.split()
                # 노드 줄은 "a* nodeId X Y 0 0 region"과 "a nodeId X Y 0 0 region"
                # 두 표기가 섞여 있음(EMME 갱신분 표시 - 둘 다 같은 구조라 그대로 처리)
                node_id, x, y = parts[1], parts[2], parts[3]
                nodes.append((node_id, x, y))
            elif section == "links" and line.startswith("a "):
                parts = line.split()
                if len(parts) < 10:
                    continue
                from_node, to_node, length_km = parts[1], parts[2], float(parts[3])
                lanes, free_speed_kmh, capacity = parts[6], float(parts[8]), float(parts[9])
                link_id += 1
                links.append((
                    link_id, from_node, to_node,
                    length_km * 1000,
                    free_speed_kmh / 3.6,
                    capacity,
                    lanes,
                ))

    print(f"노드 {len(nodes)}개, 링크 {len(links)}개 파싱 완료")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as out:
        out.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        out.write('<!DOCTYPE network SYSTEM "http://www.matsim.org/files/dtd/network_v2.dtd">\n')
        out.write('<network name="대전세종충청권 도로망(KTDB EMME 2024년 기준 변환)">\n')
        out.write("  <nodes>\n")
        for node_id, x, y in nodes:
            out.write(f'    <node id="{node_id}" x="{x}" y="{y}"/>\n')
        out.write("  </nodes>\n")
        out.write('  <links capperiod="01:00:00">\n')
        for lid, fn, tn, length_m, freespeed, capacity, lanes in links:
            out.write(
                f'    <link id="{lid}" from="{fn}" to="{tn}" length="{length_m:.1f}" '
                f'freespeed="{freespeed:.3f}" capacity="{capacity:.0f}" permlanes="{lanes}" '
                f'oneway="1" modes="car"/>\n'
            )
        out.write("  </links>\n")
        out.write("</network>\n")

    size_mb = os.path.getsize(OUTPUT_PATH) / 1024 / 1024
    print(f"저장: {OUTPUT_PATH} ({size_mb:.1f}MB)")


if __name__ == "__main__":
    main()
