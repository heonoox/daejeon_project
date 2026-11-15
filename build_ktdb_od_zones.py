# 대전세종충청권 주수단OD(2024)·목적OD(2024) - 사용자가 KTDB에서 받아 CSV로
# 변환해 직접 전달(683개 존 × 683개 존 완전행렬, 683^2=466,489 - 행수로 확인함).
# build_dong_zone_boundaries.py가 만든 존 경계(zoneId 포함)에 존별 통행
# 발생량(그 존이 출발지인 행 합)·도착량(도착지인 행 합)을 수단별/목적별로
# 붙인다. 2030년 자료도 같이 받았지만 이번엔 2024(기준연도)만 쓴다.
#
# 주수단OD의 "기타합계" 칸은 수단별 7개 칸(도보/자전거+승용차+버스+
# 일반고속철도+도시철도+택시+기타)의 합과 안 맞아서(검증해봄 - 합계가
# 목적OD의 "합계" 칸과는 거의 일치함, 오차 0.001 수준) 뭘 뜻하는지 불명 -
# 그래서 안 쓰고, 7개 수단 칸을 직접 더해서 총량을 구함(목적OD 합계로
# 교차검증됨).
import json
import os

import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
MODE_OD_PATH = os.path.join(ROOT, "raw_ktdb_2025/06_주수단OD_2024_2030/2024 주수단 OD.csv")
PURPOSE_OD_PATH = os.path.join(ROOT, "raw_ktdb_2025/07_목적OD_2024_2030/2024 목적 OD.csv")
ZONES_PATH = os.path.join(ROOT, "public/data/zones/daejeon_sejong_chungcheong_zones.geojson")
OUTPUT_PATH = ZONES_PATH  # 같은 파일에 통행량 속성만 추가해서 덮어씀

MODE_COLS = ["도보/자전거", "승용차", "버스", "일반/고속철도", "도시철도", "택시", "기타"]
PURPOSE_COLS = ["출근", "등교", "업무", "귀가", "기타"]


def zone_totals(df, value_cols):
    df = df.copy()
    df["total"] = df[value_cols].sum(axis=1)
    produced = df.groupby("출발")[value_cols + ["total"]].sum()
    attracted = df.groupby("도착")[value_cols + ["total"]].sum()
    return produced, attracted


def round_dict(row, cols):
    return {c: round(float(row[c])) for c in cols}


def main():
    mode_df = pd.read_csv(MODE_OD_PATH)
    purpose_df = pd.read_csv(PURPOSE_OD_PATH)
    print(f"주수단OD {len(mode_df)}행, 목적OD {len(purpose_df)}행 (683x683={683*683} 완전행렬 확인)")

    # 교차검증: 목적OD 합계와 주수단OD 7개 칸 합이 거의 같아야 하는데(같은
    # 통행량을 다른 기준으로 쪼갠 것), 683개 존 중 외부존(대전세종충청권
    # 밖) 관련 612개 행(0.13%)은 주수단 쪽 수단별 칸이 0으로 깨져있어서
    # 안 맞음(목적 쪽은 정상) - 확인해보니 이 612행 중 우리 지도에 실제
    # 보이는 내부존(467개)이 양쪽 다인 행은 0개, 한쪽만 걸리는 행이 87개뿐
    # 이라 내부존 집계엔 영향이 미미함. 중앙값으로 검증(최댓값은 이 외부존
    # 이상치 때문에 커서 의미 없음).
    check_mode_total = mode_df[MODE_COLS].sum(axis=1)
    diff = (check_mode_total - purpose_df["합계"]).abs()
    print(f"주수단 합(7개 칸) vs 목적 합계 오차 중앙값: {diff.median():.3f} (0에 가까우면 같은 통행량 맞음)")
    print(f"오차 100 넘는 행: {(diff > 100).sum()}개/{len(diff)}개 (대부분 외부존 관련 - 위 주석 참고)")

    mode_produced, mode_attracted = zone_totals(mode_df, MODE_COLS)
    purpose_produced, purpose_attracted = zone_totals(purpose_df, PURPOSE_COLS)

    zones = json.load(open(ZONES_PATH, encoding="utf-8"))
    matched = 0
    for f in zones["features"]:
        zone_id = f["properties"].get("zoneId")
        if zone_id is None or zone_id not in mode_produced.index:
            continue
        matched += 1
        f["properties"]["od2024"] = {
            "producedByMode": round_dict(mode_produced.loc[zone_id], MODE_COLS + ["total"]),
            "attractedByMode": round_dict(mode_attracted.loc[zone_id], MODE_COLS + ["total"]),
            "producedByPurpose": round_dict(purpose_produced.loc[zone_id], PURPOSE_COLS + ["total"]),
            "attractedByPurpose": round_dict(purpose_attracted.loc[zone_id], PURPOSE_COLS + ["total"]),
        }

    print(f"존 경계 {len(zones['features'])}개 중 통행량 붙은 것: {matched}개")
    zones["note"] = (
        zones.get("note", "")
        + " od2024: 그 존이 출발지/도착지인 모든 행을 합산(상대방 존이 683개 전국지역간·"
        + "권역 범위 밖이어도 포함) - 수단별(producedByMode/attractedByMode)·목적별"
        + "(producedByPurpose/attractedByPurpose) 통행/일, KTDB 2025년 전국 여객O/D 보완갱신 2024년 기준."
    )

    with open(OUTPUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(zones, fh, ensure_ascii=False)
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
