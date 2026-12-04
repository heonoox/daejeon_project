"""감차안 확정: 어떤 노선 배차를 몇 분 늘려 버스 몇 대를 가져오나 (한 숫자로).
  대수 = route_buses.py와 같은 식(대전 시내버스 113개 노선 합계가 운행 1,030대에 맞는 식)
  실행: python3 ppt/cut_plan.py  -> ppt/감차안_확정.md
"""
import os, runpy
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
rb = runpy.run_path(os.path.join(ROOT, "ppt/route_buses.py"), run_name="rb")   # need, L, city 재사용 (md도 다시 씀)
need, L, city = rb["need"], rb["L"], rb["city"]
by = {r["routeNo"]: r for r in city}
CAND = ["102", "201", "605", "106"]   # 트램 겹침 간선 중 버스가 많이 나오는 순 (배차_늘림폭_비교.md)
row = lambda no, dh: (need(by[no], by[no]["intervalMin"], L), need(by[no], by[no]["intervalMin"] + dh, L))
PLANS = {"A. 102·201·605 +2분": {"102": 2, "201": 2, "605": 2}, "B. 102·201 +2분 (605 그대로)": {"102": 2, "201": 2},
         "C. 102·201·605·106 +1분": {n: 1 for n in CAND}, "D. 102·201·605·106 +2분": {n: 2 for n in CAND}}
tot = {k: sum(a - b for a, b in (row(n, d) for n, d in p.items())) for k, p in PLANS.items()}
assert tot["B. 102·201 +2분 (605 그대로)"] >= 12   # 지선 12대(동마다 4대 x 3)

md = ["# 감차안 확정 — 노선·배차·가져오는 버스 (한 숫자)", "",
      f"- 버스 대수 = 올림((편도 운행시간 × 2 + 회차 휴식 {L}분) ÷ (평일 배차 − 2분)). 대전 시내버스 113개 노선 합계 {sum(need(r, r['intervalMin'], L) for r in city):,}대 = 운행 1,030대(보유 1,094 − 예비 64)에 맞춘 식 (`ppt/route_buses.py`)",
      "- 세종·청주·계룡 연계 노선(28개)은 빼고 대전 노선만 썼다. 노선별 값은 ±2~3대 틀릴 수 있다(합계는 맞음).", "",
      "## 노선별", "| 노선 | 지금 배차 | 지금 대수 | +1분 → 대수 (가져옴) | +2분 → 대수 (가져옴) |", "|---|---|---|---|---|"]
for n in CAND:
    a, b1 = row(n, 1); _, b2 = row(n, 2); h = by[n]["intervalMin"]
    md.append(f"| {n} | {h}분 | {a}대 | {h + 1}분 → {b1}대 (**{a - b1}**) | {h + 2}분 → {b2}대 (**{a - b2}**) |")
md += ["", "## 조합 (지선 12대 필요)", "| 안 | 가져오는 버스 | 지선 12대 뒤 남음 |", "|---|---|---|"]
md += [f"| {k} | **{v}대** | {v - 12}대 |" for k, v in tot.items()]
open(os.path.join(ROOT, "ppt/감차안_확정.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
