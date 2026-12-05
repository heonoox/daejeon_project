# 지선 없이 지금(걷기 또는 기존 버스 한 번) 트램역까지: 동별 노인 중 갈 수 있는 비율과 시간 분포
# 실행: python3 ppt/대화_분석/동별_트램접근_지금.py → ppt/대화_분석/동별_트램접근_지금.json
import json, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
src = open(os.path.join(ROOT, "ppt/feeder_life.py")).read(); L = {"__file__": os.path.join(ROOT, "ppt/feeder_life.py")}
exec(src[:src.index("def plan(")], L)
out = {}
for dong in ("석교동", "산성동", "진잠동"):
    g = L["dong"][dong]["geometry"]; rows = []
    for oa in L["R"]["oas"]:
        e = oa["properties"]["elderlyPop"] or 0; c = L["centroid"](oa["geometry"])
        if e and L["inside"](c[0], c[1], g): T, need = L["t0"](c); rows.append((e, T, need))
    E = sum(e for e, _, _ in rows)
    out[dong] = dict(노인=round(E), 못감=round(sum(e for e, _, n in rows if n)),
                     **{f"{m}분_안": round(100 * sum(e for e, T, n in rows if not n and T <= m) / E) for m in (20, 30, 40)})
    assert E > 0
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/동별_트램접근_지금.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
