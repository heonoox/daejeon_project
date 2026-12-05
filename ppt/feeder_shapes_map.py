"""지선 모양 비교에서 동마다 '노인 × 줄어든 분 합'이 가장 큰 모양을 지도로. 입력: ppt/feeder_shapes_result.json  출력: ppt/지선_모양비교_지도.png"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
for f in os.listdir(os.path.expanduser("~/.fonts")) if os.path.isdir(os.path.expanduser("~/.fonts")) else []:
    if f.startswith("Pretendard"): fm.fontManager.addfont(os.path.join(os.path.expanduser("~/.fonts"), f))
plt.rcParams["font.family"] = "Pretendard"
J = lambda p: json.load(open(os.path.join(ROOT, p)))
import sys
FIN = sys.argv[1:] == ["최종"]   # 최종: feeder_final_result.json에서 점수가 가장 큰 모양
res = J("ppt/feeder_final_result.json" if FIN else "ppt/feeder_shapes_result.json")
KEY = "점수" if FIN else "줄어든_노인분_합"
DONG = {f["properties"]["dong"]: f for f in J("public/data/population/daejeon_elderly_dong_gu.json")["dong"]["features"]}
TRAM = [(f["geometry"]["coordinates"], f["properties"]["name"]) for f in J("public/data/tram/daejeon_tram_stations.geojson")["features"]]
STOP = {}
for f in J("public/data/bus/bus_stops.geojson")["features"]: STOP.setdefault(f["properties"]["name"], f["geometry"]["coordinates"])
fig, axs = plt.subplots(1, 3, figsize=(19.2, 7.8), dpi=150)
for ax, (name, rows) in zip(axs, res.items()):
    shape, r = max(rows.items(), key=lambda t: t[1][KEY])
    g = DONG[name]["geometry"]
    for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]): ax.fill(*zip(*poly[0]), color="#f3f3f5", ec="#9a9aa0", lw=1.2, zorder=0)
    pts = r["경로"]; ax.plot(*zip(*pts), color="#1d1d1f", lw=3, zorder=3, solid_capstyle="round")
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; pad = 0.006
    for n in r["정류장"]:
        if n in STOP and min(xs) - pad < STOP[n][0] < max(xs) + pad: ax.scatter(*STOP[n], s=28, color="white", ec="#1d1d1f", lw=1.5, zorder=4)
    for p, n in TRAM:
        if min(xs) - pad < p[0] < max(xs) + pad and min(ys) - pad < p[1] < max(ys) + pad:
            ax.scatter(*p, s=150, marker="s", color="#2e9e5b", zorder=5); ax.annotate(n.split("(")[0], p, xytext=(6, 6), textcoords="offset points", fontsize=10, color="#2e9e5b", fontweight="bold")
    ax.set_xlim(min(xs) - pad, max(xs) + pad); ax.set_ylim(min(ys) - pad, max(ys) + pad); ax.set_aspect(1 / 0.81); ax.axis("off")
    ax.set_title(f"{name} · {shape} · {r['도로길이_km']} km · {r['배차']}분 · 정류장 {r['정류장수']}곳\n더 빨라지는 노인 {r['더빨라진_노인']:,}명 (1명당 {r['노인1명당_줄어든_분']}분)", fontsize=13, fontweight="bold", loc="left")
fig.text(0.01, 0.02, "■ 트램역   ○ 지나는 기존 정류장   선: 실제 도로 경로   " + ("(동마다 최종 점수가 가장 큰 모양: 트램역·생활시설에 2분 넘게 빨리 가는 노인)" if FIN else "(동마다 '노인 × 줄어든 분' 합이 가장 큰 모양)"), fontsize=12, color="#555")
fig.tight_layout(rect=(0, 0.04, 1, 0.97)); fig.savefig(os.path.join(ROOT, "ppt/지선_최종_지도.png" if FIN else "ppt/지선_모양비교_지도.png"), facecolor="white")
