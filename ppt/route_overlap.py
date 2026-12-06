"""문제제기 '제약'용: 대전 시내버스 노선마다 정류장 중 트램 선로 300 m 안 비율.
트램 선로 = 정거장을 순서대로 이은 선(본선 순환 + 연축·진잠지선), make_maps.py / make_map_far.py와 같은 방식.
실행: python3 ppt/route_overlap.py -> ppt/route_overlap_result.json
"""
import json, math, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
KX, KY = 111320 * math.cos(math.radians(36.35)), 110540
xy = lambda p: ((p[0] - 127.38) * KX, (p[1] - 36.35) * KY)


def seg_d(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = 0 if dx == dy == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


tram = sorted(J("public/data/tram/daejeon_tram_stations.geojson")["features"], key=lambda f: f["properties"]["stationId"])
main = [xy(f["geometry"]["coordinates"]) for f in tram if f["properties"]["lineType"] == "본선"]
lines = [main + [main[0]]]
for lt in ("연축지선", "진잠지선"):
    rest = [xy(f["geometry"]["coordinates"]) for f in tram if f["properties"]["lineType"] == lt]
    chain = [min(main, key=lambda m: math.dist(m, rest[0]))]
    while rest:
        nxt = min(rest, key=lambda q: math.dist(chain[-1], q)); chain.append(nxt); rest.remove(nxt)
    lines.append(chain)
segs = [(l[i], l[i + 1]) for l in lines for i in range(len(l) - 1)]

seqs = J("public/data/bus/bus_route_stops.json")
rl = {r["routeId"]: r for r in J("public/data/bus/bus_route_list.json")["routes"]}
rows = []
for rid, seq in seqs.items():
    if rid not in rl or not seq:
        continue
    n = sum(1 for s in seq if min(seg_d(xy((s["lng"], s["lat"])), a, b) for a, b in segs) <= 300)
    rows.append({"노선": rl[rid]["routeNo"], "정류장": len(seq), "트램300m안_비율": round(100 * n / len(seq), 1)})
rows.sort(key=lambda r: -r["트램300m안_비율"])
out = {"노선수": len(rows), **{f"{t}%이상": sum(r["트램300m안_비율"] >= t for r in rows) for t in (30, 40, 50)}, "노선별": rows}
assert out["노선수"] == len(rl) and out["30%이상"] >= out["40%이상"] >= out["50%이상"]
json.dump(out, open(os.path.join(ROOT, "ppt/route_overlap_result.json"), "w"), ensure_ascii=False, indent=1)
print({k: v for k, v in out.items() if k != "노선별"}, [(r["노선"], r["트램300m안_비율"]) for r in rows[:6]])
