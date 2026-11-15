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
import json
import os
import re
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(ROOT, "public/data/traffic/raw/signal")
OUTPUT_PATH = os.path.join(ROOT, "public/data/traffic/signal_phase_timing.json")

RING_PREFIXES = ["A_RING", "B_RING"]
PHASE_CODE_RE = re.compile(r"^([A-Z])(\d{3})(\d{3})?$")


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

    features = []
    skipped_no_plan = 0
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

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "generatedAt": pd.Timestamp.now().isoformat(),
            "source": "UTIC 신호 개방 데이터(tsihub.utic.go.kr) 대전(L30) - crossInfo+crossDetailInfo+"
                       "weekday_plan+operation_plan 전체 결합, 평균/대표값 없이 원본 그대로",
            "note": "PLAN_DY 1=월~7=일. ringA/ringB 각 8슬롯(듀얼링 구조) - 같은 시각에 두 링에서 "
                    "하나씩 동시에 진행. 요일별 각기 다른 계획(INT_PLAN_NO)을 쓸 수 있고, 계획마다 "
                    "시간대별(TOD) 주기·옵셋·슬롯별 초록시간이 다름. signal_map.csv(스텝 단위 더 "
                    "세부 데이터)는 weekday_plan과 안전하게 매칭할 공식 키를 못 찾아서 이번엔 제외함.",
            "features": features,
        }, f, ensure_ascii=False)
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
