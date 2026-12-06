# 최종 지선(석교 6 · 산성 4 · 진잠 4)이 서는 정류장에서 지금 버스를 타는 사람(평일, route_stop_ridership 실측)과 겹치는 기존 지선 몫
# 실행: python3 ppt/대화_분석/지선_구간수요.py → ppt/대화_분석/지선_구간수요.json
import json, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
f, a = J("ppt/feeder_final_result.json"), J("ppt/feeder_final_only_result.json")
R = {"석교동": max(a["석교동"].values(), key=lambda x: x["점수"]), "산성동": max(f["산성동"].values(), key=lambda x: x["점수"]), "진잠동": max(f["진잠동"].values(), key=lambda x: x["점수"])}
rs = J("public/data/bus/route_stop_ridership.json")["routes"]
routes = {r["routeId"]: r for r in J("public/data/bus/bus_route_list.json")["routes"]}
DAY = [f"{h:02d}:00" for h in range(10, 16)]
out = {}
for dong, r in R.items():
    names = set(r["정류장"]); by = {}
    for rid, x in rs.items():
        b = bd = 0.0
        for s in x["stops"].values():
            if s["name"] not in names: continue
            w = s["byDay"].get("평일", {}); b += sum(v["board"] for v in w.values()); bd += sum(w.get(h, {}).get("board", 0) for h in DAY)
        if b: ri = routes.get(rid, {}); by[x["routeNo"]] = dict(종류=ri.get("routeType"), 배차=ri.get("intervalMin"), 하루=round(b), 낮=round(bd))
    out[dong] = dict(하루_승차=sum(v["하루"] for v in by.values()), 낮_승차=sum(v["낮"] for v in by.values()),
                     지선_몫=sum(v["하루"] for v in by.values() if v["종류"] == "4"), 노선별=dict(sorted(by.items(), key=lambda t: -t[1]["하루"])[:8]))
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/지선_구간수요.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
