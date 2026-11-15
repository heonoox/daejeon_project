# 표준노드링크(daejeon_link.geojson) 각 링크의 좌표열 + 차로수(LANES)를
# 뽑는다 - 지도에서 차로수만큼 나란한 선으로 그리는 용도라서 좌표 전체가
# 필요함(라벨 숫자 하나만 찍던 이전 버전에서 교체).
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
        p = f["properties"]
        out.append({
            "coords": [[round(lng, 6), round(lat, 6)] for lng, lat in coords],
            "lanes": p["LANES"],
        })

    with open(OUTPUT_PATH, "w", encoding="utf-8") as out_f:
        json.dump(out, out_f, ensure_ascii=False)
    print(f"{len(out)}개 링크의 차로 좌표 저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
