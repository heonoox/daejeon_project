"""1안 전체: 석교 4대 · 산성 5대 · 진잠 5대(방동4통 → 진잠향교 → 대정) 지선을 실제 도로로 잇고, 더 빨라지는 노인·탑승을 같은 식으로 셈.
  석교·산성 정류장은 ppt/feeder_life_result.json, 길은 도로 최단 경로, 효과 식은 feeder_jinjam.py evaluate()와 같음(지나는 기존 정류장 모두 정차). 겹침 = 노선 길이 중 기존 노선 길 25 m 안 비율(20% 이상만).
출력: ppt/feeder_total_road_result.json    실행: python3 ppt/feeder_total_road.py
"""
import json, math, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
src = open(os.path.join(ROOT, "ppt/feeder_jinjam.py")).read(); ns = {"__file__": os.path.join(ROOT, "ppt/feeder_jinjam.py")}
exec(src[:src.index("cands = []")], ns)
L, path, SP, TRAM, d = ns["L"], ns["N"]["path"], ns["SP"], ns["TRAM"], ns["d"]
R, centroid, inside, t0, home, now, DEST = L["R"], L["centroid"], L["inside"], L["t0"], L["home"], L["now"], L["DEST"]
def oas_of(name):
    g = L["dong"][name]["geometry"]; out = []
    for oa in R["oas"]:
        e = oa["properties"]["elderlyPop"] or 0; c = centroid(oa["geometry"])
        if e and inside(c[0], c[1], g):
            T, need = t0(c)
            out.append(dict(c=home(oa["geometry"], c), e=e, pop=oa["properties"]["totalPop"] or 0, need=need, T=dict(트램역=T, **{k: now(c, k) for k in DEST})))
    return out
life = {x["동"]: x for x in json.load(open(os.path.join(ROOT, "ppt/feeder_life_result.json")))["지선"]}
jin = lambda n: min((p for p, m in SP if m == n), key=lambda p: d(p, (127.30, 36.29)))
PLAN = [("석교동", 4, [tuple(s["좌표"]) for s in life["석교동"]["정류장"]], life["석교동"]["종점"]),
        ("산성동", 5, [tuple(s["좌표"]) for s in life["산성동"]["정류장"]], life["산성동"]["종점"]),
        ("진잠동", 5, [jin("방동4통"), jin("진잠향교")], "대정")]
res = []
for name, B, stops, tn in PLAN:
    pts, km = [], 0
    for a, b in zip(stops + [TRAM[tn]], (stops + [TRAM[tn]])[1:]):
        Lm, line = path(a, b); km += Lm / 1000; pts += line
    cycle = 2 * km / 14.4 * 60 + 10; h = next(h for h in (16, 24) if B * h >= cycle)
    ns["oas"] = oas_of(name)
    gain, st, per = ns["evaluate"](pts, km, h)
    ben = sum(q["노인"] for q in per.values())
    res.append(dict(동=name, 버스=B, 종점=tn, 도로길이_km=round(km, 1), 한바퀴_분=round(cycle), 배차=h, 필요버스=math.ceil(cycle / h), 정류장수=len(st),
                    더빨라진_노인=round(ben), 노인1명당_줄어든_분=round(gain / ben, 1) if ben else 0, 꼭필요노인_덮음=round(sum(q["꼭필요"] for q in per.values())),
                    겹침=[dict(노선=ns["routes"][r]["routeNo"], 종류=ns["KIND"].get(ns["routes"][r]["routeType"], "?"), 퍼센트=round(100 * v)) for r, v in sorted(ns["overlap"](pts).items(), key=lambda t: -t[1]) if v >= 0.2 and r in ns["routes"]],
                    트램_하루승차=round(sum(2 * q["트램인구"] * L["RAIL"] for q in per.values())), 생활_하루승차=round(sum(q["생활노인"] * L["LIFE"] for q in per.values()))))
    assert res[-1]["필요버스"] <= B
tot = {k: sum(x[k] for x in res) for k in ("버스", "필요버스", "더빨라진_노인", "꼭필요노인_덮음", "트램_하루승차", "생활_하루승차")}
json.dump(dict(지선=res, 합계=tot), open(os.path.join(ROOT, "ppt/feeder_total_road_result.json"), "w"), ensure_ascii=False, indent=1)
for x in res: print(x)
print(tot)
