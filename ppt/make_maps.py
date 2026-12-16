"""문제제기 PPT용 지도 2장. 실행: python3 ppt/make_maps.py (저장소 루트, matplotlib 필요)
  ppt/img/map_overlap.png : 트램 2호선 + 102·605번, 트램 300 m 안 정류장 강조
  ppt/img/map_elderly.png : 동별 노인 비율 + 트램·지하철역 692 m 원 + 대상 3개 동
"""
import json, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
OUT = os.path.join(ROOT, "ppt/img")
os.makedirs(OUT, exist_ok=True)
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"

LAT0 = 36.35
KX = 111320 * math.cos(math.radians(LAT0))
KY = 110540
xy = lambda p: ((p[0] - 127.38) * KX, (p[1] - LAT0) * KY)  # 경위도 -> m (대전 범위에서 충분)

dongs = J("public/data/population/daejeon_elderly_dong_gu.json")["dong"]["features"]
tram_f = sorted(J("public/data/tram/daejeon_tram_stations.geojson")["features"], key=lambda f: f["properties"]["stationId"])
sub_f = J("public/data/subway/daejeon_subway_stations.geojson")["features"]
seqs = J("public/data/bus/bus_route_stops.json")
TARGET = ("산성동", "내동", "진잠동")


def rings(g):
    return [g["coordinates"][0]] if g["type"] == "Polygon" else [p[0] for p in g["coordinates"]]


def base(ax, fill=None, view=(-17000, 14000, -14500, 15000)):
    for f in dongs:
        for r in rings(f["geometry"]):
            ax.add_patch(Polygon([xy(p) for p in r], closed=True, facecolor=fill(f) if fill else "#F1F3F5", edgecolor="white", lw=0.6))
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(view[0], view[1]); ax.set_ylim(view[2], view[3])


def seg_d(p, a, b):
    ax_, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax_, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax_) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax_ - t * dx, py - ay - t * dy)


# 트램 선형 근사: 본선 201~240 순환 + 지선(241~245)은 갈라지는 역에서 이어 그림
main = [xy(f["geometry"]["coordinates"]) for f in tram_f if f["properties"]["lineType"] == "본선"]
main_line = main + [main[0]]
branch = {}
for f in tram_f:
    lt = f["properties"]["lineType"]
    if lt != "본선":
        branch.setdefault(lt, []).append(xy(f["geometry"]["coordinates"]))
branch_lines = []
for pts in branch.values():
    start = min(main, key=lambda m: math.dist(m, pts[0]))
    chain, rest = [start], pts[:]
    while rest:  # 가장 가까운 역부터 차례로 잇기
        nxt = min(rest, key=lambda q: math.dist(chain[-1], q)); chain.append(nxt); rest.remove(nxt)
    branch_lines.append(chain)
tram_segs = [(l[i], l[i + 1]) for l in [main_line] + branch_lines for i in range(len(l) - 1)]

# --- 지도 1: 겹침 ---
fig, ax = plt.subplots(figsize=(7, 5.2), dpi=200)
base(ax, view=(-14000, 9000, -9000, 6000))
for l in [main_line] + branch_lines:
    ax.plot(*zip(*l), color="#12355B", lw=4.5, solid_capstyle="round", zorder=3)
share = {}
for rid, name, col in [("30300037", "102번", "#1F6F8B"), ("30300072", "605번", "#2E8B57")]:
    pts = [xy((s["lng"], s["lat"])) for s in seqs[rid]]
    ax.plot(*zip(*pts), color=col, lw=1.8, zorder=4, label=name)
    near = [p for p in pts if min(seg_d(p, a, b) for a, b in tram_segs) <= 300]
    share[name] = round(100 * len(near) / len(pts))
    ax.scatter(*zip(*near), s=22, color="#F2C14E", edgecolor="#B8860B", lw=0.6, zorder=5)
ax.plot([], [], color="#12355B", lw=4.5, label="트램 2호선")
ax.scatter([], [], s=22, color="#F2C14E", edgecolor="#B8860B", label="트램 300 m 안 정류장")
ax.legend(loc="lower right", fontsize=10, frameon=True, framealpha=0.9, edgecolor="none")
fig.savefig(os.path.join(OUT, "map_overlap.png"), bbox_inches="tight", pad_inches=0.05, transparent=True)
print("트램 300 m 안 정류장 비율(근사):", share)

# --- 지도 2: 노인 비율 + 역 692 m ---
BINS = [(15, "#FFF3E0"), (20, "#FDD9A8"), (25, "#F8AE62"), (30, "#E8832A"), (999, "#B9561A")]
ratio = lambda f: 100 * f["properties"]["e"] / f["properties"]["t"]
fig, ax = plt.subplots(figsize=(7, 6.6), dpi=200)
base(ax, lambda f: next(c for lim, c in BINS if ratio(f) < lim))
for f in tram_f + sub_f:
    ax.add_patch(Circle(xy(f["geometry"]["coordinates"]), 692, facecolor="#1F6F8B", alpha=0.18, edgecolor="none", zorder=3))
ax.scatter(*zip(*[xy(f["geometry"]["coordinates"]) for f in tram_f]), s=6, color="#12355B", zorder=4)
ax.scatter(*zip(*[xy(f["geometry"]["coordinates"]) for f in sub_f]), s=6, color="#555555", marker="s", zorder=4)
for f in dongs:
    if f["properties"]["dong"] in TARGET:
        for r in rings(f["geometry"]):
            pts = [xy(p) for p in r]
            ax.add_patch(Polygon(pts, closed=True, fill=False, edgecolor="#C0392B", lw=2.4, zorder=6))
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
        off = (-2600, 2400) if f["properties"]["dong"] == "내동" else (0, 0)  # 내동은 작아서 이름표를 밖에 둠
        ax.annotate(f["properties"]["dong"], (cx, cy), (cx + off[0], cy + off[1]), fontsize=11, weight="bold", color="#C0392B", ha="center", va="center", zorder=7,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9),
                    arrowprops=dict(arrowstyle="-", color="#C0392B", lw=1.2) if off != (0, 0) else None)
for (lim, c), lab in zip(BINS, ["15% 미만", "15~20%", "20~25%", "25~30%", "30% 이상"]):
    ax.scatter([], [], marker="s", s=60, color=c, label=lab)
ax.scatter([], [], s=80, color="#1F6F8B", alpha=0.3, label="역 692 m (트램·지하철)")
ax.legend(loc="upper left", fontsize=9, frameon=True, framealpha=0.9, edgecolor="none", title="65세 이상 비율", title_fontsize=9)
fig.savefig(os.path.join(OUT, "map_elderly.png"), bbox_inches="tight", pad_inches=0.05, transparent=True)
print("saved", OUT)
