"""지선 3개 지도 (동 경계, 노인 집계구, 트램, 지선).
  python3 ppt/feeder_map.py       → ppt/feeder_fixed_result.json → ppt/지선_3개_지도.png
  python3 ppt/feeder_map.py life  → ppt/feeder_life_result.json  → ppt/지선_3개_생활시설_지도.png (생활시설 앞 정류장은 초록)"""
import json, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
for f in os.listdir(os.path.expanduser("~/.fonts")) if os.path.isdir(os.path.expanduser("~/.fonts")) else []:
    if f.startswith("Pretendard"): fm.fontManager.addfont(os.path.join(os.path.expanduser("~/.fonts"), f))
plt.rcParams["font.family"] = "Pretendard" if any("Pretendard" in f.name for f in fm.fontManager.ttflist) else "WenQuanYi Zen Hei"
DONG = {f["properties"]["dong"]: f for f in json.load(open(os.path.join(ROOT, "public/data/population/daejeon_elderly_dong_gu.json")))["dong"]["features"]}
LIFE = sys.argv[1:] == ["life"]
r = json.load(open(os.path.join(ROOT, "ppt/feeder_life_result.json" if LIFE else "ppt/feeder_fixed_result.json")))
tram = json.load(open(os.path.join(ROOT, "public/data/tram/daejeon_tram_stations.geojson")))["features"]
shape = json.load(open(os.path.join(ROOT, "public/data/tram/daejeon_tram_line_shape.json")))
fig, axs = plt.subplots(1, 3, figsize=(19.2, 7.6), dpi=150)
for ax, x in zip(axs, r["지선"]):
    g = DONG[x["동"]]["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    for poly in polys: ax.fill(*zip(*poly[0]), color="#f3f3f5", ec="#9a9aa0", lw=1.2, zorder=0)
    xs = [p[0] for poly in polys for p in poly[0]]; ys = [p[1] for poly in polys for p in poly[0]]
    for d in x["집계구"]:
        ax.scatter(*d["좌표"], s=d["노인"] * 0.9, color="#e5432d" if d["꼭필요"] else "#2a6bb5", alpha=0.55 if d["꼭필요"] else 0.25, lw=0, zorder=2)
    pts = [s_["좌표"] for s_ in x["정류장"]]
    tp = next(t["geometry"]["coordinates"] for t in tram if t["properties"]["name"] == x["종점"])
    line = pts + [tp]
    ax.plot(*zip(*line), color="#1d1d1f", lw=3, zorder=3, solid_capstyle="round")
    for i, (n, p) in enumerate(zip([s_["정류장"] for s_ in x["정류장"]], pts)):
        new = n.startswith("새")
        ax.annotate(str(i + 1), p, xytext=(7, -14), textcoords="offset points", fontsize=11, fontweight="bold")
        fac = LIFE and x["정류장"][i]["근처시설"]
        ax.scatter(*p, s=90, marker="o", color="#2e9e5b" if fac else "white", ec="#e5432d" if new else "#1d1d1f", lw=2.5, zorder=4)
    ax.scatter(*tp, s=260, marker="s", color="#1d1d1f", zorder=5)
    ax.annotate(x["종점"].split("(")[0] + " 트램역", tp, xytext=(8, 8), textcoords="offset points", fontsize=12, fontweight="bold")
    xs += [p[0] for p in line]; ys += [p[1] for p in line]
    pad = 0.004; ax.set_xlim(min(xs) - pad, max(xs) + pad); ax.set_ylim(min(ys) - pad, max(ys) + pad)
    for t in tram:
        p = t["geometry"]["coordinates"]
        if min(xs) - pad < p[0] < max(xs) + pad and min(ys) - pad < p[1] < max(ys) + pad and t["properties"]["name"] != x["종점"]:
            ax.scatter(*p, s=60, marker="s", color="#8e8e93", zorder=3)
    ax.set_aspect(1 / 0.81); ax.axis("off")
    ax.set_title(f"" + f"{x['동']} → {x['종점'].split('(')[0]}  ·  {x['길이_km']} km · {x['배차']}분 배차 · 버스 {x['필요버스']}대 · 하루 {(x['트램_하루승차'] + x['생활_하루승차']) if LIFE else x['하루승차_예측']:,}명", fontsize=14, fontweight="bold", loc="left")
fig.text(0.01, 0.02, "● 빨강: 걸어서도 버스 한 번으로도 트램에 못 가는 노인 (원 크기 = 노인 수)   ● 파랑: 그 밖의 노인   " + ("● 초록: 병원·복지관·시장 300 m 안 기존 정류장   ○ 흰색: 노인이 타는 기존 정류장" if LIFE else "○ 빨간 테두리: 새로 둘 정류장") + "   ■ 트램역   선: 지선 (직선 연결, 실제 도로는 SUMO로 확인)", fontsize=12, color="#555")
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(os.path.join(ROOT, "ppt/지선_3개_생활시설_지도.png" if LIFE else "ppt/지선_3개_지도.png"), facecolor="white")
