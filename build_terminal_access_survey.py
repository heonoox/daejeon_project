# KTDB(국가교통DB) 2021년 여객교통시설물 이용실태조사(전국 터미널·철도역·공항
# 개인 통행기록, 사용자가 직접 전달)에서 대전의 기존 환승센터(계획) 5곳과
# 확실히 매칭되는 지점만 뽑아, 그 지점에 "접근할 때"/"떠날 때" 실제로 어떤
# 교통수단을 썼는지 집계한다. 이름이 모호한 지점(대전청사 버스정류장 등,
# 우리 환승센터 목록에 없는 곳)은 추측해서 매칭하지 않고 버린다.
import json
import os

import openpyxl

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW_PATH = os.path.join(ROOT, "public/data/traffic/raw/facility_survey_2021/21년 여객교통시설물 이용실태조사.xlsx")
OUTPUT_PATH = os.path.join(ROOT, "public/data/transit/terminal_access_survey.json")

MODE_LABELS = {
    1: "도보", 2: "승용차", 3: "승용차", 4: "버스", 5: "버스", 6: "버스", 7: "버스",
    8: "지하철/철도", 9: "지하철/철도", 10: "지하철/철도", 11: "택시", 12: "기타",
    13: "기타", 14: "기타", 15: "기타", 16: "기타", 17: "기타", 18: "기타",
}

# 우리 환승센터(계획) 레이어(build_transfer_centers.cjs)의 이름과, 이 설문의
# 출발터미널명/도착터미널명에 나오는 표기(구관/정류소 등 세부 명칭 포함)를
# 매칭. 애매한 지점(대전청사 버스정류장 등 우리 목록에 없는 곳)은 제외.
CENTER_ALIASES = {
    "대전역": ["대전역", "대전"],
    "대전복합터미널": ["대전복합터미널", "대전고속버스터미널"],
    "유성복합터미널": ["유성복합터미널", "유성시외버스터미널", "유성고속버스터미널", "유성시외버스정류소"],
    "서대전역": ["서대전역", "서대전"],
    "신탄진역": ["신탄진역", "신탄진"],
}


def match_center(name):
    name = (name or "").strip()
    for center, aliases in CENTER_ALIASES.items():
        if name in aliases:
            return center
    return None


# "주 교통수단"(col 30/62)은 모드 코드가 아니라 "몇 단계(1~4leg) 이동했는지"
# 개수였다(실제 모드는 첫번째~네번째 칸에 각각 들어있음) - 실측값으로 바로
# 확인함(예: 첫번째=도보,두번째=지하철인데 "주교통수단"=2로 찍힘). 그래서
# 도보로 시작해도 그 다음 비(非)도보 구간이 있으면 그걸 "대표 수단"으로 쓰고,
# 전부 도보뿐이면 도보로 본다.
def primary_mode(legs):
    non_walk = [m for m in legs if m and m != 1]
    if non_walk:
        return non_walk[-1]
    return 1 if any(legs) else None


def main():
    wb = openpyxl.load_workbook(RAW_PATH, data_only=True, read_only=True)
    stats = {c: {"arriving": {}, "leaving": {}, "n": 0} for c in CENTER_ALIASES}

    for sheet in ["시외고속버스", "철도"]:
        ws = wb[sheet]
        rows = ws.iter_rows(min_row=3, values_only=True)
        for row in rows:
            if row[0] is None:
                continue
            dep_terminal, arr_terminal = row[1], row[44]
            approach_mode = primary_mode(row[22:26])
            depart_mode = primary_mode(row[54:58])

            center = match_center(dep_terminal)
            if center and approach_mode in MODE_LABELS:
                label = MODE_LABELS[approach_mode]
                stats[center]["arriving"][label] = stats[center]["arriving"].get(label, 0) + 1
                stats[center]["n"] += 1

            center2 = match_center(arr_terminal)
            if center2 and depart_mode in MODE_LABELS:
                label = MODE_LABELS[depart_mode]
                stats[center2]["leaving"][label] = stats[center2]["leaving"].get(label, 0) + 1

    def to_pct(counts):
        total = sum(counts.values())
        if not total:
            return None
        return {k: round(v / total * 100) for k, v in sorted(counts.items(), key=lambda kv: -kv[1])}

    result = {}
    for center, s in stats.items():
        arriving_pct = to_pct(s["arriving"])
        leaving_pct = to_pct(s["leaving"])
        if arriving_pct is None and leaving_pct is None:
            print(f"{center}: 매칭된 표본 없음 - 제외")
            continue
        result[center] = {
            "arrivingAccessModePct": arriving_pct,
            "arrivingSampleN": sum(s["arriving"].values()),
            "leavingAccessModePct": leaving_pct,
            "leavingSampleN": sum(s["leaving"].values()),
        }
        print(f"{center}: 접근 {sum(s['arriving'].values())}건 {arriving_pct}, 이탈 {sum(s['leaving'].values())}건 {leaving_pct}")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "source": "KTDB 2021년 여객교통시설물 이용실태조사(전국, 시외고속버스+철도) - 사용자 제공, "
                      "대전 환승센터(계획) 5곳과 확실히 매칭되는 지점만 집계",
            "note": "arrivingAccessModePct: 그 터미널/역에 '접근할 때' 쓴 교통수단 비율(%). "
                    "leavingAccessModePct: 그 터미널/역에서 내려서 최종목적지까지 '이동할 때' 쓴 "
                    "교통수단 비율(%). 표본이 적은 지점(특히 신탄진역 등)은 수십 건 수준이라 "
                    "통계적으로 약함 - 참고용.",
            "centers": result,
        }, f, ensure_ascii=False, indent=1)
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
