# 표준노드링크(daejeon_link.geojson) 각 링크 중간점에 차로수(LANES) 라벨을
# 하나씩 붙인다 - 지도 최대 확대시 "이 도로 몇 차로인지" 보여주는 용도라서
# 전체 라인 geometry는 필요 없고 점 하나 + 숫자만 있으면 됨(용량 훨씬 작음).
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
NODELINK_PATH = os.path.join(ROOT, "public/data/nodelink/daejeon_link.geojson")
OUTPUT_PATH = os.path.join(ROOT, "public/data/nodelink/road_lanes.json")


def main():
    data = json.load(open(NODELINK_PATH, encoding="utf-8"))
    out = []
    for f in data["features"]:
        geom = f["geometry"]
        coords = geom["coordinates"] if geom["type"] == "LineString" else [c for part in geom["coordinates"] for c in part]
        lng, lat = coords[len(coords) // 2]
        p = f["properties"]
        out.append({"lng": round(lng, 6), "lat": round(lat, 6), "lanes": p["LANES"]})

    with open(OUTPUT_PATH, "w", encoding="utf-8") as out_f:
        json.dump(out, out_f, ensure_ascii=False)
    print(f"{len(out)}개 링크의 차로수 라벨 저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
