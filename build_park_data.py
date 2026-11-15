# 대전 5개 구(동구/중구/서구/유성구/대덕구) 도시공원 현황 - 각 구청 공공데이터
# (전국도시공원정보표준데이터 양식)를 사용자가 구별로 받아 CSV로 전달.
# 폴리곤(공원 경계) 없이 점 좌표 + 면적만 있는데, 허브 후보지 스코어링엔
# "가장 가까운 공원까지 거리"/"반경 내 공원 면적 합" 정도만 쓰므로 점으로 충분
# (기존 welfare/hospital 레이어도 전부 Point).
import csv
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(ROOT, "raw_ktdb_2025/13_도시공원_5개구_원본")
OUTPUT_PATH = os.path.join(ROOT, "public/data/park/daejeon_parks.geojson")

FACILITY_COLS = [
    "공원보유시설(운동시설)", "공원보유시설(유희시설)", "공원보유시설(편익시설)",
    "공원보유시설(교양시설)", "공원보유시설(기타시설)",
]
DISTRICT_FILES = {
    "동구": "dong.csv", "중구": "jung.csv", "서구": "seo.csv",
    "유성구": "yuseong.csv", "대덕구": "daedeok.csv",
}


def split_facilities(row):
    out = []
    for col in FACILITY_COLS:
        v = (row.get(col) or "").strip()
        if v:
            out.extend(p.strip() for p in v.split("+") if p.strip())
    return out


def main():
    features = []
    skipped = 0
    for district, fname in DISTRICT_FILES.items():
        with open(os.path.join(RAW_DIR, fname), encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if not row.get("위도") or not row.get("경도"):
                    skipped += 1
                    continue
                lat, lng = float(row["위도"]), float(row["경도"])
                features.append({
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [lng, lat]},
                    "properties": {
                        "name": row["공원명"],
                        "district": district,
                        "parkType": row["공원구분"],
                        "areaM2": round(float(row["공원면적"])) if row.get("공원면적") else None,
                        "address": row.get("소재지도로명주소") or row.get("소재지지번주소"),
                        "facilities": split_facilities(row),
                        "designatedDate": row.get("지정고시일") or None,
                        "manageOrg": row.get("관리기관명"),
                    },
                })
                if row.get("위도") and row.get("경도") and (lat == 0 or lng == 0):
                    skipped += 1

    geojson = {
        "type": "FeatureCollection",
        "source": "대전 5개 구청 도시공원 현황(전국도시공원정보표준데이터, data.go.kr) - 구별 개별 다운로드",
        "note": "폴리곤 경계 없이 점 좌표+면적만 제공됨 - 허브 스코어링(최근접 거리/반경 내 면적합)엔 점으로 충분",
        "features": features,
    }
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(geojson, f, ensure_ascii=False)

    by_district = {}
    for f in features:
        by_district[f["properties"]["district"]] = by_district.get(f["properties"]["district"], 0) + 1
    print(f"공원 {len(features)}개 저장 (빈 좌표 제외 {skipped}개): {by_district}")
    print(f"저장: {OUTPUT_PATH}")
    assert len(features) > 400, "5개 구 공원 수가 너무 적음 - CSV 누락 의심"


if __name__ == "__main__":
    main()
