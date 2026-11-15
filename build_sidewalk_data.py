# 국토지리정보원 연속수치지형도 "인도"(N3L_A0033320) - 전국 데이터라 사용자가
# QGIS로 대전 bbox(위도 36.1~36.6, 경도 127.1~127.7)만 잘라서 GeoJSON으로
# 내보냄(raw_vworld_2025/02_인도_대전bbox_연속수치지형도/). bbox라 세종/금산/
# 옥천 등 인접 지역 일부가 섞여 있어서, 대전 동 경계(daejeon_sejong_
# chungcheong_zones.geojson, sido=대전광역시, 82개) 합집합을 300m 버퍼
# 넣어서 그 안에 걸치는 것만 남긴다(버퍼는 경계 바로 바깥 도로의 인도까지
# 끊기지 않게 하기 위함 - GTFS 때 "정류장 하나라도 bbox 안"과 같은 결 생각).
#
# WIDT(폭)=0은 "폭 미측정"이지 실제 폭 0이 아님(원본 특성), KIND/QUAL/BYYN은
# 국토지리정보원 코드값인데 공식 코드표를 못 구해서 원본 코드 그대로 둠
# (섣불리 뜻을 추측해서 틀리게 적느니 코드값 그대로 - 안전).
import json
import os

from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.prepared import prep

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW_PATH = os.path.join(ROOT, "raw_vworld_2025/02_인도_대전bbox_연속수치지형도/daejeon_sidewalk.geojson")
ZONES_PATH = os.path.join(ROOT, "public/data/zones/daejeon_sejong_chungcheong_zones.geojson")
OUTPUT_PATH = os.path.join(ROOT, "public/data/pedestrian/daejeon_sidewalks.geojson")
BUFFER_DEG = 0.003  # 약 300m


def round_coords(obj):
    if isinstance(obj, float):
        return round(obj, 7)
    if isinstance(obj, list):
        return [round_coords(x) for x in obj]
    return obj


def main():
    zones = json.load(open(ZONES_PATH, encoding="utf-8"))
    daejeon_polys = [shape(f["geometry"]) for f in zones["features"] if f["properties"].get("sido") == "대전광역시"]
    daejeon_area = unary_union(daejeon_polys).buffer(BUFFER_DEG)
    daejeon_prepared = prep(daejeon_area)

    raw = json.load(open(RAW_PATH, encoding="utf-8"))
    kept = []
    for f in raw["features"]:
        geom = shape(f["geometry"])
        if not daejeon_prepared.intersects(geom):
            continue
        p = f["properties"]
        kept.append({
            "type": "Feature",
            "geometry": {"type": f["geometry"]["type"], "coordinates": round_coords(f["geometry"]["coordinates"])},
            "properties": {
                "widthM": p.get("WIDT") or None,
                "kind": p.get("KIND"),
                "qual": p.get("QUAL"),
            },
        })

    print(f"원본 {len(raw['features'])}개 중 대전(동 경계+300m 버퍼) 안: {len(kept)}개")

    output = {
        "type": "FeatureCollection",
        "source": "국토지리정보원 연속수치지형도 인도(N3L_A0033320) - QGIS로 대전 bbox 추출 후 동 경계+300m 버퍼로 재필터",
        "note": "widthM=0은 폭 미측정(실제 폭 0 아님). kind/qual은 국토지리정보원 원본 코드값 그대로(공식 코드표 미확보).",
        "features": kept,
    }
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False)
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
