"""진행방향 '교차검증' 칸 그림: 정적·동적 분석 벤다이어그램, 겹치는 곳 = 결론 (개념도).
출력: ppt/img/crosscheck_venn.png    실행: python3 ppt/make_venn_img.py
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
ax.set_xlim(0, 16); ax.set_ylim(0, 9); ax.set_aspect("equal"); ax.axis("off")
ax.add_patch(FancyBboxPatch((0.3, 0.3), 15.4, 8.4, boxstyle="round,pad=0,rounding_size=0.5", fc="#F4F7FA", ec="none"))
R = 3.3
for x, col in ((6.2, "#1F6F8B"), (9.8, "#2E8B57")):
    ax.add_patch(Circle((x, 4.5), R, fc=col, alpha=0.28, ec=col, lw=5))
ax.text(4.5, 4.5, "정적\n분석", fontsize=44, ha="center", va="center", color="#1F6F8B", linespacing=1.3)
ax.text(11.5, 4.5, "동적\n분석", fontsize=44, ha="center", va="center", color="#2E8B57", linespacing=1.3)
ax.text(8.0, 4.5, "결론", fontsize=48, ha="center", va="center", color="#12355B")
fig.savefig(os.path.join(ROOT, "ppt/img/crosscheck_venn.png"), bbox_inches="tight", pad_inches=0)
print("saved ppt/img/crosscheck_venn.png")
