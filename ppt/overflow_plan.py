"""감차 추천안(201·106·605·706)에서 정원 57명 때문에 못 타는 사람 (트램 전환 가정 없음).
  overflow.py의 sim()을 그대로 쓴다: 05~12시 평일, 버스 한 대씩, 못 탄 사람은 근처(200 m) 비슷한 경로 노선 → 다음 버스.
  네 노선을 같이 줄인다고 보고(cut), 서로의 빈자리는 새 배차로 계산. 트램으로 옮기는 승객은 0명.
출력: ppt/overflow_plan_result.json, ppt/정원초과_추천안.md     실행: python3 ppt/overflow_plan.py
"""
import contextlib, io, json, os, runpy
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(ROOT, "ppt/overflow.py"))
sim, calibrate, BYNO, CAP = g["sim"], g["calibrate"], g["BYNO"], g["CAP"]
PLAN = {x["노선"]: x["새배차"] for x in json.load(open(os.path.join(ROOT, "ppt/headway_cut_result.json")))["트램겹침후보"]
        if x["노선"] in ("201", "106", "605", "706")}
assert len(PLAN) == 4
out = {}
for no, h2 in PLAN.items():
    h = BYNO[no]["intervalMin"]; sc, real = calibrate(no)
    cut = {o: v for o, v in PLAN.items() if o != no}
    row = {}
    for lab, hh, alt in (("지금_다음버스만", h, None), ("감차_다음버스만", h2, None), ("감차_근처노선", h2, 200)):
        s, _ = sim(no, hh, scale=sc, use_alt=alt, cut=cut if hh != h else None)
        row[lab] = s
    out[no] = dict(배차=f"{h}→{h2}분", 실측최대재차=round(real[0], 1), 결과=row)
    assert row["감차_근처노선"]["못탄_횟수"] <= row["감차_다음버스만"]["못탄_횟수"] + 1e-6
json.dump(out, open(os.path.join(ROOT, "ppt/overflow_plan_result.json"), "w"), ensure_ascii=False, indent=1)

f = lambda v: f"{v:,.0f}"
md = ["# 감차 추천안(201·106·605·706, 14대)에서 정원 때문에 못 타는 사람", "",
      "계산: `ppt/overflow_plan.py` (`ppt/overflow.py`의 같은 모형). 05~12시 평일, 정원 57명, 노인 0.7 m/s. **트램으로 옮기는 승객 0명.**",
      "- 못 탄 사람은 근처(200 m) 정류장의 비슷한 경로 노선에 빈자리가 있으면 그 버스, 없으면 다음 버스를 기다린다.",
      "- 네 노선을 같이 줄인다고 보고 서로의 빈자리는 새 배차로 계산했다.", "",
      "| 노선 | 배차 | 05~12시 승객 | 지금 못 탐 | 감차 뒤 다음 버스만 | 감차 뒤 근처 노선까지 | 다른 노선으로 | 추가 대기 (사람·분) |", "|---|---|---|---|---|---|---|---|"]
T = {k: 0.0 for k in ("승객", "지금", "다음", "근처", "다른", "대기")}
for no, o in out.items():
    a, b, c = (o["결과"][k] for k in ("지금_다음버스만", "감차_다음버스만", "감차_근처노선"))
    md.append(f"| {no} | {o['배차']} | {f(c['승객'])} | {f(a['못탄_횟수'])} | {f(b['못탄_횟수'])} | **{f(c['못탄_횟수'])}** | {f(c['다른노선'])} | {f(c['추가대기_분'])} |")
    for k, v in zip(T, (c["승객"], a["못탄_횟수"], b["못탄_횟수"], c["못탄_횟수"], c["다른노선"], c["추가대기_분"])): T[k] += v
md.append(f"| **합계** | | {f(T['승객'])} | {f(T['지금'])} | {f(T['다음'])} | **{f(T['근처'])}** | {f(T['다른'])} | {f(T['대기'])} |")
md += ["", f"- 네 노선 05~12시 승객 {f(T['승객'])}명 중 감차 뒤 근처 노선까지 써도 못 타는 사람 {f(T['근처'])}명 = **{100 * T['근처'] / T['승객']:.1f}%**",
       "- '못 탐'은 정원 때문에 한 번 남겨진 횟수(두 번 남겨지면 2). 수요가 한 시간 안에 고르게 온다고 봐서 실제 출근 몇 분에 몰리면 더 많을 수 있다.",
       "- 예전 분석(102·605 팀 원안, 트램까지)은 `ppt/정원초과_다음버스_분석.md`에 그대로 있다."]
open(os.path.join(ROOT, "ppt/정원초과_추천안.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
