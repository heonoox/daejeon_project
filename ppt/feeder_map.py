"""지선 3개 지도 (동 경계, 노인 집계구, 트램, 지선). 입력: ppt/feeder_plan_result.json  출력: ppt/지선_3개_지도.png"""
import json, os, runpy, contextlib, io
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
for f in os.listdir(os.path.expanduser("~/.fonts")) if os.path.isdir(os.path.expanduser("~/.fonts")) else []:
    if f.startswith("Pretendard"): fm.fontManager.addfont(os.path.join(os.path.expanduser("~/.fonts"), f))
plt.rcParams["font.family"] = "Pretendard" if any("Pretendard" in f.name for f in fm.fontManager.ttflist) else "WenQuanYi Zen Hei"
with contextlib.redirect_stdout(io.StringIO()):
    F = runpy.run_path(os.path.join(ROOT, "ppt/feeder_plan.py"))
r = json.load(open(os.path.join(ROOT, "ppt/feeder_plan_result.json")))
tram = json.load(open(os.path.join(ROOT, "public/data/tram/daejeon_tram_stations.geojson")))["features"]
shape = json.load(open(os.path.join(ROOT, "public/data/tram/daejeon_tram_line_shape.json")))
STOP = {f["properties"]["name"]: f["geometry"]["coordinates"] for f in F["STOPS"]}
fig, axs = plt.subplots(1, 3, figsize=(19.2, 7.6), dpi=150)
for ax, x in zip(axs, r["지선"]):
    g = F["dong"][x["동"]]["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    for poly in polys: ax.fill(*zip(*poly[0]), color="#f3f3f5", ec="#9a9aa0", lw=1.2, zorder=0)
    xs = [p[0] for poly in polys for p in poly[0]]; ys = [p[1] for poly in polys for p in poly[0]]
    for oa in F["R"]["oas"]:
        e = oa["properties"]["elderlyPop"] or 0; c = F["centroid"](oa["geometry"])
        if e and F["inside"](c[0], c[1], g):
            _, need = F["t0"](c)
            ax.scatter(*c, s=e * 0.9, color="#e5432d" if need else "#2a6bb5", alpha=0.55 if need else 0.25, lw=0, zorder=2)
    # 지선: 정류장 좌표 (신설은 집계구 중심이라 결과에 좌표가 없음 → plan()을 다시 부르지 않고 이름으로 찾기)
    pts = []
    for n in x["정류장"]:
        pts.append(STOP.get(n) or F["CAND"][x["동"]][n])
    tp = next(t["geometry"]["coordinates"] for t in tram if t["properties"]["name"] == x["종점"])
    line = pts + [tp]
    ax.plot(*zip(*line), color="#1d1d1f", lw=3, zorder=3, solid_capstyle="round")
    for i, (n, p) in enumerate(zip(x["정류장"], pts)):
        new = n.startswith("신설")
        ax.scatter(*p, s=90, marker="o", color="white", ec="#e5432d" if new else "#1d1d1f", lw=2.5, zorder=4)
    ax.scatter(*tp, s=260, marker="s", color="#1d1d1f", zorder=5)
    ax.annotate(x["종점"].split("(")[0] + " 트램역", tp, xytext=(8, 8), textcoords="offset points", fontsize=12, fontweight="bold")
    xs += [p[0] for p in line]; ys += [p[1] for p in line]
    pad = 0.004; ax.set_xlim(min(xs) - pad, max(xs) + pad); ax.set_ylim(min(ys) - pad, max(ys) + pad)
    for t in tram:
        p = t["geometry"]["coordinates"]
        if min(xs) - pad < p[0] < max(xs) + pad and min(ys) - pad < p[1] < max(ys) + pad and t["properties"]["name"] != x["종점"]:
            ax.scatter(*p, s=60, marker="s", color="#8e8e93", zorder=3)
    ax.set_aspect(1 / 0.81); ax.axis("off")
    ax.set_title(f"{x['동']} → {x['종점'].split('(')[0]}  ·  {x['길이_km']} km · {x['배차']}분 배차 · 버스 {x['버스']}대", fontsize=15, fontweight="bold", loc="left")
fig.text(0.01, 0.02, "● 빨강: 걸어서도 버스 한 번으로도 트램에 못 가는 노인 (원 크기 = 노인 수)   ● 파랑: 그 밖의 노인   ○ 빨간 테두리: 새로 둘 정류장   ■ 트램역   선: 지선 (직선 연결, 실제 도로는 SUMO로 확인)", fontsize=12, color="#555")
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(os.path.join(ROOT, "ppt/지선_3개_지도.png"), facecolor="white")
