"""감차 노선 새로 고르기: 노선별 승객 중 트램으로 대신 갈 수 있는 비율(OD 추정, ppt/tram_shift.py와 같은 방식).
  기존 route_overlap.py(정류장이 트램 선로 300 m 안인 비율)는 '길이 겹치는지'만 봤다면,
  이건 '승객이 트램역 근처에서 타서 다른 트램역 근처에서 내리는지'를 본다.
  감차 시험: 배차 1.5배(102 8→12분과 같은 비율), 가장 붐비는 구간 승객 중 트램 가능 승객이 다 옮긴다고 볼 때 정원(57명) 안인지.
출력: ppt/overlap_od_result.json, ppt/감차노선_OD선정.md     실행: python3 ppt/overlap_od.py
"""
import contextlib, io, json, math, os, runpy
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(ROOT, "ppt/tram_shift.py"))
analyse, L, CAP, RS, OB = g["analyse"], g["L"], g["CAP"], g["RS"], g["OB"]
ov = {r["노선"]: r["트램300m안_비율"] for r in json.load(open(os.path.join(ROOT, "ppt/route_overlap_result.json")))["노선별"]}
need = lambda r, h, Lr, d: math.ceil((2 * r["runTimeMin"] + Lr) / max(h - d, 1))  # route_buses.py와 같은 식
X = 1.5

rows = []
for no, r in L.items():  # 간선 노선만 (L은 routeType 2)
    rid = r["routeId"]
    if rid not in RS or rid not in OB or not r["intervalMin"]:
        continue
    a3, a5 = analyse(no, 300), analyse(no, 500)
    h = r["intervalMin"]; h2 = math.floor(h * X)
    now = a5["실측최대재차"]["명"]; pk = a5["실측최대재차"]["그구간_대체가능비율"] or 0
    after = now * h2 / h * (1 - pk / 100)
    rows.append(dict(노선=no, 배차=h, 평일승객=a5["평일승객_추정"],
                     트램가능_300m=a3["대체가능비율_하루"], 트램가능_500m=a5["대체가능비율_하루"],
                     트램가능승객_500m=a5["트램대체가능"], 정류장_트램선300m안=ov.get(no),
                     최대재차=now, 최대구간=f"{a5['실측최대재차']['시간']} {a5['실측최대재차']['정류장']}", 최대구간_트램가능_500m=pk,
                     새배차=h2, 남는버스=f"{need(r, h, 0, 0) - need(r, h2, 0, 0)}~{need(r, h, 15, 2) - need(r, h2, 15, 2)}",
                     감차후최대재차_다옮기면=round(after, 1), 정원안=after <= CAP))
rows.sort(key=lambda x: -x["트램가능승객_500m"])
assert rows and all(0 <= x["트램가능_300m"] <= x["트램가능_500m"] <= 100 for x in rows)
json.dump(dict(정원=CAP, 배차배수=X, 노선=rows), open(os.path.join(ROOT, "ppt/overlap_od_result.json"), "w"), ensure_ascii=False, indent=1)

md = ["# 감차 노선 새로 고르기 — 승객 기준(OD) 트램 대체 가능 비율\n",
      "계산: `ppt/overlap_od.py` (방법은 `ppt/tram_shift.py`, `ppt/트램전환_혼잡_분석.md`)",
      "- 트램 가능: 탄 정류장·내린 정류장이 모두 트램역 반경 안이고 서로 다른 역 (평일 실측 승하차로 OD 추정)",
      f"- 감차 시험: 배차 ×{X}, 가장 붐비는 구간(08시 실측)에서 트램역 500 m 안 승객이 다 옮긴다고 볼 때 버스 1대 재차가 정원 {CAP}명 안인지 (최대치)",
      "- 남는 버스: 최소(시간표만) ~ 추정(출퇴근 −2분, 회차 15분)",
      "- 간선 노선만, 트램 가능 승객 수(500 m) 순\n",
      "| 노선 | 배차 | 평일 승객 | 트램 가능 300 m | 500 m (명) | 정류장 트램선 300 m 안 | 가장 붐비는 곳 | 그 구간 트램 가능 | 배차 ×1.5 | 남는 버스 | 감차 후 1대 | 정원 안 |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for x in rows[:25]:
    md.append(f"| {x['노선']} | {x['배차']}분 | {x['평일승객']:,} | {x['트램가능_300m']}% | {x['트램가능_500m']}% ({x['트램가능승객_500m']:,}) | {x['정류장_트램선300m안']}% | {x['최대구간']} ({x['최대재차']}명) | {x['최대구간_트램가능_500m']}% | {x['새배차']}분 | {x['남는버스']} | {x['감차후최대재차_다옮기면']}명 | {'O' if x['정원안'] else 'X'} |")
open(os.path.join(ROOT, "ppt/감차노선_OD선정.md"), "w").write("\n".join(md) + "\n")
print(len(rows), "개 노선"); print("\n".join(md[7:27]))
