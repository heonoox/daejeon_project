"""노선별 필요 버스 대수 추정 (공식 노선별 대수 자료가 없어 시간표로 역산).
  대수 = 올림(운행시간 x 2 ÷ 평일 배차). 운행시간(RUN_TM)은 편도 - 버스는 갔다가 돌아와야 다음 배차를 맡으므로 x 2.
  회차 휴식시간·예비차는 넣지 않았다 → 실제 보유 대수보다 조금 작게 나온다.
출력: ppt/노선별_버스대수_추정.md     실행: python3 ppt/route_buses.py
"""
import json, math, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
R = json.load(open(os.path.join(ROOT, "public/data/bus/bus_route_list.json")))["routes"]
ov = {r["노선"]: r["트램300m안_비율"] for r in json.load(open(os.path.join(ROOT, "ppt/route_overlap_result.json")))["노선별"]}
need = lambda r, h: math.ceil(2 * r["runTimeMin"] / h)
rows = sorted(R, key=lambda r: -need(r, r["intervalMin"]))
total = sum(need(r, r["intervalMin"]) for r in R)
assert len(R) == 141 and 900 < total < 1094  # 대전시 발표 1,094대(예비 포함)보다 작아야 맞음
L = [f"# 노선별 버스 대수 추정 (141개 노선, 평일)\n",
     f"- 계산: 대수 = 올림(편도 운행시간 × 2 ÷ 배차). 출처: 대전 버스 노선정보 API(`public/data/bus/bus_route_list.json`)",
     f"- 합계 **{total}대** — 대전시가 말하는 1,094대(예비차 포함)와 비교하면 차이 {1094 - total}대(약 {100 * (1094 - total) / 1094:.0f}%)는 예비차·회차 휴식으로 설명되는 수준",
     "- 회차 휴식·예비차를 빼고 계산해서 실제 보유 대수보다 조금 작다. 노선별 공식 대수는 공개 자료에서 찾지 못함(대전시 버스정책과 문의 필요)\n",
     "| 노선 | 편도 운행(분) | 배차(분) | 추정 대수 | 배차 +1분 | 배차 +2분 | 트램 300 m 안 정류장 % |", "|---|---|---|---|---|---|---|"]
for r in rows:
    h = r["intervalMin"]; n = need(r, h)
    L.append(f"| {r['routeNo']} | {r['runTimeMin']} | {h} | {n} | {need(r, h + 1)} ({need(r, h + 1) - n:+d}) | {need(r, h + 2)} ({need(r, h + 2) - n:+d}) | {ov.get(r['routeNo'], '')} |")
open(os.path.join(ROOT, "ppt/노선별_버스대수_추정.md"), "w").write("\n".join(L) + "\n")
print("합계", total); print("\n".join(L[6:16]))
