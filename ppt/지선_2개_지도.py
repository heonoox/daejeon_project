"""발표용 지도: 대전 전체(동 경계 · 트램 2호선 · 석교·산성 강조 · 지선 2개)와 두 동 확대(정류장 번호).
입력: ppt/feeder_final_77_result.json(석교 6대), ppt/대화_분석/배분비교/산성동:6.json(산성 6대)
출력: ppt/지선_2개_대전지도.png, ppt/지선_2개_확대.png   실행: python3 ppt/지선_2개_지도.py"""
import json, math, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
fd = os.path.expanduser("~/.fonts")
for f in (os.listdir(fd) if os.path.isdir(fd) else []):
    if f.startswith("Pretendard"): fm.fontManager.addfont(os.path.join(fd, f))
plt.rcParams["font.family"] = "Pretendard"
J = lambda p: json.load(open(os.path.join(ROOT, p)))
DONG = J("public/data/population/daejeon_elderly_dong_gu.json")["dong"]["features"]
TRAM = [(f["geometry"]["coordinates"], f["properties"]["name"]) for f in J("public/data/tram/daejeon_tram_stations.geojson")["features"]]
TLINE = [v["line"] for v in J("public/data/tram/daejeon_tram_line_shape.json").values()]
STOP = {}
for f in J("public/data/bus/bus_stops.geojson")["features"]: STOP.setdefault(f["properties"]["name"], f["geometry"]["coordinates"])
R = {"석교동": J("ppt/feeder_final_77_result.json")["석교동"]["방사형"], "산성동": J("ppt/대화_분석/배분비교/산성동:6.json")["산성동"]["방사형"]}
COL = {"석교동": "#E8422E", "산성동": "#2F6FE0"}
ASP = 1 / math.cos(math.radians(36.3))
polys = lambda g: [p[0] for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"])]

def base(ax, lw_dong):
    for f in DONG:
        hit = f["properties"]["dong"] in R
        for p in polys(f["geometry"]):
            ax.fill(*zip(*p), color="#FBD3CC" if hit else "#F1F1F3", ec="#E8422E" if hit else "#C9CBD1", lw=1.2 if hit else lw_dong, zorder=1 if hit else 0)
    for ln in TLINE: ax.plot(*zip(*ln), color="#1D1D1F", lw=3, zorder=2, solid_capstyle="round")
    ax.set_aspect(ASP); ax.axis("off")

# 1) 대전 전체
fig, ax = plt.subplots(figsize=(8, 9), dpi=200)
base(ax, 0.5)
for n, r in R.items(): ax.plot(*zip(*r["경로"]), color=COL[n], lw=3.2, zorder=4, solid_capstyle="round")
for p, _ in TRAM: ax.scatter(*p, s=10, color="white", ec="#1D1D1F", lw=0.8, zorder=3)
for n in R:
    xs, ys = zip(*R[n]["경로"])
    ax.annotate(f"{n} 지선", (sum(xs) / len(xs), sum(ys) / len(ys)), xytext=(60, -30) if n == "석교동" else (-95, -40), textcoords="offset points",
                fontsize=13, fontweight="bold", color=COL[n], arrowprops=dict(arrowstyle="-", color=COL[n], lw=1))
ax.plot([], [], color="#1D1D1F", lw=3, label="트램 2호선"); [ax.plot([], [], color=COL[n], lw=3.2, label=f"{n} 지선 (6대 · 8분)") for n in R]
ax.legend(loc="lower left", frameon=False, fontsize=11)
fig.savefig(os.path.join(ROOT, "ppt/지선_2개_대전지도.png"), bbox_inches="tight", transparent=True); plt.close(fig)

# 2) 두 동 확대: 노선마다 한 칸, 노선 둘레만
d = lambda a, b: math.hypot((a[0] - b[0]) * 89900, (a[1] - b[1]) * 110540)
OFF = [((8, 0), "left"), ((-8, 0), "right")]
FIX = {"산성어린이도서관": ((-8, -12), "right"), "사정교": ((10, 6), "left"), "유천동서대전농협": ((14, -40), "left"), "유천(유천시장)": ((14, 10), "left"), "버드내네거리": ((14, -16), "left")}   # 겹치는 이름표만 옮김
INFO = {"석교동": "대성삼거리 → 보문산공원역\n4.3 km · 정류장 12곳 · 6대 · 8분", "산성동": "보문산교통광장 → 사정교 → 유천역\n4.6 km · 정류장 15곳 · 6대 · 8분"}
def panel(ax, n, r):
    base(ax, 0.8); c = COL[n]
    xs, ys = zip(*r["경로"]); cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    half = max((max(ys) - min(ys)) / 2 + 0.006, (max(xs) - min(xs)) / 2 / ASP * 1.0 + 0.004)   # 정사각형 칸
    x0, x1, y0, y1 = cx - half * ASP * 0.95, cx + half * ASP * 0.95, cy - half, cy + half
    ax.plot(*zip(*r["경로"]), color=c, lw=5, zorder=4, solid_capstyle="round")
    seq = [s for i, s in enumerate(r["정류장"]) if s not in r["정류장"][i + 1:]]
    for j, s in enumerate(seq):
        if s in STOP:
            ax.scatter(*STOP[s], s=60, color="white", ec=c, lw=2, zorder=5)
            ax.annotate(f"{j + 1} {s.split('(')[0]}", STOP[s], xytext=FIX.get(s, OFF[j % 2])[0], ha=FIX.get(s, OFF[j % 2])[1], va="center", textcoords="offset points", fontsize=11, color="#333", zorder=8,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    for p, nm in TRAM:
        if x0 < p[0] < x1 and y0 < p[1] < y1:
            near = min(d(p, q) for q in r["경로"]) <= 400
            ax.scatter(*p, s=200 if near else 90, marker="s", color="#1D1D1F", ec="white", lw=1.5, zorder=7)
            if near: ax.annotate(nm.split("(")[0] + "역", p, xytext=(0, 14), ha="center", textcoords="offset points", fontsize=14, fontweight="bold", color="#1D1D1F", zorder=9,
                                 bbox=dict(boxstyle="round,pad=0.2", fc="#FFE9A8", ec="none"))
    ax.text(0.03, 0.15, f"{n} 지선", transform=ax.transAxes, fontsize=22, fontweight="bold", color=c, va="bottom", zorder=10, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    ax.text(0.03, 0.03, INFO[n], transform=ax.transAxes, fontsize=13, color="#333", va="bottom", zorder=10, bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="none", alpha=0.9))
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
fig, axs = plt.subplots(1, 2, figsize=(18, 9.5), dpi=200)
for ax, (n, r) in zip(axs, R.items()): panel(ax, n, r)
fig.text(0.5, 0.06, "검은 선·■ = 트램 2호선과 역(노선 400 m 안 역만 이름)  ·  분홍 = 대상 동  ·  숫자 = 지선 정류장 순서", ha="center", fontsize=12, color="#666")
fig.savefig(os.path.join(ROOT, "ppt/지선_2개_확대.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)
NOTE = "검은 선·■ = 트램 2호선과 역(노선 400 m 안 역만 이름)  ·  분홍 = 대상 동  ·  숫자 = 지선 정류장 순서"
for n, r in R.items():   # 노선마다 한 장
    fig, ax = plt.subplots(figsize=(10, 10), dpi=200); panel(ax, n, r)
    fig.text(0.5, 0.06, NOTE, ha="center", fontsize=11, color="#666")
    fig.savefig(os.path.join(ROOT, f"ppt/지선_{n[:2]}_확대.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)
print("ok")
