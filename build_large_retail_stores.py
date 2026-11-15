# 지방행정인허가데이터개방시스템(LOCALDATA) "대규모점포" 현황(유통산업발전법
# 등록 - 대형마트/백화점/쇼핑센터/복합쇼핑몰/전문점/"그 밖의 대규모점포" 등,
# 사용자가 대전 위주로 전달했지만 충주시 1건이 섞여있어 "대전광역시로 시작"만
# 남김). 전에 쓸만한지 물었던 "대형마트" 요청에 대한 답 - 대형마트뿐 아니라
# 백화점/아울렛 등도 같이 들어있어서 전부 포함.
#
# 같은 업체가 여러 번 재등록돼 중복 행이 많아서 이름 정규화 후 첫 건만 남김.
# 기존 전통시장 레이어(daejeon_markets.geojson, 55개)와 이름이 겹치는 것도
# 빼서 중복 마커 안 생기게 함(중앙메가프라자/자유도매시장 등).
#
# 좌표 없는 행(98개 중 23개, 지번만 있고 X/Y 빈칸)은 카카오 주소 검색으로
# 보완(.env의 KAKAO_REST_API_KEY 필요) - geocode_markets_kakao.py와 같은 방식.
import csv
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

from pyproj import Transformer

ROOT = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(ROOT, "raw_localdata_2026/02_대규모점포_대전/대규모점포_대전.csv")
MARKETS_PATH = os.path.join(ROOT, "public/data/facilities/daejeon_markets.geojson")
OUTPUT_PATH = os.path.join(ROOT, "public/data/facilities/daejeon_large_retail_stores.geojson")


def load_kakao_key():
    env_path = os.path.join(ROOT, ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            if line.startswith("KAKAO_REST_API_KEY="):
                return line.split("=", 1)[1].strip()
    return None


def kakao_geocode(key, query):
    url = "https://dapi.kakao.com/v2/local/search/address.json?query=" + urllib.parse.quote(query)
    req = urllib.request.Request(url, headers={"Authorization": f"KakaoAK {key}"})
    with urllib.request.urlopen(req, timeout=10) as res:
        docs = json.load(res).get("documents", [])
    return (float(docs[0]["x"]), float(docs[0]["y"])) if docs else None


def norm_name(name):
    name = re.sub(r"\(주\)|㈜", "", name)
    return re.sub(r"\s", "", name)


def main():
    key = load_kakao_key()
    if not key:
        sys.exit(".env에 KAKAO_REST_API_KEY가 없습니다.")

    markets = json.load(open(MARKETS_PATH, encoding="utf-8"))
    existing_names = {norm_name(f["properties"]["name"]) for f in markets["features"]}

    transformer = Transformer.from_crs("EPSG:5174", "EPSG:4326", always_xy=True)

    seen = set()
    rows = []
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["영업상태명"] != "영업/정상":
                continue
            addr = (row["도로명주소"] or row["지번주소"] or "").strip()
            if not addr.startswith("대전광역시"):
                continue
            key_name = norm_name(row["사업장명"])
            if key_name in existing_names or key_name in seen:
                continue
            seen.add(key_name)
            rows.append(row)

    features = []
    geocoded = 0
    for row in rows:
        x_raw, y_raw = row["좌표정보(X)"].strip(), row["좌표정보(Y)"].strip()
        addr = (row["도로명주소"] or row["지번주소"]).strip()
        approx = False
        if x_raw and y_raw:
            lng, lat = transformer.transform(float(x_raw), float(y_raw))
        else:
            pt = None
            try:
                pt = kakao_geocode(key, addr)
            except Exception as e:
                print("지오코딩 오류:", row["사업장명"], e)
            time.sleep(0.1)
            if not pt:
                print("좌표 못 찾음(제외):", row["사업장명"], addr)
                continue
            lng, lat = pt
            approx = True
            geocoded += 1

        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lng, lat]},
            "properties": {
                "name": row["사업장명"].strip(),
                "storeType": row["업태구분명"].strip() or "구분없음",
                "address": addr,
                "phone": row["전화번호"] or None,
                "approx": approx,
            },
        })

    print(f"대규모점포(영업중, 전통시장 제외, 중복 제거) {len(features)}개, 카카오로 보완한 좌표 {geocoded}개")

    geojson = {
        "type": "FeatureCollection",
        "source": "지방행정인허가데이터개방시스템(LOCALDATA) 대규모점포 현황 - 영업중, 전통시장 레이어와 중복 제외",
        "note": "approx=true면 원본에 좌표가 없어 카카오 주소 검색으로 보완한 위치",
        "features": features,
    }
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(geojson, f, ensure_ascii=False)
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
