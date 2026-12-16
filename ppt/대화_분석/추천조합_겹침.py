# 추천 조합(석교 방사형 · 산성 1안 · 진잠 원형)이 기존 노선과 얼마나 겹치나: 노선 길이 중 기존 노선 길 25 m 안 비율(feeder_jinjam.py overlap과 같은 식)
# 입력: ppt/feeder_shapes_result.json(석교·진잠 경로), 산성 1안은 ppt/feeder_life_result.json 정류장을 도로로 이음   실행: python3 ppt/대화_분석/추천조합_겹침.py
import json, math, os
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
src = open(os.path.join(ROOT, "ppt/feeder_road_stops.py")).read(); N = {"__file__": os.path.join(ROOT, "ppt/feeder_road_stops.py")}
exec(src[:src.index('r = J("ppt/feeder_life_result.json")')], N); d, path = N["d"], N["path"]
routes = {r["routeId"]: r for r in J("public/data/bus/bus_route_list.json")["routes"]}
KIND = {"4": "지선", "2": "간선", "1": "급행", "5": "마을", "3": "간선", "6": "마을", "7": "외곽", "8": "외곽", "9": "외곽"}
GRID = defaultdict(set)
for f in J("public/data/bus/bus_route_lines.geojson")["features"]:
    co = f["geometry"]["coordinates"]
    for a, b in zip(co, co[1:]):
        k = max(1, int(d(a, b) // 15))
        for i in range(k + 1): GRID[(int((a[0] + (b[0] - a[0]) * i / k) / 0.0003), int((a[1] + (b[1] - a[1]) * i / k) / 0.0003))].add(f["properties"]["routeId"])
def overlap(pts):
    share, tot, anyl = defaultdict(float), 0.0, 0.0
    for a, b in zip(pts, pts[1:]):
        L = d(a, b); tot += L; m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); gx, gy = int(m[0] / 0.0003), int(m[1] / 0.0003)
        rs = set().union(*(GRID[(gx + i, gy + j)] for i in (-1, 0, 1) for j in (-1, 0, 1)))
        fe = {r for r in rs if routes.get(r, {}).get("routeType") == "4"}
        for r in rs: share[r] += L
        anyl += L if rs else 0
        share["_지선아무거나"] += L if fe else 0
    return tot, {k: v / tot for k, v in share.items()}, anyl / tot
S = J("ppt/feeder_shapes_result.json"); life = {x["동"]: x for x in J("ppt/feeder_life_result.json")["지선"]}
TRAM = {f["properties"]["name"]: tuple(f["geometry"]["coordinates"]) for f in J("public/data/tram/daejeon_tram_stations.geojson")["features"]}
st = [tuple(s["좌표"]) for s in life["산성동"]["정류장"]] + [TRAM[life["산성동"]["종점"]]]
sanseong = [q for a, b in zip(st, st[1:]) for q in path(a, b)[1]]
out = {}
for name, pts in [("석교동 방사형", S["석교동"]["방사형"]["경로"]), ("산성동 1안", sanseong), ("진잠동 원형", S["진잠동"]["원형"]["경로"])]:
    tot, sh, anyr = overlap(pts)
    top = [(routes[r]["routeNo"], KIND.get(routes[r]["routeType"], "?"), routes[r]["intervalMin"], round(100 * v)) for r, v in sorted(sh.items(), key=lambda t: -t[1]) if r in routes and v >= 0.2]
    out[name] = dict(길이_km=round(tot / 1000, 1), 아무_노선과_겹침=round(100 * anyr), 지선_아무거나와_겹침=round(100 * sh.get("_지선아무거나", 0)), 노선별=[dict(노선=a, 종류=b, 배차=c, 퍼센트=e) for a, b, c, e in top])
    print(name, out[name])
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/추천조합_겹침.json"), "w"), ensure_ascii=False, indent=1)
