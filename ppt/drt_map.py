"""DRT 구상 지도. 입력: ppt/drt_plan_result.json, ppt/feeder_final_result.json  출력: ppt/DRT_구상_지도.png   실행: python3 ppt/drt_map.py"""
import json, math, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
fd = os.path.expanduser("~/.fonts")
for f in (os.listdir(fd) if os.path.isdir(fd) else []):
    if f.startswith("Pretendard"): fm.fontManager.addfont(os.path.join(fd, f))
plt.rcParams["font.family"] = "Pretendard"
J = lambda p: json.load(open(os.path.join(ROOT, p)))
D, FIN = J("ppt/drt_plan_result.json"), J("ppt/feeder_final_result.json")
DONG = {f["properties"]["dong"]: f for f in J("public/data/population/daejeon_elderly_dong_gu.json")["dong"]["features"]}
TRAM = [(f["geometry"]["coordinates"], f["properties"]["name"]) for f in J("public/data/tram/daejeon_tram_stations.geojson")["features"]]
TLINE = [v["line"] for v in J("public/data/tram/daejeon_tram_line_shape.json").values()]
STOPS = [(f["geometry"]["coordinates"], f["properties"]["name"]) for f in J("public/data/bus/bus_stops.geojson")["features"]]
d = lambda a, b: math.hypot((a[0] - b[0]) * 89900, (a[1] - b[1]) * 110540)
COL = {"산성동": "#2F6FE0", "진잠동": "#8A3FD1"}; DRT = "#F08C00"
fig = plt.figure(figsize=(21, 9), dpi=150)
axs = [fig.add_axes([0.01, 0.08, 0.36, 0.8]), fig.add_axes([0.38, 0.08, 0.36, 0.8]), fig.add_axes([0.76, 0.2, 0.23, 0.6])]
def base(ax, x0, x1, y0, y1, dongs, label=True):
    for name in dongs:
        g = DONG[name]["geometry"]
        for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]): ax.fill(*zip(*poly[0]), color="#F4F4F6", ec="#A0A0A8", lw=1.2, zorder=0)
    for ln in TLINE: ax.plot(*zip(*ln), color="#2E9E5B", lw=5, alpha=0.35, zorder=1)
    for p, n in TRAM:
        if x0 < p[0] < x1 and y0 < p[1] < y1:
            ax.scatter(*p, s=150, marker="s", color="#2E9E5B", ec="white", lw=1.5, zorder=7)
            if label: ax.annotate(n.split("(")[0] + "역", p, xytext=(6, 6), textcoords="offset points", fontsize=10, color="#1F7A44", fontweight="bold", zorder=8)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect(1 / math.cos(math.radians(36.3))); ax.axis("off")
for ax, name in zip(axs, ("산성동", "진잠동")):
    v = D["동별"][name]; shape, fr = max(FIN[name].items(), key=lambda t: t[1]["점수"])
    xs = [p["좌표"][0] for p in v["점"]] + [p["곳_좌표"][0] for p in v["점"]] + [q[0] for q in fr["경로"]]
    ys = [p["좌표"][1] for p in v["점"]] + [p["곳_좌표"][1] for p in v["점"]] + [q[1] for q in fr["경로"]]
    pad = 0.008; base(ax, min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad, [name])
    ax.plot(*zip(*fr["경로"]), color=COL[name], lw=3.5, zorder=3, alpha=0.9)
    for p in v["점"]:
        c, h = p["좌표"], p["곳_좌표"]; vil = min(STOPS, key=lambda s: d(s[0], c))[1]
        ax.annotate("", h, c, arrowprops=dict(arrowstyle="-|>", color=DRT, lw=2.5, ls=(0, (4, 3)), mutation_scale=20, shrinkA=8, shrinkB=6), zorder=5)
        ax.scatter(*c, s=p["노인"] * 3, color=DRT, alpha=0.35, ec=DRT, lw=2, zorder=4)
        ax.annotate(f"{vil} 일대\n트램 못 가는 노인 {round(p['노인'])}명", c, xytext=(10, -26), textcoords="offset points", fontsize=10.5, fontweight="bold", zorder=9,
                    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=DRT, lw=1))
        ax.scatter(*h, s=90, marker="v", color="#1D1D1F", zorder=6)
        ax.annotate(f"→ {p['내려주는곳'].replace(' (', chr(10) + '(')}  {p['편도_km']} km", h, xytext=(8, 6), textcoords="offset points", fontsize=9.5, color="#333", zorder=8)
    ax.set_title(f"{name[:2]} DRT 1대 · 9~18시 예약 운행\n마을 → 가장 가까운 트램역 · 지선 · 트램행 버스 정류장", fontsize=14, fontweight="bold", loc="left", color=DRT)
    ok = v["한대가_하루에_태움"] >= v["낮_수요_승차"]
    ax.text(0.02, 0.02 if name == "산성동" else 0.93, f"대상 노인 {v['대상_노인']:,}명 · 평균 편도 {v['평균_편도_km']} km · 한 번 왕복 {v['왕복_분']}분\n하루 수요 약 {v['낮_수요_승차']}회 승차 vs 1대가 태움 약 {v['한대가_하루에_태움']}회 "
            + ("(충분)" if ok else f"({round(100 * v['한대가_하루에_태움'] / v['낮_수요_승차'])}%)"), transform=ax.transAxes, fontsize=11.5, zorder=9, va="bottom" if name == "산성동" else "top", bbox=dict(boxstyle="round,pad=0.5", fc="white", ec="#CCC"))
# 오른쪽: 1대로 두 곳?
ax = axs[2]; a, b = D["동별"]["산성동"], D["동별"]["진잠동"]; one = D["한대로_두곳"]
ha, hb = a["허브_좌표"], b["허브_좌표"]
base(ax, min(ha[0], hb[0]) - 0.03, max(ha[0], hb[0]) + 0.03, min(ha[1], hb[1]) - 0.05, max(ha[1], hb[1]) + 0.05, ["산성동", "진잠동"], label=False)
ax.plot([ha[0], hb[0]], [ha[1], hb[1]], color="#D62828", lw=2.5, ls="--", zorder=5)
for h, n in ((ha, "산성 DRT"), (hb, "진잠 DRT")): ax.scatter(*h, s=200, color=DRT, zorder=6); ax.annotate(n, h, xytext=(8, 8), textcoords="offset points", fontsize=12, fontweight="bold", zorder=8)
ax.text(0.5, -0.02, f"1대로 두 곳?  ✗\n두 곳 사이 빈 차 이동 {one['허브간_빈차_분']}분\n반나절씩 나누면 산성 {one['반나절_태움']['산성동']}회 · 진잠 {one['반나절_태움']['진잠동']}회\n(수요 각 약 {one['수요']['산성동']}회의 절반도 안 됨)",
        transform=ax.transAxes, ha="center", va="top", fontsize=12.5, fontweight="bold", color="#D62828")
ax.set_title("1대로 산성 + 진잠?", fontsize=14, fontweight="bold", loc="left")
H = [Line2D([], [], color="#2E9E5B", lw=5, alpha=0.35, label="트램 2호선"), Line2D([], [], marker="s", ls="", color="#2E9E5B", ms=10, label="트램역"),
     Line2D([], [], color="#2F6FE0", lw=3.5, label="산성 지선"), Line2D([], [], color="#8A3FD1", lw=3.5, label="진잠 지선"),
     Line2D([], [], marker="o", ls="", color=DRT, alpha=0.5, ms=13, label="DRT 대상 마을 (크기 = 노인 수)"), Line2D([], [], color=DRT, lw=2.5, ls="--", label="DRT 이동"),
     Line2D([], [], marker="v", ls="", color="#1D1D1F", ms=9, label="내려 주는 곳")]
fig.legend(handles=H, loc="lower center", ncol=7, fontsize=11.5, frameon=False)
fig.suptitle("남는 버스 2대 → DRT 2대(산성 1 · 진잠 1): 지선으로도 못 닿는 노인 1,199명을 트램으로", fontsize=18, fontweight="bold", x=0.01, ha="left")
fig.savefig(os.path.join(ROOT, "ppt/DRT_구상_지도.png"), facecolor="white"); print("ok")
