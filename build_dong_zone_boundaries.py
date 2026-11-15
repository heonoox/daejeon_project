# KTDB OD 파일의 존ID(숫자, 1~683)는 좌표가 없어서 그 자체로는 지도에 못
# 올림. KTDB 네트워크 패키지에 같이 온 "대전세종충청권 존체계(2024).xlsx"가
# 존ID<->행정동 이름 대응표라서, 그걸 admdongkor(통계청 행정동 경계 가공본,
# 공공누리1유형, ver20241001 - 대전82/세종24/충북153/충남208로 KTDB 내부존
# 개수와 정확히 일치해서 이 버전을 고름)의 행정동 폴리곤과 이름으로 합친다.
import json
import os

import openpyxl

ROOT = os.path.dirname(os.path.abspath(__file__))
ZONE_TABLE_PATH = os.path.join(
    ROOT,
    "raw_ktdb_2025/03_네트워크_도로철도통합_2024-2035/"
    "2025-TRNT-AG-04 (도로철도통합)대전세종충청권 네트워크(2024-2035)/"
    "03. 부가자료/03. 대전세종충청권 존체계(2024).xlsx",
)
BOUNDARY_PATH = os.path.join(
    ROOT, "raw_ktdb_2025/05_행정동경계_admdongkor_ver20241001/daejeon_sejong_chungbuk_chungnam_dong.geojson"
)
OUTPUT_PATH = os.path.join(ROOT, "public/data/zones/daejeon_sejong_chungcheong_zones.geojson")


def zone_key(sido, sgg, dong):
    # admdongkor는 "청주시상당구"처럼 띄어쓰기 없이 붙여 쓰고, KTDB 표는
    # "청주시 상당구"처럼 띄어씀 - 공백 제거해서 맞춤. 세종은 KTDB가 시군구
    # 칸에 시도명을 그대로 반복 적어놨는데 admdongkor는 "세종시"라고 써서
    # 아예 다른 문자열이라, 세종만 시군구 없이 동 이름만으로 매칭. 합동(예:
    # "성내동+충인동") 이름도 KTDB는 마침표("성내.충인동"), admdongkor는
    # 가운뎃점("성내·충인동")을 써서 둘 다 제거하고 비교.
    dong = (dong or "").replace(".", "").replace("·", "").replace("제", "")
    if sido == "세종특별자치시":
        return (sido, dong)
    return (sido, (sgg or "").replace(" ", ""), dong)


def load_zone_table():
    wb = openpyxl.load_workbook(ZONE_TABLE_PATH, data_only=True)
    ws = wb["Sheet1"]
    rows = ws.iter_rows(min_row=3, values_only=True)
    by_name = {}
    for row in rows:
        if row[1] is None:
            continue
        _, sido, sgg, dong, zone_id, sgg_zone_id, is_internal = row
        by_name[zone_key(sido, sgg, dong)] = {
            "zoneId": zone_id,
            "sggZoneId": sgg_zone_id,
            "internal": is_internal == 1,
        }
    return by_name


def main():
    zone_by_name = load_zone_table()
    boundaries = json.load(open(BOUNDARY_PATH, encoding="utf-8"))

    matched = 0
    for f in boundaries["features"]:
        p = f["properties"]
        key = zone_key(p["sidonm"], p["sggnm"], p["adm_nm"].split()[-1])
        zone = zone_by_name.get(key)
        if zone:
            matched += 1
        f["properties"] = {
            "sido": p["sidonm"],
            "sgg": p["sggnm"],
            "dong": p["adm_nm"],
            "admCd": p["adm_cd2"],
            **(zone or {}),
        }

    print(f"행정동 {len(boundaries['features'])}개 중 KTDB 존ID 매칭: {matched}개")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "type": "FeatureCollection",
            "name": "daejeon_sejong_chungcheong_zones",
            "source": "행정동 경계: admdongkor(통계청 통계지리정보서비스 가공, 공공누리1유형) ver20241001. "
                      "존ID: KTDB 2025년 전국 여객O/D 보완갱신 대전세종충청권 존체계(2024, 사용자 제공)",
            "note": "zoneId(=권역 존체계_읍면동)가 KTDB 접근수단OD/주수단OD/목적OD 파일의 "
                    "출발존/도착존 번호와 같은 값 - 이 폴리곤에 OD 수치를 바로 join 가능. "
                    "internal=false면 외부존(경계 밖 지역, 이 폴리곤엔 없음 - zoneId 없음).",
            "features": boundaries["features"],
        }, f, ensure_ascii=False)
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
