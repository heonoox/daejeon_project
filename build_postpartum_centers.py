# 지방행정인허가데이터개방시스템(LOCALDATA) "산후조리업" 인허가 현황 -
# 사용자가 대전만 걸러서 전달(31개, 그중 영업중 7개 - 나머지 24개는
# 폐업이라 "현재 상태" 지도엔 영업중만 남김). 좌표정보(X,Y)는 EPSG:5174
# (한국1985/중부원점 수정 - C_UQ155/표준노드링크 때도 확인한 좌표계).
import csv
import json
import os

from pyproj import Transformer

ROOT = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(ROOT, "raw_localdata_2026/01_산후조리원_대전/산후조리원_대전.csv")
OUTPUT_PATH = os.path.join(ROOT, "public/data/facilities/daejeon_postpartum_centers.geojson")


def main():
    transformer = Transformer.from_crs("EPSG:5174", "EPSG:4326", always_xy=True)
    features = []
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["영업상태명"] != "영업/정상":
                continue
            x, y = float(row["좌표정보(X)"]), float(row["좌표정보(Y)"])
            lng, lat = transformer.transform(x, y)
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {
                    "name": row["사업장명"],
                    "address": row["도로명주소"] or row["지번주소"],
                    "phone": row["전화번호"] or None,
                    "capacityInfants": int(row["영유아정원수"]) if row["영유아정원수"] else None,
                    "capacityMothers": int(row["임산부정원수"]) if row["임산부정원수"] else None,
                },
            })

    geojson = {
        "type": "FeatureCollection",
        "source": "지방행정인허가데이터개방시스템(LOCALDATA) 산후조리업 현황 - 영업중인 곳만",
        "features": features,
    }
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(geojson, f, ensure_ascii=False)
    print(f"산후조리원(영업중) {len(features)}개 저장: {OUTPUT_PATH}")
    assert len(features) == 7, f"예상(7)과 다름: {len(features)}개"


if __name__ == "__main__":
    main()
