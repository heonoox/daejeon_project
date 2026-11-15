# 디지털트윈국토(브이월드) "도시계획시설 현황도"(C_UQ155) - 전국 데이터라
# SIGNGU_SE='30000'(대전광역시)으로 걸러씀. 좌표계 EPSG:5174.
#
# 기존 daejeon_schools.geojson/daejeon_government_offices.geojson은 OSM에서
# 뽑은 추정치였는데(build_facility_data.cjs), 이 공식 데이터로 교체한다.
# 단점: 이 레이어는 "도시계획시설" 용도지역 표시라서 개별 시설 이름이 없고
# 유형(DGM_NM)만 있음 - 예: "오정동 435-7의 저 폴리곤은 초등학교 용도"는
# 알아도 그게 "어느 초등학교"인지는 안 알려줌. 허브 스코어링(반경 내
# 학교/관공서 개수)엔 이름이 필요 없어서 문제없음.
#
# 유형 분류는 이름(DGM_NM) 문자열 대신 중분류 코드(MLSFC_CL)로 함 - 이름에
# "기타 공공청사시설" vs "기타공공청사시설"처럼 띄어쓰기가 들쭉날쭉해서
# (KTDB 존체계 매칭 때 같은 문제를 겪음) 코드 기준이 안전함. MLSFC_CL이
# 비어있는 행은 DGM_NM으로 보완.
import json
import os

import shapefile
from pyproj import Transformer

ROOT = os.path.dirname(os.path.abspath(__file__))
SHP_PATH = os.path.join(ROOT, "raw_vworld_2025/01_공공시설현황도_전국_UQ155/C_UQ155")
OUTPUT_DIR = os.path.join(ROOT, "public/data/facilities")
DAEJEON_SIGNGU = "30000"

SCHOOL_CODES = {"UQV310", "UQV320", "UQV330", "UQV340", "UQV350", "UQV360", "UQV370", "UQV390"}
GOV_CODES = {"UQV210", "UQV290"}


def classify(mlsfc, dgm_nm):
    if mlsfc in SCHOOL_CODES or (not mlsfc and dgm_nm == "학교"):
        return "school"
    if mlsfc in GOV_CODES or (not mlsfc and dgm_nm == "공공청사"):
        return "gov"
    return None


def centroid(points):
    sx = sum(p[0] for p in points)
    sy = sum(p[1] for p in points)
    return sx / len(points), sy / len(points)


def main():
    transformer = Transformer.from_crs("EPSG:5174", "EPSG:4326", always_xy=True)
    sf = shapefile.Reader(SHP_PATH)

    schools, govs = [], []
    for shp, rec in zip(sf.iterShapes(), sf.iterRecords()):
        if rec["SIGNGU_SE"] != DAEJEON_SIGNGU:
            continue
        dgm_nm = (rec["DGM_NM"] or "").strip()
        kind = classify(rec["MLSFC_CL"], dgm_nm)
        if kind is None:
            continue
        x, y = centroid(shp.points)
        lng, lat = transformer.transform(x, y)
        feature = {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lng, lat]},
            "properties": {
                "name": dgm_nm,
                "facilityType": dgm_nm,
                "areaM2": round(rec["DGM_AR"]) if rec["DGM_AR"] else None,
            },
        }
        (schools if kind == "school" else govs).append(feature)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for fname, features, label in [
        ("daejeon_schools.geojson", schools, "학교(공식)"),
        ("daejeon_government_offices.geojson", govs, "관공서(공식)"),
    ]:
        geojson = {
            "type": "FeatureCollection",
            "source": "디지털트윈국토(브이월드) 도시계획시설 현황도(C_UQ155, 전국) - 대전(SIGNGU_SE=30000)만 추출",
            "note": "용도지역 폴리곤 중심점 - 개별 시설 이름 없음(유형만 있음)",
            "features": features,
        }
        with open(os.path.join(OUTPUT_DIR, fname), "w", encoding="utf-8") as f:
            json.dump(geojson, f, ensure_ascii=False)
        print(f"{label}: {len(features)}개 저장 -> {fname}")

    assert len(schools) > 300 and len(govs) > 50, "건수가 비정상적으로 적음 - 필터 확인 필요"


if __name__ == "__main__":
    main()
