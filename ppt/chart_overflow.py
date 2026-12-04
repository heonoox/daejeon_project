"""미리캔버스용 5장 그래프: 추천안 감차 뒤 정원 때문에 못 타는 사람 (605·706 쌓은 막대, 201·106은 0명).
입력: ppt/overflow_plan_result.json   출력: ppt/그래프_5장_넘침.png   실행: python3 ppt/chart_overflow.py
"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
o = json.load(open(os.path.join(ROOT, "ppt/overflow_plan_result.json")))
plt.rcParams["font.family"] = [f.name for f in fm.fontManager.ttflist if "WenQuanYi Zen Hei" in f.name][:1] or ["sans-serif"]
K = ["지금_다음버스만", "감차_다음버스만", "감차_근처노선"]
X = ["지금", "줄인 뒤\n다음 버스만 기다리면", "줄인 뒤\n근처 노선까지 타면"]
S = [("605", "#2a6bb5"), ("706", "#e5432d")]   # validate_palette.js 통과
v = {no: [round(o[no]["결과"][k]["못탄_횟수"]) for k in K] for no, _ in S}
assert all(round(o[n]["결과"][k]["못탄_횟수"]) == 0 for n in ("201", "106") for k in K)
INK, MUTED = "#1f1f1f", "#6b6b6b"
fig, ax = plt.subplots(figsize=(9.6, 6.0), dpi=200)
bot = [0] * 3
for no, c in S:
    ax.bar(range(3), v[no], 0.5, bottom=bot, color=c, edgecolor="white", linewidth=2, label=f"{no}번 ({o[no]['배차']})")
    for i, y in enumerate(v[no]):
        if y >= 60: ax.text(i, bot[i] + y / 2, f"{y:,}", ha="center", va="center", color="white", fontsize=13, fontweight="bold")
    bot = [b + y for b, y in zip(bot, v[no])]
TOT = [round(sum(o[n]["결과"][k]["못탄_횟수"] for n in o)) for k in K]   # 합계는 반올림 전 값으로 (표의 139명과 같게)
for i, t in enumerate(bot):
    ax.text(i, t + 14, f"{TOT[i]:,}명", ha="center", va="bottom", color=INK, fontsize=22 if i == 2 else 17, fontweight="bold")
ax.set_xticks(range(3), X, fontsize=13, color=INK)
ax.set_ylim(0, max(bot) * 1.22); ax.set_yticks([])
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#bdbdbd"); ax.tick_params(axis="x", length=0, pad=8)
ax.legend(loc="upper left", frameon=False, fontsize=12, ncol=2, labelcolor=INK)
ax.set_title("정원 57명 때문에 못 탄 사람 (05~12시 누적)", loc="left", fontsize=15, color=INK, fontweight="bold", pad=14)
fig.text(0.02, 0.015, "201번(8→9분)·106번(11→13분)은 세 경우 모두 0명  ·  트램으로 옮겨 타는 사람 0명, 노인 0.7 m/s", fontsize=11, color=MUTED)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(os.path.join(ROOT, "ppt/그래프_5장_넘침.png"), facecolor="white")
assert TOT == [37, 638, 139], TOT
print(TOT)
