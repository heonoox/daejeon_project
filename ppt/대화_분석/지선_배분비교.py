# 감차 14대를 석교·산성에 어떻게 나눌지 비교 (진잠 제외). 동별 노선 탐색 결과를 모아 합침.
# 입력: ppt/대화_분석/배분비교/{동}:{대수}.json  (OBJ=최종 ONLY="{동}:{대수}" python3 ppt/feeder_shapes.py 결과 복사본)
#       ppt/feeder_final_result.json(석교 6대는 ppt/feeder_final_77_result.json과 같음), ppt/feeder_final_seokgyo10_result.json
# 산성 두 노선 = 두 노선 중 하나라도 2분 넘게 빨라지면 빨라짐(집계구별로 합집합). 두 노선 합의 줄어든 분은 못 셈(겹치는 사람 때문).
# 출력: ppt/지선_배분비교.md   실행: python3 ppt/대화_분석/지선_배분비교.py
import itertools, json, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
A = lambda dn, b: J(f"ppt/대화_분석/배분비교/{dn}:{b}.json")[dn]
def R(dn, b, sh): r = A(dn, b)[sh]; return dict(b=b, r=r, 이름=f"{' → '.join(r['경유'])} ({r['도로길이_km']} km, {r['배차']}분)")
def one(x): r = x["r"]; return r["더빨라진_노인"], r["목적지별_빨라지는_노인"].get("트램역", 0), r["줄어든_노인분_합"]
def union(xs):
    who, el = {}, {}
    for x in xs:
        for i, v in x["r"]["집계구별_빨라짐"].items(): who.setdefault(i, set()).update(v); el[i] = x["r"]["집계구_노인"][i]
    return round(sum(el.values())), round(sum(el[i] for i, v in who.items() if "트램역" in v)), None
SG6 = dict(b=6, r=J("ppt/feeder_final_77_result.json")["석교동"]["방사형"]); SG6["이름"] = "대성삼거리 → 보문산공원역 (4.3 km, 8분)"
SG10 = dict(b=10, r=J("ppt/feeder_final_seokgyo10_result.json")["석교동"]["트램2곳"]); SG10["이름"] = "오투그란데아파트 → 대사(충남대병원)역 → 대전역 (8.3 km, 8분)"
SG4 = R("석교동", 4, "방사형")
SS4, SS6, SS7, SS10 = R("산성동", 4, "방사형"), R("산성동", 6, "방사형"), R("산성동", 8, "방사형"), R("산성동", 10, "원형양방향")
SS3 = R("산성동", 3, "방사형")
SS7["b"] = 7   # 8대 탐색에서 나왔지만 7대면 8분 배차가 됨(석교 7·산성 7 탐색과 같은 노선)
plans = [("A안 (지금 추천안)", SG6, [SS4]), ("석교 6 · 산성 6", SG6, [SS6]), ("석교 6 · 산성 두 노선(4 + 3)", SG6, [SS4, SS3]),
         ("석교 6 · 산성 7 (석교 7 · 산성 7과 같음)", SG6, [SS7]), ("석교 10 · 산성 4", SG10, [SS4]), ("석교 4 · 산성 10", SG4, [SS10])]
rows = []
for name, sg, ss in plans:
    a = one(sg); b = one(ss[0]) if len(ss) == 1 else union(ss)
    rows.append(dict(안=name, 버스=sg["b"] + sum(x["b"] for x in ss), 석교=sg["이름"], 산성=" + ".join(x["이름"] for x in ss),
                     빨라짐=a[0] + b[0], 트램=a[1] + b[1], 분=a[2] + b[2] if b[2] is not None else None, 겹침=max([sg["r"]["기존지선_최대겹침"]] + [x["r"]["기존지선_최대겹침"] for x in ss])))
assert rows[0]["트램"] == 7251 and all(r["버스"] <= 14 for r in rows)
md = ["# 지선 버스 배분 비교 — 석교·산성 (진잠 제외)", "", "계산: `python3 ppt/대화_분석/지선_배분비교.py`. 노선은 동마다 버스 대수를 주고 `OBJ=최종 ONLY=동:대수 python3 ppt/feeder_shapes.py`로 다시 탐색한 결과다.",
      "- **빨라지는 노인:** 트램역·병원·복지관·시장 중 하나라도 지금보다 2분 넘게 빨라지는 노인.", "- **트램이 빨라지는 노인:** 그중 트램역까지 빨라지는 노인.",
      "- **줄어든 노인·분:** 노인 × 줄어든 분의 합(60분 넘는 지금 시간은 60분으로 자름). 산성 두 노선 안은 겹치는 사람 때문에 못 셈.", "- 거리는 직선 모형(정류장 사이 직선, 걷기 직선 × 1.3)이다.", "",
      "| 안 | 버스 | 빨라지는 노인 | **트램이 빨라지는 노인** | 줄어든 노인·분 | 트램 1대당 | 기존 지선 최대 겹침 |", "|---|---|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r['안']} | {r['버스']}대 | {r['빨라짐']:,} | **{r['트램']:,}** | {format(r['분'], ',') if r['분'] else '—'} | {round(r['트램'] / r['버스'])} | {r['겹침']}% |")
md += ["", "## 노선", ""] + [f"- **{r['안']}:** 석교 {r['석교']} / 산성 {r['산성']}" for r in rows]
open(os.path.join(ROOT, "ppt/지선_배분비교.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
