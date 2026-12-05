"""가상 시나리오(감차 14대 + 지선 2개) 웹 데이터 → public/data/scenario/virtual_scenario.json

입력: ppt/feeder_final_77_result.json(석교 6대), ppt/대화_분석/배분비교/산성동:6.json(산성 6대),
      ppt/headway_cut_result.json(감차 노선 새 배차·새 최대 재차), 버스 정류장·승하차 실측.
지선 시간표는 정적 분석과 같은 14.4 km/h(102번 실측 평균)로 잡는다.
"""
import json, math, os

ROOT = os.path.dirname(os.path.abspath(__file__))
J = lambda p: json.load(open(os.path.join(ROOT, p)))
d = lambda a, b: math.hypot((a[0] - b[0]) * 89900, (a[1] - b[1]) * 110540)
SPEED = 14.4  # km/h
TRIPS_PER_HOUR = 60 / 8

FEEDERS = [
    ("V0001", "석교 지선", J("ppt/feeder_final_77_result.json")["석교동"]["방사형"], {"보문산공원(대전한화생명볼파크)": 1.0}),
    # shortcut: 산성 트램 환승을 두 역에 반씩 나눔 — 역별로 나눈 분석이 생기면 바꾼다
    ("V0002", "산성 지선", J("ppt/대화_분석/배분비교/산성동:6.json")["산성동"]["방사형"], {"버드내네거리": 0.5, "유천(유천시장)": 0.5}),
]
CUTS = {"201": 9, "106": 13, "605": 13, "706": 17}  # 정적분석 5장: 4개 노선 14대

stops_by_name = {}
for f in J("public/data/bus/bus_stops.geojson")["features"]:
    stops_by_name.setdefault(f["properties"]["name"], []).append((f["properties"]["stopId"], f["geometry"]["coordinates"]))
for i, f in enumerate(J("public/data/tram/daejeon_tram_stations.geojson")["features"]):  # 지선 끝 = 트램역
    stops_by_name.setdefault(f["properties"]["name"], []).append((f"TRAM{i}", f["geometry"]["coordinates"]))
routes = {r["routeNo"]: r for r in J("public/data/bus/bus_route_list.json")["routes"]}
rid_ride = J("public/data/bus/route_stop_ridership.json")["routes"]
cut_info = {c["노선"]: c for c in J("ppt/headway_cut_result.json")["트램겹침후보"]}

out = {"note": "정적 분석 가상안: 201·106·605·706 배차를 늘려 14대를 빼고, 석교·산성 지선(각 6대·8분)을 새로 넣는다. 지선 시간표는 14.4 km/h, 차 안 인원은 모형 하루 승차 × 지금 그 정류장 시간대 승차 비중.",
       "cuts": {}, "feeders": [], "tramAdd": {}}

for no, new in CUTS.items():
    r = routes[no]
    ratio = new / r["intervalMin"]
    out["cuts"][r["routeId"]] = {
        "routeNo": no, "intervalMin": [r["intervalMin"], new],
        "intervalMinSat": [r["intervalMinSat"], r["intervalMinSat"] and round(r["intervalMinSat"] * ratio)],
        "intervalMinSun": [r["intervalMinSun"], r["intervalMinSun"] and round(r["intervalMinSun"] * ratio)],
        "maxOnboard": [cut_info[no]["최대재차"], cut_info[no]["새최대재차"]],
        "busesCut": cut_info[no]["줄이는버스"], "ratio": round(ratio, 4),
    }
assert sum(c["busesCut"] for c in out["cuts"].values()) == 14

for rid, name, r, tram_split in FEEDERS:
    path = r["경로"]
    seq = [s for i, s in enumerate(r["정류장"]) if s not in r["정류장"][i + 1:]]  # 지도와 같은 중복 처리
    line = path + path[-2::-1]  # 왕복: 가는 길 + 되돌아오는 길
    cum = [0.0]
    for a, b in zip(line, line[1:]):
        cum.append(cum[-1] + d(a, b))
    half = len(path) - 1
    stops, idx = [], []
    for leg, names, lo, hi in [(0, seq, 0, half), (1, seq[::-1][1:], half, len(line) - 1)]:
        cur = lo
        for nm in names:
            cands = stops_by_name.get(nm) or []
            best = None
            for sid, c in cands:  # 이 방향 경로에 가장 가까운 같은 이름 정류장
                j = min(range(cur, hi + 1), key=lambda k: d(line[k], c))
                if best is None or d(line[j], c) < best[0]:
                    best = (d(line[j], c), sid, c, j)
            assert best and best[0] < 150, (name, nm, best and best[0])
            _, sid, c, j = best
            stops.append({"seq": len(stops) + 1, "stopId": sid, "name": nm, "lat": c[1], "lng": c[0]})
            idx.append(j)
            cur = j
    offs = [round(cum[j] / 1000 / SPEED * 60, 2) for j in idx]
    total = round(cum[-1] / 1000 / SPEED * 60, 1)
    one_way_km = round(cum[half] / 1000, 2)

    # 시간대 비중: 지금 그 정류장(같은 stopId)의 모든 노선 승차, 요일 종류별
    hours = {}
    for dt in ("평일", "토", "일"):
        h = {}
        for rr in rid_ride.values():
            for sid, st in rr["stops"].items():
                if sid in {s["stopId"] for s in stops}:
                    for hl, v in (st.get("byDay", {}).get(dt) or {}).items():
                        h[hl] = h.get(hl, 0) + v["board"]
        hours[dt] = h
    wk_total = sum(hours["평일"].values())
    daily = r["트램_하루승차"] + r["생활_하루승차"]
    n_out = len(seq)
    onboard = {}
    for day in ["월", "화", "수", "목", "금", "토", "일"]:
        dt = "토" if day == "토" else "일" if day == "일" else "평일"
        per = {}
        for i in range(len(stops)):
            # 가는 길은 트램역 쪽으로 갈수록 늘고, 오는 길은 줄어든다(선형 가정)
            k = (i + 1) / n_out if i < n_out - 1 else 0 if i == n_out - 1 else (len(stops) - 1 - i) / (n_out - 1)
            per[str(i)] = {hl: round(daily * v / wk_total / TRIPS_PER_HOUR / 2 * k) for hl, v in sorted(hours[dt].items())}
        onboard[day] = per
    peak = max(v for v in onboard["월"][str(n_out - 2)].values())

    out["feeders"].append({
        "route": {"routeId": rid, "routeNo": name, "routeType": "4", "busStopCount": len(stops), "runDistKm": one_way_km,
                  "runTimeMin": round(total / 2, 1), "firstBus": "530", "lastBus": "2330", "intervalMin": 8, "intervalMinSat": 8, "intervalMinSun": 8,
                  "virtual": True, "buses": 6},
        "line": {"type": "Feature", "properties": {"routeId": rid}, "geometry": {"type": "LineString", "coordinates": [[round(x, 6), round(y, 6)] for x, y in line]}},
        "shape": {"stopIds": [s["stopId"] for s in stops], "stopIndex": idx, "stopOffsetMin": offs, "totalMin": total},
        "stops": stops, "onboard": onboard,
        "effect": {"faster": r["더빨라진_노인"], "minPer": r["노인1명당_줄어든_분"], "newReach": r["꼭필요노인_덮음"],
                   "tramDaily": r["트램_하루승차"], "lifeDaily": r["생활_하루승차"], "peakOnboard": peak, "oneWayMin": round(total / 2, 1)},
    })
    for st, share in tram_split.items():
        out["tramAdd"][st] = out["tramAdd"].get(st, 0) + round(r["트램_하루승차"] * share)

os.makedirs(os.path.join(ROOT, "public/data/scenario"), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, "public/data/scenario/virtual_scenario.json"), "w"), ensure_ascii=False, separators=(",", ":"))
for f in out["feeders"]:
    print(f["route"]["routeNo"], f["route"]["runDistKm"], "km", f["route"]["runTimeMin"], "분", len(f["stops"]), "정류장", "최대", f["effect"]["peakOnboard"], "명")
print(out["tramAdd"], {c["routeNo"]: c["intervalMin"] for c in out["cuts"].values()})
