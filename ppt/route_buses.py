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
TYPE = {"1": "급행", "2": "간선", "4": "지선", "5": "마을"}  # shortcut: 노선유형 코드 뜻은 노선번호로 추정(1~4=급행1~4, 3자리=간선, 2자리=지선), 공식 코드표 확인 필요
city = [r for r in R if r["routeType"] in TYPE]
city_total = sum(need(r, r["intervalMin"]) for r in city)
assert len(R) == 141 and len(city) == 111 and city_total < total
L = [f"# 노선별 버스 대수 추정 (141개 노선, 평일)\n",
     f"- 계산: 대수 = 올림(편도 운행시간 × 2 ÷ 배차). 출처: 대전 버스 노선정보 API(`public/data/bus/bus_route_list.json`)",
     f"- API 141개 노선 전체 합계 {total}대. 이 중 급행·간선·지선·마을 유형이 정확히 **111개 노선 → {city_total}대** (대전 시내버스 111개 노선으로 추정)",
     f"  - 나머지 30개 노선(유형 3·6·7·8·9: 1001·B1·M1·1000번대 등, 세종·광역 노선으로 보임) {total - city_total}대",
     f"- 대전시 1,094대(111개 노선, 예비 포함)와 비교하면 {1094 - city_total}대({100 * (1094 - city_total) / 1094:.0f}%) 모자람 → 예비차·회차 휴식·출퇴근 시간 더 짧은 배차가 빠져서 시간표 역산은 실제보다 작게 나온다",
     "- 노선별 공식 대수는 공개 자료에서 찾지 못함(대전시 버스정책과 문의 필요)\n",
     "| 노선 | 유형 | 편도 운행(분) | 배차(분) | 추정 대수 | 배차 +1분 | 배차 +2분 | 트램 300 m 안 정류장 % |", "|---|---|---|---|---|---|---|---|"]
for r in rows:
    h = r["intervalMin"]; n = need(r, h)
    L.append(f"| {r['routeNo']} | {TYPE.get(r['routeType'], '광역 등')} | {r['runTimeMin']} | {h} | {n} | {need(r, h + 1)} ({need(r, h + 1) - n:+d}) | {need(r, h + 2)} ({need(r, h + 2) - n:+d}) | {ov.get(r['routeNo'], '')} |")
open(os.path.join(ROOT, "ppt/노선별_버스대수_추정.md"), "w").write("\n".join(L) + "\n")
print("합계", total, "대전 111개", city_total)
for t, nm in TYPE.items():
    rs = [r for r in R if r["routeType"] == t]; print(nm, len(rs), sum(need(r, r["intervalMin"]) for r in rs)); print("\n".join(L[6:16]))
