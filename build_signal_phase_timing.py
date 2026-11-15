# UTIC 신호 개방 데이터(대전 L30) 중 crossInfo+crossDetailInfo+weekday_plan+
# operation_plan 4개 파일을 그대로(평균 내지 않고, 교차로×요일×시간대×현시
# 슬롯 단위로 전부) 묶어서 "지금 이 순간 이 교차로가 어느 방향에 초록불을
# 주고 있는지" 계산할 수 있는 데이터셋을 만든다.
#
# signal_map.csv(가장 세부적인 스텝 단위 파일)는 PLAN_TP(0~6)가 weekday_plan의
# INT_PLAN_NO(교차로마다 다른 범위, 예: 373번 교차로는 1~4)와 개수도 안 맞고
# 공식 문서로 확인된 매칭 키가 없어서 - 잘못 짝지으면 틀린 신호를 "실측"이라고
# 보여주는 꼴이 되므로 이번엔 안 쓴다(raw 파일은 보존, 나중에 매칭 키가
# 확인되면 추가 가능).
#
# 현시 코드 해석(crossDetailInfo의 *_PHASE_CONF_CD, 공식 문서 없이 데이터
# 패턴으로 추정 - S코드가 거의 항상 180도 차이 나는 두 방위각 쌍으로
# 나오는 것으로 직진(양방향 동시) 현시임을 확인):
#   S + 방위각 2개(거의 180도 차이) = 직진현시(두 접근로 동시 직진)
#   L + 방위각 2개                 = 좌회전현시(해당 접근로들 좌회전)
#   P + 방위각 1개                 = 보행신호(해당 접근로 횡단보도)
#
# 각 방위각마다 그 방향 접근로의 차로수(lanes)를 표준노드링크(daejeon_link.geojson)
# 에서 찾아 붙인다 - 신호 초록시간만으로는 "용량"을 알 수 없고(차로수가 곱해져야
# 함) 지도에 차로수가 안 보인다는 지적에 따라 추가. 교차로 좌표에서 그 방위각
# 방향으로 40m 안에 있는 가장 가까운 링크의 LANES를 쓴다(매칭 안 되면 null).
import json
import math
import os
import re
from collections import defaultdict

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(ROOT, "public/data/traffic/raw/signal")
NODELINK_PATH = os.path.join(ROOT, "public/data/nodelink/daejeon_link.geojson")
CAPACITY_LOOKUP_PATH = os.path.join(ROOT, "public/data/traffic/emme_capacity_lookup.json")
OUTPUT_PATH = os.path.join(ROOT, "public/data/traffic/signal_phase_timing.json")
SATURATION_FLOW_PER_LANE_FALLBACK = 1800  # EMME 표에 그 (도로등급,차로수) 조합이 없을 때만 씀

RING_PREFIXES = ["A_RING", "B_RING"]
PHASE_CODE_RE = re.compile(r"^([A-Z])(\d{3})(\d{3})?$")

# 위경도 -> 미터 근사 변환(대전 위도 36.35도 기준 1도당 거리)
KX = 111320 * math.cos(math.radians(36.35))
KY = 110540
LANE_MATCH_RADIUS_M = 40
CELL_M = 100.0


def build_lane_index():
    """표준노드링크(daejeon_link.geojson)의 LANES를 현시 방위각으로 찾기 위한
    그리드 인덱스. 25m 이하로 잘게 쪼개서 그리드 버킷(100m) 3x3 조회로 가까운
    세그먼트만 추려낸 뒤 방향(코사인)까지 맞는 것 중 최대 차로수를 쓴다."""
    data = json.load(open(NODELINK_PATH, encoding="utf-8"))
    sa, sb, lanes, road_rank = [], [], [], []
    for f in data["features"]:
        geom = f["geometry"]
        coords = geom["coordinates"] if geom["type"] == "LineString" else [c for part in geom["coordinates"] for c in part]
        pts = [(c[0] * KX, c[1] * KY) for c in coords]
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            seglen = math.hypot(x1 - x0, y1 - y0)
            n = max(1, math.ceil(seglen / 25))
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                sa.append((x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0))
                sb.append((x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1))
                lanes.append(f["properties"]["LANES"])
                road_rank.append(f["properties"]["ROAD_RANK"])
    sa = np.array(sa)
    sb = np.array(sb)
    lanes = np.array(lanes)
    road_rank = np.array(road_rank)
    ab = sb - sa
    ab_norm = ab / np.maximum(np.hypot(*ab.T), 1e-9)[:, None]
    mid = (sa + sb) / 2
    buckets = defaultdict(list)
    for i, (cx, cy) in enumerate(np.floor(mid / CELL_M).astype(int)):
        buckets[(cx, cy)].append(i)
    return sa, ab, ab_norm, lanes, road_rank, buckets


def lanes_at_bearing(lng, lat, bearing_deg, link_index):
    """그 방위각으로 정렬된 세그먼트 중 차로수가 가장 큰 것의 (차로수, 도로등급)를
    반환 - 둘 다 같은 세그먼트에서 나와야 EMME 용량표 조회가 맞음."""
    sa, ab, ab_norm, lanes, road_rank, buckets = link_index
    p = np.array([lng * KX, lat * KY])
    cx, cy = int(p[0] // CELL_M), int(p[1] // CELL_M)
    idx = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            idx += buckets.get((cx + dx, cy + dy), [])
    if not idx:
        return None, None
    idx = np.array(idx)
    dv = np.array([math.sin(math.radians(bearing_deg)), math.cos(math.radians(bearing_deg))])
    sa_c, ab_c, abn_c, lanes_c, rank_c = sa[idx], ab[idx], ab_norm[idx], lanes[idx], road_rank[idx]
    t = np.clip(((p - sa_c) * ab_c).sum(1) / np.maximum((ab_c * ab_c).sum(1), 1e-9), 0, 1)
    q = sa_c + ab_c * t[:, None]
    dist = np.hypot(*(q - p).T)
    aligned = (dist < LANE_MATCH_RADIUS_M) & (np.abs(abn_c @ dv) > 0.85)
    if not aligned.any():
        return None, None
    best = np.argmax(np.where(aligned, lanes_c, -1))
    return int(lanes_c[best]), str(rank_c[best])


def capacity_for(lanes, road_rank, capacity_table):
    if lanes is None:
        return None
    if road_rank is not None:
        entry = capacity_table.get(f"{road_rank}_{lanes}")
        if entry:
            return entry["capacityVehPerHour"]
    return lanes * SATURATION_FLOW_PER_LANE_FALLBACK


def decode_phase_code(code):
    if not isinstance(code, str) or not code:
        return None
    m = PHASE_CODE_RE.match(code)
    if not m:
        return {"type": "unknown", "bearings": [], "raw": code}
    letter, b1, b2 = m.groups()
    kind = {"S": "through", "L": "left", "P": "ped"}.get(letter, "unknown")
    bearings = [int(b1)] + ([int(b2)] if b2 else [])
    return {"type": kind, "bearings": bearings}


def main():
    cross_info = pd.read_excel(os.path.join(RAW_DIR, "L30_crossInfo.xlsx"))
    cross_detail = pd.read_excel(os.path.join(RAW_DIR, "L30_crossDetailInfo.xlsx"))
    weekday_plan = pd.read_csv(os.path.join(RAW_DIR, "L30_weekday_plan.csv"))
    operation_plan = pd.read_csv(os.path.join(RAW_DIR, "L30_operation_plan.csv"))

    print(f"crossInfo {len(cross_info)}개, crossDetailInfo {len(cross_detail)}개, "
          f"weekday_plan {len(weekday_plan)}행, operation_plan {len(operation_plan)}행")

    # 교차로별 현시 의미(링별 8슬롯) - 교차로마다 고정(계획/시간과 무관)
    detail_by_int = cross_detail.set_index("INT_NO")
    ring_meaning = {}
    for int_no, row in detail_by_int.iterrows():
        meaning = {}
        for prefix in RING_PREFIXES:
            ring_key = "ringA" if prefix == "A_RING" else "ringB"
            meaning[ring_key] = [decode_phase_code(row.get(f"{prefix}_{i}_PHASE_CONF_CD")) for i in range(1, 9)]
        ring_meaning[int(int_no)] = meaning

    # 요일별 계획번호 - 교차로×요일(1~7) 그대로, 평균/대표값 없음
    weekday_by_int = {}
    for row in weekday_plan.itertuples(index=False):
        weekday_by_int.setdefault(int(row.INT_NO), {})[int(row.PLAN_DY)] = int(row.INT_PLAN_NO)

    # 계획별 시간대(TOD) 구간 - 교차로×계획번호별로 전부, 시간순 정렬
    before = len(operation_plan)
    operation_plan = operation_plan.dropna(subset=["OPER_PLAN_HH", "OPER_PLAN_MI", "INT_OPER_CYCLE_VAL"])
    # 16슬롯 고정배열이라 실제 안 쓰는 뒷부분은 시/분/주기가 전부 0으로 채워진
    # 더미 행으로 남아있음(NaN이 아니라서 위 dropna로는 안 걸러짐) - 주기 0은
    # 실제 운영주기일 수 없으니 그대로 버린다.
    operation_plan = operation_plan[operation_plan["INT_OPER_CYCLE_VAL"] > 0]
    print(f"operation_plan 중 비어있거나(NaN) 더미(주기 0)인 {before - len(operation_plan)}행 제외")
    op_groups = operation_plan.groupby(["INT_NO", "INT_PLAN_NO"])
    plans_by_int = {}
    for (int_no, plan_no), g in op_groups:
        periods = []
        for row in g.sort_values(["OPER_PLAN_HH", "OPER_PLAN_MI", "INT_PLAN_IDX_NO"]).itertuples(index=False):
            def val(prefix, i):
                v = getattr(row, f"{prefix}_RING_{i}_PHASE_VAL")
                return 0 if pd.isna(v) else int(v)

            ring_a = [val("A", i) for i in range(1, 9)]
            ring_b = [val("B", i) for i in range(1, 9)]
            periods.append({
                "startMin": int(row.OPER_PLAN_HH) * 60 + int(row.OPER_PLAN_MI),
                "cycleSec": int(row.INT_OPER_CYCLE_VAL),
                "offsetSec": int(row.INT_OPER_OFFSET_VAL),
                "ringA": ring_a,
                "ringB": ring_b,
            })
        plans_by_int.setdefault(int(int_no), {})[int(plan_no)] = periods

    print("표준노드링크 차로수 인덱스 구축 중...")
    link_index = build_lane_index()
    capacity_table = json.load(open(CAPACITY_LOOKUP_PATH, encoding="utf-8"))["table"]

    def attach_lanes(meaning, lng, lat):
        out = {}
        for ring_key, phases in meaning.items():
            new_phases = []
            for ph in phases:
                if ph is None:
                    new_phases.append(None)
                    continue
                ph2 = dict(ph)
                matches = [lanes_at_bearing(lng, lat, b, link_index) for b in ph["bearings"]]
                ph2["lanes"] = [m[0] for m in matches]
                ph2["capacityVehPerHour"] = [capacity_for(m[0], m[1], capacity_table) for m in matches]
                new_phases.append(ph2)
            out[ring_key] = new_phases
        return out

    features = []
    skipped_no_plan = 0
    matched_bearings = 0
    total_bearings = 0
    for row in cross_info.itertuples(index=False):
        int_no = int(row.INT_NO)
        lng = row.X_COORD / 1e7
        lat = row.Y_COORD / 1e7
        weekday_map = weekday_by_int.get(int_no)
        plans = plans_by_int.get(int_no)
        meaning = ring_meaning.get(int_no)
        if not weekday_map or not plans or not meaning:
            skipped_no_plan += 1
            continue
        meaning = attach_lanes(meaning, lng, lat)
        for phases in meaning.values():
            for ph in phases:
                if ph is None:
                    continue
                total_bearings += len(ph["lanes"])
                matched_bearings += sum(1 for v in ph["lanes"] if v is not None)
        features.append({
            "intNo": int_no,
            "name": row.INT_NM,
            "lng": round(lng, 6),
            "lat": round(lat, 6),
            "weekdayPlan": weekday_map,
            "plans": plans,
            "ringMeaning": meaning,
        })

    print(f"운영계획·현시정보 모두 갖춘 교차로: {len(features)}개 (빠짐: {skipped_no_plan}개 - 계획/현시정보 없음)")
    print(f"현시 방위각 중 차로수 매칭됨: {matched_bearings}/{total_bearings}개 "
          f"({matched_bearings / max(total_bearings, 1) * 100:.1f}%)")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "generatedAt": pd.Timestamp.now().isoformat(),
            "source": "UTIC 신호 개방 데이터(tsihub.utic.go.kr) 대전(L30) - crossInfo+crossDetailInfo+"
                       "weekday_plan+operation_plan 전체 결합, 평균/대표값 없이 원본 그대로",
            "note": "PLAN_DY 1=월~7=일. ringA/ringB 각 8슬롯(듀얼링 구조) - 같은 시각에 두 링에서 "
                    "하나씩 동시에 진행. 요일별 각기 다른 계획(INT_PLAN_NO)을 쓸 수 있고, 계획마다 "
                    "시간대별(TOD) 주기·옵셋·슬롯별 초록시간이 다름. signal_map.csv(스텝 단위 더 "
                    "세부 데이터)는 weekday_plan과 안전하게 매칭할 공식 키를 못 찾아서 이번엔 제외함. "
                    "ringMeaning의 각 현시 lanes: 방위각과 같은 순서로, 표준노드링크(국가교통정보센터, "
                    "daejeon_link.geojson) LANES를 40m 반경 방향매칭으로 붙임(매칭 안 되면 null). "
                    "capacityVehPerHour: 그 매칭된 링크의 (도로등급,차로수)로 KTDB EMME 네트워크 "
                    "공식 용량표(build_emme_capacity_lookup.py)를 조회한 값(veh/h) - 표에 없는 "
                    "조합만 차로당 1800대/시 가정으로 대체. 신호 현시 용량(대/시) = "
                    "capacityVehPerHour × (그 현시 초록시간/주기).",
            "features": features,
        }, f, ensure_ascii=False)
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
