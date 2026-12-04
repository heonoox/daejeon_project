"""문제제기 지도: 버스를 한 번 타도 1호선·트램역까지 30분 넘는 노인 수 (동별).
입력: ppt/rail_reach_result.json (python3 ppt/rail_reach.py 먼저)
출력: ppt/img/map_far30.png     실행: python3 ppt/make_map_far.py
"""
import json, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
KX, KY = 111320 * math.cos(math.radians(36.35)), 110540
xy = lambda p: ((p[0] - 127.38) * KX, (p[1] - 36.35) * KY)
rings = lambda g: [g["coordinates"][0]] if g["type"] == "Polygon" else [p[0] for p in g["coordinates"]]

far = {d["동"]: d["30분넘는노인"] for d in J("ppt/rail_reach_result.json")["30분넘는노인"]["동별"]}
dongs = J("public/data/population/daejeon_elderly_dong_gu.json")["dong"]["features"]
tram = sorted(J("public/data/tram/daejeon_tram_stations.geojson")["features"], key=lambda f: f["properties"]["stationId"])
sub = J("public/data/subway/daejeon_subway_stations.geojson")["features"]
BINS = [(1, "#F1F3F5"), (500, "#FDD9A8"), (1500, "#F8AE62"), (2500, "#E8832A"), (1e9, "#B9561A")]

fig, ax = plt.subplots(figsize=(7, 7.6), dpi=220)
for f in dongs:
    n = far.get(f["properties"]["gu"] + " " + f["properties"]["dong"], 0)
    col = next(c for lim, c in BINS if n < lim)
    for r in rings(f["geometry"]):
        ax.add_patch(Polygon([xy(p) for p in r], closed=True, facecolor=col, edgecolor="white", lw=0.6))
main = [xy(f["geometry"]["coordinates"]) for f in tram if f["properties"]["lineType"] == "본선"]
lines = [main + [main[0]]]
for lt in ("연축지선", "진잠지선"):  # 지선: 갈라지는 본선 역에서 가까운 역 순서로 이어 그림 (make_maps.py와 같은 방식)
    rest = [xy(f["geometry"]["coordinates"]) for f in tram if f["properties"]["lineType"] == lt]
    assert rest, lt
    chain = [min(main, key=lambda m: math.dist(m, rest[0]))]
    while rest:
        nxt = min(rest, key=lambda q: math.dist(chain[-1], q)); chain.append(nxt); rest.remove(nxt)
    lines.append(chain)
for l in lines:
    ax.plot(*zip(*l), color="#12355B", lw=2.6, zorder=3, solid_capstyle="round")
ax.scatter(*zip(*[xy(f["geometry"]["coordinates"]) for f in tram]), s=7, color="#12355B", zorder=4)
ax.scatter(*zip(*[xy(f["geometry"]["coordinates"]) for f in sub]), s=9, color="#555555", marker="s", zorder=4)
# 범례는 슬라이드(01_문제제기.html)에 따로 둔다
ax.set_aspect("equal"); ax.axis("off")
ax.autoscale_view()
assert len(far) >= 20 and sum(far.values()) > 0
fig.savefig(os.path.join(ROOT, "ppt/img/map_far30.png"), bbox_inches="tight", pad_inches=0.02, transparent=True)
print("saved ppt/img/map_far30.png", len(far), "개 동")
