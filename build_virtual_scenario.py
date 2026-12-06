"""가상 시나리오(감차 14대 + 지선 2개) 웹 데이터 → public/data/scenario/virtual_scenario.json

입력: ppt/대화_분석/지선_방향별_경로.json(방향별 길·정류장, 끝 = 트램역 앞 버스정류장),
      ppt/대화_분석/지선_방향별_효과.json(1안: 석교 6대 · 산성 7대 · 예비 1대, 8분 배차),
      ppt/headway_cut_result.json(감차 노선 새 배차·새 최대 재차), 버스 정류장·승하차 실측.
지선 시간표는 그 길의 교통포털 평일 실측 버스 속도(ppt/대화_분석/지선_실측속도_방향별.json, 하루 05~23시)로 잡는다.
"""
import json, math, os

ROOT = os.path.dirname(os.path.abspath(__file__))
J = lambda p: json.load(open(os.path.join(ROOT, p)))
d = lambda a, b: math.hypot((a[0] - b[0]) * 89900, (a[1] - b[1]) * 110540)
MEAS = J("ppt/대화_분석/지선_실측속도_방향별.json")
DAY = "하루 05~23시"
TRIPS_PER_HOUR = 60 / 8

DIR = J("ppt/대화_분석/지선_방향별_경로.json")["노선"]
EFF = J("ppt/대화_분석/지선_방향별_효과.json")
FEEDERS = [
    ("V0001", "석교 지선", {"보문산공원(대전한화생명볼파크)": 1.0}),
    # shortcut: 산성 트램 환승을 두 역에 반씩 나눔 — 역별로 나눈 분석이 생기면 바꾼다
    ("V0002", "산성 지선", {"버드내네거리": 0.5, "유천(유천시장)": 0.5}),
]
SPARE = 14 - sum(EFF[n]["버스"] for _, n, _ in FEEDERS)
CUTS = {"201": 9, "106": 13, "605": 13, "706": 17}  # 정적분석 5장: 4개 노선 14대

stops_by_name = {}
for f in J("public/data/bus/bus_stops.geojson")["features"]:
    stops_by_name.setdefault(f["properties"]["name"], []).append((f["properties"]["stopId"], f["geometry"]["coordinates"]))
routes = {r["routeNo"]: r for r in J("public/data/bus/bus_route_list.json")["routes"]}
rid_ride = J("public/data/bus/route_stop_ridership.json")["routes"]
cut_info = {c["노선"]: c for c in J("ppt/headway_cut_result.json")["트램겹침후보"]}

out = {"note": "정적 분석 가상안: 201·106·605·706 배차를 늘려 14대를 빼고, 석교(6대)·산성(7대) 지선을 8분 배차로 새로 넣고 1대는 예비. 지선은 방향별 도로(갈 때·올 때 길이 다름)를 따른다. 지선 시간표는 그 길의 실측 속도, 차 안 인원은 모형 하루 승차 × 지금 그 정류장 시간대 승차 비중.",
       "cuts": {}, "feeders": [], "tramAdd": {}, "spare": SPARE}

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

for rid, name, tram_split in FEEDERS:
    r, eff = DIR[name], EFF[name]["방향별"]
    go, back = r["갈때"], r["올때"]
    line = [tuple(p) for p in go["경로"]] + [tuple(p) for p in back["경로"]]  # 한 바퀴: 갈 때 길 + 올 때 길
    cum = [0.0]
    for a, b in zip(line, line[1:]):
        cum.append(cum[-1] + d(a, b))
    half = len(go["경로"])
    stops, idx = [], []
    for leg, (lo, hi) in ((go, (0, half - 1)), (back, (half, len(line) - 1))):
        cur = lo
        for st in leg["정류장"]:
            if stops and stops[-1]["stopId"] == st["stopId"]:   # 끝 정류장(트램역 앞)은 한 번만
                continue
            c = (st["lng"], st["lat"])
            j = min(range(cur, hi + 1), key=lambda k: d(line[k], c))
            stops.append({"seq": len(stops) + 1, "stopId": st["stopId"], "name": st["이름"], "lat": st["lat"], "lng": st["lng"]})
            idx.append(j); cur = j
    n_out = len(go["정류장"])   # 갈 때 정류장 수(끝 포함)
    m = MEAS[name]["방향"]; go_min, back_min = m["갈때"]["시간대"][DAY]["분"], m["올때"]["시간대"][DAY]["분"]
    gm = cum[half - 1]   # 갈 때 길이(m)
    t_at = lambda c: c / gm * go_min if c <= gm else go_min + (c - gm) / (cum[-1] - gm) * back_min
    offs = [round(t_at(cum[j]), 2) for j in idx]
    total = round(go_min + back_min, 1)
    one_way_km = go["길이_km"]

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
    daily = eff["트램_하루승차"] + eff["생활_하루승차"]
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
                  "runTimeMin": go_min, "firstBus": "530", "lastBus": "2330", "intervalMin": 8, "intervalMinSat": 8, "intervalMinSun": 8,
                  "virtual": True, "buses": EFF[name]["버스"], "backDistKm": back["길이_km"], "stopsGo": n_out, "stopsBack": len(back["정류장"])},
        "line": {"type": "Feature", "properties": {"routeId": rid}, "geometry": {"type": "LineString", "coordinates": [[round(x, 6), round(y, 6)] for x, y in line]}},
        "shape": {"stopIds": [s["stopId"] for s in stops], "stopIndex": idx, "stopOffsetMin": offs, "totalMin": total},
        "stops": stops, "onboard": onboard,
        "effect": {"faster": eff["더빨라진_노인"], "minPer": eff["노인1명당_줄어든_분"], "newReach": eff["트램에_처음_닿는_노인"],
                   "tramDaily": eff["트램_하루승차"], "lifeDaily": eff["생활_하루승차"], "peakOnboard": peak, "oneWayMin": go_min},
    })
    for st, share in tram_split.items():
        out["tramAdd"][st] = out["tramAdd"].get(st, 0) + round(eff["트램_하루승차"] * share)

os.makedirs(os.path.join(ROOT, "public/data/scenario"), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, "public/data/scenario/virtual_scenario.json"), "w"), ensure_ascii=False, separators=(",", ":"))
for f in out["feeders"]:
    print(f["route"]["routeNo"], f["route"]["runDistKm"], "km", f["route"]["runTimeMin"], "분", len(f["stops"]), "정류장", "최대", f["effect"]["peakOnboard"], "명")
print(out["tramAdd"], {c["routeNo"]: c["intervalMin"] for c in out["cuts"].values()})
