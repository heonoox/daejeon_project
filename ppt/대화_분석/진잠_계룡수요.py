# 계룡시 정류장에서 대전 버스를 타고 내리는 사람(평일 하루, 낮 10~16시) — 진잠 지선을 계룡까지 늘릴 근거
# 계룡 정류장 = 대전 행정동 경계 밖 + 진잠 서남쪽(경도 < 127.29, 위도 < 36.30)   입력: route_stop_ridership.json, bus_stops.geojson
# 실행: python3 ppt/대화_분석/진잠_계룡수요.py → ppt/대화_분석/진잠_계룡수요.json
import json, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
def inside(x, y, g):
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    for poly in polys:
        ring, c = poly[0], False
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
        if c: return True
    return False
DONG = J("public/data/population/daejeon_elderly_dong_gu.json")["dong"]["features"]
STOP = {f["properties"]["stopId"]: (f["properties"]["name"], f["geometry"]["coordinates"]) for f in J("public/data/bus/bus_stops.geojson")["features"]}
GYE = {sid for sid, (n, (x, y)) in STOP.items() if x < 127.29 and y < 36.30 and not any(inside(x, y, f["geometry"]) for f in DONG)}
assert GYE
routes = {r["routeId"]: r for r in J("public/data/bus/bus_route_list.json")["routes"]}
rs = J("public/data/bus/route_stop_ridership.json")["routes"]
DAY = [f"{h:02d}:00" for h in range(10, 16)]
out = {}; stop_tot = {}; stop_day = {}
for rid, r in rs.items():
    b = a = bd = ad = 0.0
    for sid, s in r["stops"].items():
        if sid not in GYE: continue
        w = s["byDay"].get("평일", {})
        sb = sum(v["board"] for v in w.values()); sa = sum(v["alight"] for v in w.values())
        b += sb; a += sa; bd += sum(w.get(h, {}).get("board", 0) for h in DAY); ad += sum(w.get(h, {}).get("alight", 0) for h in DAY)
        n = s["name"]; stop_tot[n] = stop_tot.get(n, 0) + sb; stop_day[n] = stop_day.get(n, 0) + sum(w.get(h, {}).get("board", 0) + w.get(h, {}).get("alight", 0) for h in DAY)
    if b + a > 0:
        ri = routes.get(rid, {}); out[r["routeNo"]] = dict(종류=ri.get("routeType"), 배차=ri.get("intervalMin"), 평일_승차=round(b), 평일_하차=round(a), 낮_승차=round(bd), 낮_하차=round(ad))
tot = {k: sum(v[k] for v in out.values()) for k in ("평일_승차", "평일_하차", "낮_승차", "낮_하차")}
res = dict(계룡_정류장수=len(GYE), 노선별=dict(sorted(out.items(), key=lambda t: -t[1]["평일_승차"])), 합계=tot,
           정류장별_낮_승하차={k: round(v, 1) for k, v in stop_day.items() if v > 0}, 정류장_좌표={STOP[i][0]: STOP[i][1] for i in GYE}, 승차_많은_정류장=dict(sorted(((k, round(v)) for k, v in stop_tot.items()), key=lambda t: -t[1])[:10]))
json.dump(res, open(os.path.join(ROOT, "ppt/대화_분석/진잠_계룡수요.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
