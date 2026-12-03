"""
버스 노선 검증: SUMO transit_final.rou.xml의 각 bus_<routeId> 노선이 거치는
busStop 순서를, 이 레포의 공식 데이터(bus_route_stops.json, TAGO stopId 기준)와
비교한다.

실행 위치: sumo_package 폴더 (transit_final.rou.xml, transit_final.add.xml 있는 곳)
필요 파일: bus_route_stops.json을 daejeon_project/public/data/bus/에서 복사해 와서
          같은 폴더에 두거나, BUS_ROUTE_STOPS_PATH를 그 경로로 바꿀 것.

사용법: python verify_bus_routes.py
"""
import json
import re
import xml.etree.ElementTree as ET

BUS_ROUTE_STOPS_PATH = "bus_route_stops.json"  # 레포에서 복사해온 경로로 수정
ROU_PATH = "transit_final.rou.xml"

official = json.load(open(BUS_ROUTE_STOPS_PATH, encoding="utf-8"))

# rou.xml에서 route="bus_<id>"를 쓰는 <trip>/<flow> + 그 안의 <stop busStop="wsyn_stop_XXXXX"/> 순서 추출
tree = ET.parse(ROU_PATH)
root = tree.getroot()

sumo_sequences = {}  # routeId -> [stopId, ...]
for el in root:
    route_attr = el.get("route")
    if not route_attr or not route_attr.startswith("bus_"):
        continue
    route_id = route_attr[len("bus_"):]
    stops = []
    for stop_el in el.findall("stop"):
        bs = stop_el.get("busStop", "")
        # "wsyn_stop_30770" 또는 순환노선 중복방문용 "wsyn_stop_30770_2" 모두
        # 대비 - stop_ 바로 뒤 숫자(진짜 stopId)만 뽑는다. 끝 숫자만 뽑으면
        # "_2" 접미사에 걸려 틀린 값이 나옴.
        m = re.search(r"stop_(\d+)", bs)
        if m:
            stops.append(m.group(1))
    if stops:
        sumo_sequences.setdefault(route_id, stops)

print(f"SUMO에서 정류장 순서를 찾은 노선: {len(sumo_sequences)}개 / 공식 데이터 노선: {len(official)}개\n")

missing_in_sumo = set(official.keys()) - set(sumo_sequences.keys())
if missing_in_sumo:
    print(f"[누락] SUMO에 아예 없는 노선 {len(missing_in_sumo)}개: {sorted(missing_in_sumo)[:20]}\n")

problems = []
for route_id, seq in sumo_sequences.items():
    off = official.get(route_id)
    if off is None:
        problems.append((route_id, "공식 데이터에 없는 노선(SUMO에만 존재)", None, None))
        continue
    off_ids = [s["stopId"] for s in off]
    if seq == off_ids:
        continue
    # 길이 차이 / 순서 차이 둘 다 체크
    missing = [s for s in off_ids if s not in seq]
    extra = [s for s in seq if s not in off_ids]
    if missing or extra:
        problems.append((route_id, f"정류장 누락/추가 (누락 {len(missing)}, 추가 {len(extra)})", missing[:5], extra[:5]))
    else:
        problems.append((route_id, "정류장 집합은 같은데 순서가 다름", None, None))

print(f"총 {len(sumo_sequences)}개 노선 중 문제 있는 노선: {len(problems)}개\n")
for route_id, reason, a, b in problems[:30]:
    print(f"  {route_id}: {reason}  {a or ''} {b or ''}")

if len(problems) > 30:
    print(f"  ... 외 {len(problems) - 30}개 더")

# 어떤 정류장이 가장 많은 노선에서 공통으로 빠지는지 집계 - 노선 개별
# 문제가 아니라 "이 정류장 자체가 네트워크에서 빠졌다"는 패턴을 찾기 위함
from collections import Counter
missing_counter = Counter()
for route_id, seq in sumo_sequences.items():
    off = official.get(route_id)
    if not off:
        continue
    off_ids = [s["stopId"] for s in off]
    for sid in off_ids:
        if sid not in seq:
            missing_counter[sid] += 1

print("\n[가장 많은 노선에서 공통으로 빠진 정류장 Top 15]")
for sid, cnt in missing_counter.most_common(15):
    name = next((s["name"] for off in official.values() for s in off if s["stopId"] == sid), "?")
    print(f"  stopId {sid} ({name}): {cnt}개 노선에서 누락")
