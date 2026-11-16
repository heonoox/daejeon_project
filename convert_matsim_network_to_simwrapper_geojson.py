# MATSim network.xml -> SimWrapper가 기대하는 network.geojson.gz
# (링크(from/to 노드)별 LineString, 위경도) 변환.
#
# SimWrapper 공식 변환 스크립트(create-geojson-network.py, matsim-tools/
# dfply 패키지 필요)와 출력 형식은 동일하게 맞추되, 이미 이 프로젝트에
# 있는 pyproj 변환(convert_matsim_network_to_wgs84.py와 같은 proj4,
# build_matsim_population.py의 CRS_PROJ4 반대 방향)만으로 직접 만든다 -
# matsim-tools/dfply 추가 설치 없이 표준 라이브러리 + pyproj만 씀.
#
# 사용법: python convert_matsim_network_to_simwrapper_geojson.py [network.xml 경로]
import gzip
import json
import re
import sys

from pyproj import Transformer

INPUT_PATH = sys.argv[1] if len(sys.argv) > 1 else "public/data/matsim/network.xml"
OUTPUT_PATH = INPUT_PATH.rsplit(".xml", 1)[0] + ".geojson.gz"

CRS_PROJ4 = "+proj=tmerc +lat_0=38 +lon_0=127 +k=1 +x_0=310580.0 +y_0=599755.7 +ellps=GRS80 +units=m +no_defs"
transformer = Transformer.from_crs(CRS_PROJ4, "EPSG:4326", always_xy=True)

NODE_RE = re.compile(r'<node id="([^"]*)" x="([^"]*)" y="([^"]*)" ?/>')
LINK_RE = re.compile(r'<link id="([^"]*)" from="([^"]*)" to="([^"]*)"')


def main():
    nodes = {}
    links = []
    with open(INPUT_PATH, encoding="utf-8") as f:
        for line in f:
            m = NODE_RE.search(line)
            if m:
                lng, lat = transformer.transform(float(m.group(2)), float(m.group(3)))
                nodes[m.group(1)] = (round(lng, 6), round(lat, 6))
                continue
            m = LINK_RE.search(line)
            if m:
                links.append((m.group(1), m.group(2), m.group(3)))

    print(f"노드 {len(nodes)}개, 링크 {len(links)}개")

    features = []
    skipped = 0
    for link_id, from_id, to_id in links:
        a = nodes.get(from_id)
        b = nodes.get(to_id)
        if not a or not b:
            skipped += 1
            continue
        features.append({
            "type": "Feature",
            "id": link_id,
            "geometry": {"type": "LineString", "coordinates": [list(a), list(b)]},
        })
    if skipped:
        print(f"노드 못 찾아서 건너뛴 링크: {skipped}개")

    geojson = {"type": "FeatureCollection", "features": features}
    with gzip.open(OUTPUT_PATH, "wb") as f:
        f.write(json.dumps(geojson).encode("utf-8"))

    print(f"{len(features)}개 링크 저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
