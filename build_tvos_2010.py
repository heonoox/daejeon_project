# TVOS-12 교통량 조사자료(대전, 2010-10-20 수요일 단일조사일, 19개 지점) -
# 지점 위치(Shapefile)와 지점×방향×시간대×차종 교통량(xlsx)을 합친다.
#
# Shapefile에 투영좌표계 정의(.prj)가 없어서, 19개 지점 중 이름이 고유하게
# 특정되는 "한밭대로(한밭대교)" 지점의 실제 좌표(OSM daejeon_map.geojson에서
# 확인: 127.4013, 36.3576)를 기준으로 역산한 보정값을 쓴다(GRS80, 중부원점
# 127도, x_0/y_0는 표준 EPSG 코드가 아니라 이 역산으로 나온 자체 보정값).
# 나머지 18개 지점도 이 보정을 적용했을 때 각자의 ROAD_NAME(국도4/17/32호,
# 지방도635호)이 실제 그 도로가 대전 안에서 지나는 좌표 범위 안에 들어오는
# 것으로 검증함(daejeon_map.geojson의 ref 태그와 대조).
#
# shortcut: 보정 기준점이 1개뿐이라 전체 영역에 걸친 미세한 회전/축척
# 오차가 있을 수 있음(지점 간 상대 오차는 수백m 이내로 추정, 정밀 측량
# 수준 아님 - 지도에 점 찍는 용도로는 충분).
import json
import os

import openpyxl
import shapefile
from pyproj import Transformer

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(ROOT, "public/data/traffic/raw/tvos_2010")
OUTPUT_PATH = os.path.join(ROOT, "public/data/traffic/tvos_2010_volume.geojson")

CRS_PROJ4 = "+proj=tmerc +lat_0=38 +lon_0=127 +k=1 +x_0=310580.0 +y_0=599755.7 +ellps=GRS80 +units=m +no_defs"

VEHICLE_KEYS = ["car", "van", "taxi", "busM", "busL", "moto", "truckS", "truckM", "truckL", "trailer"]
VEHICLE_LABELS = ["일반형 승용차", "승합차", "택시", "중형버스", "대형버스", "이륜차", "소형화물차", "중형화물차", "대형화물차", "컨테이너트레일러"]


def load_stations():
    transformer = Transformer.from_crs(CRS_PROJ4, "EPSG:4326", always_xy=True)
    sf = shapefile.Reader(os.path.join(RAW_DIR, "대전"), encoding="cp949")
    stations = {}
    for sr in sf.iterShapeRecords():
        rec = sr.record.as_dict()
        x, y = sr.shape.points[0]
        lng, lat = transformer.transform(x, y)
        stations[rec["NEW_NO"]] = {
            "no": rec["NO"],
            "roadName": rec["ROAD_NAME"] or None,
            "lanesFromShapefile": rec["LANES"],
            "lng": round(lng, 6),
            "lat": round(lat, 6),
        }
    return stations


def main():
    stations = load_stations()
    wb = openpyxl.load_workbook(os.path.join(RAW_DIR, "교통량 조사자료(대전).xlsx"), data_only=True)
    rows = [r for r in wb["대전"].iter_rows(min_row=2, values_only=True) if r[0]]

    by_station = {}
    for r in rows:
        station_no, direction = r[0].strip().rsplit("-", 1)
        station = stations.get(station_no)
        if not station:
            print(f"경고: {station_no} 지점이 Shapefile에 없음 - 건너뜀")
            continue
        hour = r[4]
        counts = dict(zip(VEHICLE_KEYS, (v or 0 for v in r[5:15])))
        counts["total"] = sum(counts.values())
        entry = by_station.setdefault(station_no, {**station, "date": str(r[3].date()), "byDirection": {}})
        entry["byDirection"].setdefault(direction, {})[hour] = counts

    features = []
    for station_no, s in by_station.items():
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [s["lng"], s["lat"]]},
            "properties": {
                "stationNo": station_no,
                "no": s["no"],
                "roadName": s["roadName"],
                "lanesFromShapefile": s["lanesFromShapefile"],
                "date": s["date"],
                "byDirection": s["byDirection"],
            },
        })

    print(f"지점 {len(features)}개 (Excel 데이터에만 있고 Shapefile에 없던 지점 제외)")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "type": "FeatureCollection",
            "name": "daejeon_tvos_2010_volume",
            "generatedAt": __import__("datetime").datetime.now().isoformat(),
            "source": "교통량 조사지점(TVOS-12) 대전, 2010-10-20(수) 단일조사일 24시간 실측, 지점×방향×시간대×차종",
            "note": "vehicleLabels 순서대로 car/van/taxi/busM/busL/moto/truckS/truckM/truckL/trailer. "
                    "byDirection은 '1'/'2' 두 방향(절대적인 상/하행 의미는 원본에 없음), 각 시간대(0~23시 "
                    "시작시각)별 차종별 대수+total. lanesFromShapefile은 표준노드링크 LANES와 교차검증용. "
                    "좌표는 .prj 없는 Shapefile을 '한밭대로(한밭대교)' 실좌표 역산 보정으로 변환(자체 보정, "
                    "공식 EPSG 아님) - build_tvos_2010.py 주석 참고.",
            "vehicleLabels": VEHICLE_LABELS,
            "features": features,
        }, f, ensure_ascii=False)
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
