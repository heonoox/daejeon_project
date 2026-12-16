"""진행방향 '교차검증' 칸 그림: 정적·동적 두 선이 같은 방향으로 내려가면 ✓ (개념도, 결과 수치 아님).
출력: ppt/img/crosscheck.png    실행: python3 ppt/make_crosscheck_img.py
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
ax.set_xlim(0, 16); ax.set_ylim(0, 9); ax.axis("off")
ax.add_patch(FancyBboxPatch((0.3, 0.3), 15.4, 8.4, boxstyle="round,pad=0,rounding_size=0.5", fc="#F4F7FA", ec="none"))
xs = [2.2, 5.6, 9.0]
for ys, col, name, lx in (([6.4, 4.7, 3.3], "#1F6F8B", "정적 분석", 2.0), ([5.8, 4.2, 2.6], "#2E8B57", "동적 분석", 6.0)):
    ax.plot(xs, ys, color=col, lw=9, solid_capstyle="round", zorder=3)
    ax.scatter(xs, ys, s=700, color=col, zorder=4, edgecolors="white", linewidths=4)
    ax.scatter([lx], [7.9], s=500, color=col); ax.text(lx + 0.45, 7.9, name, fontsize=32, color=col, va="center")
for x, t in zip(xs, ["①", "②", "③"]):
    ax.text(x, 1.3, t, fontsize=40, ha="center", va="center", color="#6B7A89")
ax.text(0.9, 4.6, "노인 이동시간", fontsize=26, rotation=90, ha="center", va="center", color="#6B7A89")
ax.add_patch(Circle((13.2, 5.0), 1.6, color="#12355B", zorder=5))
ax.plot([12.45, 13.0, 14.0], [5.1, 4.45, 5.75], color="white", lw=16, solid_capstyle="round", solid_joinstyle="round", zorder=6)
ax.text(13.2, 2.6, "같은 방향", fontsize=34, ha="center", color="#12355B", fontweight="bold")
out = os.path.join(ROOT, "ppt/img/crosscheck.png")
fig.savefig(out, bbox_inches="tight", pad_inches=0)
print("saved", out)
