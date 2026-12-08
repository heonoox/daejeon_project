"""집계구 인구 파일에 구 · 행정동 이름 붙이기 (웹 지도 집계구 팝업용).

집계구 코드 앞 8자리(SGIS 행정동 코드)마다, 그 집계구들의 중심점이 가장 많이 들어가는
행정동 경계(public/data/population/daejeon_elderly_dong_gu.json)의 이름을 쓴다.
사용법: python add_oa_dong.py   (필요 패키지: shapely)
"""
import json, collections
from shapely.geometry import shape

POP = "public/data/population/daejeon_population_oa.geojson"
DONG = "public/data/population/daejeon_elderly_dong_gu.json"

pop = json.load(open(POP, encoding="utf-8"))
dongs = [(shape(f["geometry"]), f["properties"]["gu"], f["properties"]["dong"])
         for f in json.load(open(DONG, encoding="utf-8"))["dong"]["features"]]

votes = collections.defaultdict(collections.Counter)
for f in pop["features"]:
    c = shape(f["geometry"]).representative_point()
    for g, gu, dong in dongs:
        if g.contains(c):
            votes[f["properties"]["oaCode"][:8]][(gu, dong)] += 1
            break

name = {k: v.most_common(1)[0][0] for k, v in votes.items()}
miss = 0
for f in pop["features"]:
    gd = name.get(f["properties"]["oaCode"][:8])
    if gd is None:
        miss += 1
        continue
    f["properties"]["gu"], f["properties"]["dong"] = gd
assert miss == 0, f"동 이름 못 붙인 집계구 {miss}개"
assert len(set(name.values())) == len(dongs), (len(set(name.values())), len(dongs))  # 82개 동 모두 1:1
json.dump(pop, open(POP, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(len(pop["features"]), "집계구,", len(name), "개 동 코드")
