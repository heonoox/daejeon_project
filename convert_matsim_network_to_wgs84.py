# MATSim network.xml 좌표(KTDB/EMME 지역좌표계, 미터 단위 TM)를 위경도
# (WGS84)로 바꾼 사본을 만든다 - SimWrapper/Via 같은 뷰어는 지도 위에
# 올리려면 위경도가 필요한데, 실제 시뮬레이션용 network.xml은 미터 단위
# 평면좌표 그대로 써야 해서(MATSim 자체는 좌표계 안 가림) 원본은 안
# 건드리고 "보기 전용" 사본만 따로 만든다. proj4 문자열은
# build_matsim_population.py의 CRS_PROJ4(존 좌표를 반대 방향으로 변환할
# 때 쓴 것)와 동일 - 같은 지역좌표계를 반대로 되돌리는 것.
#
# 사용법: python convert_matsim_network_to_wgs84.py [network.xml 경로]
import re
import sys
from pyproj import Transformer

INPUT_PATH = sys.argv[1] if len(sys.argv) > 1 else "public/data/matsim/network.xml"
OUTPUT_PATH = INPUT_PATH.replace(".xml", "_wgs84.xml")

CRS_PROJ4 = "+proj=tmerc +lat_0=38 +lon_0=127 +k=1 +x_0=310580.0 +y_0=599755.7 +ellps=GRS80 +units=m +no_defs"
transformer = Transformer.from_crs(CRS_PROJ4, "EPSG:4326", always_xy=True)

NODE_RE = re.compile(r'(<node id="[^"]*" x=")([^"]*)(" y=")([^"]*)(" ?/>)')


def convert_line(line):
    m = NODE_RE.search(line)
    if not m:
        return line
    lng, lat = transformer.transform(float(m.group(2)), float(m.group(4)))
    return line[: m.start()] + f'{m.group(1)}{lng:.7f}{m.group(3)}{lat:.7f}{m.group(5)}' + line[m.end():]


def main():
    n = 0
    with open(INPUT_PATH, encoding="utf-8") as fin, open(OUTPUT_PATH, "w", encoding="utf-8") as fout:
        for line in fin:
            new_line = convert_line(line)
            if new_line != line:
                n += 1
            fout.write(new_line)
    print(f"{n}개 노드 좌표 변환 완료")
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
