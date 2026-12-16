"""지선 최종안 3개 지도(발표용). 입력: ppt/feeder_final_result.json(동마다 점수가 가장 큰 모양)  출력: ppt/지선_최종_노선도.png
실행: python3 ppt/feeder_final_map.py"""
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
import sys
B644 = sys.argv[1:] == ["644"]   # 석교 6 · 산성 4 · 진잠 4안: 석교는 feeder_final_only_result.json, 정류장 이름 모두 표시
res = J("ppt/feeder_final_result.json")
if B644: res["석교동"] = J("ppt/feeder_final_only_result.json")["석교동"]
DONG = {f["properties"]["dong"]: f for f in J("public/data/population/daejeon_elderly_dong_gu.json")["dong"]["features"]}
TRAM = [(f["geometry"]["coordinates"], f["properties"]["name"]) for f in J("public/data/tram/daejeon_tram_stations.geojson")["features"]]
TLINE = [v["line"] for v in J("public/data/tram/daejeon_tram_line_shape.json").values()]
STOP = {}
for f in J("public/data/bus/bus_stops.geojson")["features"]: STOP.setdefault(f["properties"]["name"], f["geometry"]["coordinates"])
COL = {"석교동": "#E8422E", "산성동": "#2F6FE0", "진잠동": "#8A3FD1"}
FCOL = {"병원": ("#D62828", "+"), "복지관": ("#F4A300", "o"), "시장": ("#2A9D8F", "D")}
fig, axs = plt.subplots(1, 3, figsize=(21, 8.6), dpi=150)
for ax, (name, rows) in zip(axs, res.items()):
    shape, r = max(rows.items(), key=lambda t: t[1]["점수"]); c = COL[name]
    pts = r["경로"]; xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; pad = 0.007
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    g = DONG[name]["geometry"]
    for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
        ax.fill(*zip(*poly[0]), color="#F4F4F6", ec="#A0A0A8", lw=1.2, zorder=0)
    ax.text(*min(poly[0], key=lambda p: abs(p[0] - (x0 + x1) / 2) + abs(p[1] - y0)), "", zorder=0)
    for ln in TLINE: ax.plot(*zip(*ln), color="#2E9E5B", lw=5, alpha=0.35, zorder=1, solid_capstyle="round")
    ax.plot(*zip(*pts), color=c, lw=4, zorder=3, solid_capstyle="round")
    if shape.startswith("원형"):   # 한 방향: 진행 방향 화살표
        for k in range(1, 6):
            i = int(len(pts) * k / 6); a, b = pts[i - 1], pts[min(i + 3, len(pts) - 1)]
            ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color=c, lw=2, mutation_scale=26), zorder=4)
    seq = [n for i, n in enumerate(r["정류장"]) if n not in r["정류장"][i + 1:]]   # 같은 정류장을 두 번 지나면 나중 순서로 번호
    OFF = [((7, -4), "left"), ((-7, -4), "right"), ((7, -13), "left"), ((-7, 6), "right")]
    for j, n in enumerate(seq):
        if n in STOP and x0 < STOP[n][0] < x1 and y0 < STOP[n][1] < y1:
            ax.scatter(*STOP[n], s=34, color="white", ec=c, lw=1.8, zorder=5)
            if B644: ax.annotate(f"{j + 1} {n.split('(')[0]}", STOP[n], xytext=OFF[j % 4][0], ha=OFF[j % 4][1],
                                 textcoords="offset points", fontsize=8.5, color="#333", zorder=8, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.8))
    for k, (fc, mk) in FCOL.items():
        for n in r["경유시설"].get(k, []):
            if n in STOP: ax.scatter(STOP[n][0] + 0.0004 * list(FCOL).index(k), STOP[n][1] + 0.0006, s=70, marker=mk, color=fc, lw=2 if mk == "+" else 0.8, zorder=6)
    for p, n in TRAM:
        if x0 < p[0] < x1 and y0 < p[1] < y1:
            ax.scatter(*p, s=170, marker="s", color="#2E9E5B", ec="white", lw=1.5, zorder=7)
            ax.annotate(n.split("(")[0] + "역", p, xytext=(7, 12) if B644 else (7, 7), textcoords="offset points", fontsize=11, color="#1F7A44", fontweight="bold", zorder=8)
    for w in ([] if B644 else r["경유"]):
        n = w.replace(" (트램역)", "")
        if "(트램역)" in w or n not in STOP: continue
        ax.annotate(n, STOP[n], xytext=(8, -14), textcoords="offset points", fontsize=11, color="#1D1D1F", fontweight="bold", zorder=8,
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=c, lw=1))
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect(1 / math.cos(math.radians(36.3))); ax.axis("off")
    kind = "한 방향 원형" if shape == "원형" else "선 (같은 길 왕복)"
    route = " → ".join(w.split("(")[0].strip() + ("역" if "(트램역)" in w else "") for w in r["경유"])
    ax.set_title(f"{name[:2]} 지선 · 버스 {6 if name == '석교동' else 4}대 · {kind}\n{route}" if B644 else f"{name[:2]} 지선 · {kind}\n{route}", fontsize=14, fontweight="bold", loc="left", color=c)
    kf = r["목적지별_빨라지는_노인"]
    info = (f"{r['도로길이_km']} km · {r['배차']}분 배차 · 정류장 {len(set(r['정류장']))}곳\n"
            f"빨라지는 노인 {r['더빨라진_노인']:,}명 (1명당 {r['노인1명당_줄어든_분']}분)\n"
            + " · ".join(f"{k} {v:,}" for k, v in sorted(kf.items(), key=lambda t: -t[1]))
            + (f"\n트램에 새로 닿는 노인 {r['꼭필요노인_덮음']:,}명" if r["꼭필요노인_덮음"] else ""))
    ax.text(0.02, 0.02, info, transform=ax.transAxes, fontsize=11.5, va="bottom", zorder=9, bbox=dict(boxstyle="round,pad=0.5", fc="white", ec="#CCCCCC"))
from matplotlib.lines import Line2D
H = [Line2D([], [], color="#2E9E5B", lw=5, alpha=0.35, label="트램 2호선"), Line2D([], [], marker="s", ls="", color="#2E9E5B", ms=11, label="트램역"),
     Line2D([], [], marker="o", ls="", mfc="white", mec="#555", ms=7, label="지나는 기존 정류장"),
     Line2D([], [], marker="+", ls="", color="#D62828", ms=11, mew=2, label="병원 앞"), Line2D([], [], marker="o", ls="", color="#F4A300", ms=9, label="복지관 앞"),
     Line2D([], [], marker="D", ls="", color="#2A9D8F", ms=8, label="시장 앞")]
fig.legend(handles=H, loc="lower center", ncol=6, fontsize=12, frameon=False)
tot = sum(max(v.values(), key=lambda t: t["점수"])["더빨라진_노인"] for v in res.values())
fig.suptitle(("버스 14대(석교 6 · 산성 4 · 진잠 4), 모두 8분 배차 — " if B644 else "링앤스포크 지선 3개 — ") + f"트램역·생활시설에 지금보다 빨리 가는 노인 {tot:,}명", fontsize=19, fontweight="bold", x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.05, 1, 0.95)); fig.savefig(os.path.join(ROOT, "ppt/지선_최종_노선도_644.png" if B644 else "ppt/지선_최종_노선도.png"), facecolor="white")
print("ok")
