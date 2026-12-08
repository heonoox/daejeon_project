# 3장 지도: 동별 트램역 30분 밖 노인 (실측 도로 · 노선별 실측 속도, ppt/대화_분석/동별_트램접근_실측속도.json). 팀 PPT 범례 색 · 구간과 같게.
# 실행: python3 ppt/map_30min.py <출력.png> [json] [키]  (기본: 트램역 30분. 철도역 20분: ppt/대화_분석/동별_트램접근_실측속도_철도.json 밖20)
import json, sys, math
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
J = lambda p: json.load(open(p))
JS, KEY = (sys.argv[2:4] + ["ppt/대화_분석/동별_트램접근_실측속도.json", "밖30"][len(sys.argv[2:4]):])[:2]
V = {r["동"]: r[KEY] for r in J(JS)}
D = J("public/data/population/daejeon_elderly_dong_gu.json")["dong"]["features"]
COL = [(0, "#EEEEEE"), (1, "#FCE0B4"), (500, "#F5AF66"), (1500, "#E8812A"), (2500, "#B5531C")]
col = lambda v: [c for t, c in COL if v >= t][-1]
k = math.cos(math.radians(36.35))
fig = plt.figure(figsize=(5.37, 6.69), dpi=300); ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
miss = []
for f in D:
    n = f["properties"]["dong"]; v = V.get(n)
    if v is None: miss.append(n); v = 0
    g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for pg in polys:
        ax.add_patch(Polygon([(x * k, y) for x, y in pg[0]], closed=True, fc=col(v), ec="white", lw=0.6))
for ln in J("public/data/tram/daejeon_tram_line_shape.json").values():
    xs, ys = zip(*ln["line"]); ax.plot([x * k for x in xs], ys, color="#12355B", lw=2.2, solid_capstyle="round")
ax.autoscale_view(); ax.set_aspect("equal")
fig.savefig(sys.argv[1], transparent=True)
print("값 없는 동", miss)
