# 소상공인시장진흥공단 "주요상권" 현황(공공데이터포털, 전국 1,227개, 2024-01-01
# 기준) - 전국 데이터라 대전(37개)만 걸러씀. 좌표(lng,lat) 수백 개짜리
# 폴리곤 링이 이미 첫점=끝점으로 닫혀있어서 그대로 GeoJSON Polygon으로 씀.
#
# 37개 중 11개는 상권이 한 덩어리가 아니라 여러 블록으로 나뉜 멀티폴리곤 -
# 좌표 문자열 안에 ")|("로 링을 구분해놔서(예: "...76)|(127.33..."), 그걸로
# 쪼개면 각 링이 나옴(링 자체에 여는/닫는 괄호가 따로 더 안 붙어있음 -
# ")|("가 구분자 역할 전부 함). 구멍(hole)은 없다고 가정 - 전부 별개
# 블록이라 MultiPolygon으로 처리.
import csv
import json
import os

csv.field_size_limit(10_000_000)  # 좌표 수천 개짜리 필드가 기본 한도(131072)를 넘음

ROOT = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(ROOT, "raw_semas_2024/01_주요상권_전국/주요상권현황_20240101.csv")
OUTPUT_PATH = os.path.join(ROOT, "public/data/commerce/daejeon_commercial_districts.geojson")


def parse_rings(coord_str):
    rings = []
    for segment in coord_str.split(")|("):
        ring = [[float(x), float(y)] for x, y in (pair.split(",") for pair in segment.split("|"))]
        rings.append(ring)
    return rings


def main():
    features = []
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["시도명"] != "대전광역시":
                continue
            rings = parse_rings(row["상권좌표"])
            geometry = (
                {"type": "Polygon", "coordinates": [rings[0]]}
                if len(rings) == 1
                else {"type": "MultiPolygon", "coordinates": [[r] for r in rings]}
            )
            features.append({
                "type": "Feature",
                "geometry": geometry,
                "properties": {
                    "name": row["상권명"].strip(),
                    "district": row["시군구명"],
                    "type": row["유형구분"].strip(),
                },
            })

    geojson = {
        "type": "FeatureCollection",
        "source": "소상공인시장진흥공단 주요상권 현황(공공데이터포털, 전국, 2024-01-01 기준) - 대전만 추출",
        "features": features,
    }
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(geojson, f, ensure_ascii=False)

    by_district = {}
    for f in features:
        by_district[f["properties"]["district"]] = by_district.get(f["properties"]["district"], 0) + 1
    print(f"대전 주요상권 {len(features)}개 저장: {by_district}")
    print(f"저장: {OUTPUT_PATH}")
    assert len(features) == 37, f"예상(37)과 다름: {len(features)}개"


if __name__ == "__main__":
    main()
