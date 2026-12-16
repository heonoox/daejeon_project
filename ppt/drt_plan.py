"""남는 버스 2대 → DRT(수요응답형) 구상: 지선으로도 트램에 못 닿는 노인(산성·진잠 외곽)을 트램역(허브)까지.
  대상: 걸어서도 버스 한 번으로도 트램에 못 가는 노인('꼭필요') 중 최종 지선이 덮지 못한 사람(feeder_final_result.json 기준 산성 594 · 진잠 605명 전부)
  수요: 노인 1명당 평일 낮 버스 승차 0.118회(대전 10~16시 승차 ÷ 인구, feeder_life와 같은 원단위). DRT는 9~18시(9시간) 운행, 수요는 낮 원단위 그대로(보수적으로 9시간 수요를 더 늘리지 않음).
  한 번 운행 = 집 근처(집계구) → 가장 가까운 트램역까지 도로(직선 × 1.3) 20 km/h로 가고, 돌아올 때 집으로 가는 손님을 태움(왕복 2명), 타고 내리는 데 3분씩.
  한 대로 두 곳: 오전(9~13시 반) 한 동, 오후(13시 반~18시) 다른 동. 동 사이 빈 차 이동은 하루 1번.
  shortcut: 합승 없음(한 번에 1명) → 보수적. 실제 DRT 앱 배차·예약 대기는 안 봄.
출력: ppt/drt_plan_result.json, ppt/DRT_구상.md   실행: python3 ppt/drt_plan.py"""
import json, math, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
src = open(os.path.join(ROOT, "ppt/feeder_life.py")).read(); L = {"__file__": os.path.join(ROOT, "ppt/feeder_life.py")}
exec(src[:src.index("def plan(")], L)
R, centroid, inside, t0, home, LIFE = L["R"], L["centroid"], L["inside"], L["t0"], L["home"], L["LIFE"]
d = lambda a, b: math.hypot((a[0] - b[0]) * 89900, (a[1] - b[1]) * 110540)
STOP = {}
for f in json.load(open(os.path.join(ROOT, "public/data/bus/bus_stops.geojson")))["features"]: STOP.setdefault(f["properties"]["name"], tuple(f["geometry"]["coordinates"]))
FIN = json.load(open(os.path.join(ROOT, "ppt/feeder_final_result.json")))
SHARE = 2   # 한 번에 평균 2명 합승(가정). 1이면 가장 보수적
TRAM = {f["properties"]["name"]: tuple(f["geometry"]["coordinates"]) for f in json.load(open(os.path.join(ROOT, "public/data/tram/daejeon_tram_stations.geojson")))["features"]}
V, DETOUR, DWELL, HOURS = 20.0, 1.3, 3, 9
# 트램 가는 버스 정류장: 배차 20분 이하 기존 버스 한 번으로 트램역(300 m 안)까지 가는 정류장
TB = {}
for rid, seq in L["seqs"].items():
    iv = L["routes"].get(rid, {}).get("intervalMin")
    if not iv or iv > 20: continue
    rt = L["ride_to"](seq, list(TRAM.values()))
    for st in seq:
        if rt.get(st["stopId"], L["INF"]) < L["INF"]:
            k = st["name"] + f" ({L['routes'][rid]['routeNo']}번 등 트램행 버스)"
            if not any(n.startswith(st["name"] + " (") for n in TB): TB[k] = (st["lng"], st["lat"])
out = {}
for dong in ("산성동", "진잠동"):
    g = L["dong"][dong]["geometry"]; pts = []
    for oa in R["oas"]:
        e = oa["properties"]["elderlyPop"] or 0; c = centroid(oa["geometry"])
        if e and inside(c[0], c[1], g):
            T, need = t0(c)
            if need: pts.append(dict(c=home(oa["geometry"], c), e=e))
    E = sum(p["e"] for p in pts)
    # 내려 주는 곳 후보 = 트램역 · 최종 지선 정류장 · 트램 가는 버스(20분 배차 이하) 정류장
    shape, fr = max(FIN[dong].items(), key=lambda t: t[1]["점수"])
    H = {**{t + " (트램역)": p for t, p in TRAM.items()}, **{n + " (지선 정류장)": STOP[n] for n in fr["정류장"] if n in STOP}, **TB}
    # 마을마다 가장 가까운 내려 주는 곳으로(DRT는 정해진 노선이 없음)
    for p in pts: p["hub"] = min(H, key=lambda t: d(p["c"], H[t])); p["km"] = d(p["c"], H[p["hub"]]) * DETOUR / 1000
    tram_hub = min(TRAM, key=lambda t: sum(p["e"] * d(p["c"], TRAM[t]) for p in pts))
    km = sum(p["e"] * p["km"] for p in pts) / E
    km_tram = sum(p["e"] * d(p["c"], TRAM[tram_hub]) for p in pts) / E * DETOUR / 1000
    hub = max({p["hub"] for p in pts}, key=lambda h: sum(p["e"] for p in pts if p["hub"] == h))
    cyc = 2 * km / V * 60 + 2 * DWELL * SHARE    # 한 번 왕복(분), 갈 때·올 때 손님 SHARE명씩
    per_h = 2 * SHARE * 60 / cyc                 # 1대 1시간 승차
    dem = E * LIFE                               # 낮 승차 수요
    out[dong] = dict(대상_노인=round(E), 집계구=len(pts), 허브=hub, 허브_좌표=H[hub], 트램역까지_바로_가면_km=round(km_tram, 1), 트램역=tram_hub, 평균_편도_km=round(km, 1), 왕복_분=round(cyc), 한대_시간당_승차=round(per_h, 1),
                     낮_수요_승차=round(dem), 한대가_하루에_태움=round(per_h * HOURS), 점=[dict(좌표=p["c"], 노인=p["e"], 내려주는곳=p["hub"], 곳_좌표=H[p["hub"]], 편도_km=round(p["km"], 1)) for p in pts])
a, b = out["산성동"], out["진잠동"]
dead = d(a["허브_좌표"], b["허브_좌표"]) * DETOUR / 1000 / V * 60
one = dict(허브간_빈차_분=round(dead), 반나절_태움=dict(산성동=round(a["한대_시간당_승차"] * (HOURS / 2 - dead / 60)), 진잠동=round(b["한대_시간당_승차"] * (HOURS / 2))),
           수요=dict(산성동=a["낮_수요_승차"], 진잠동=b["낮_수요_승차"]))
one["된다"] = all(one["반나절_태움"][k] >= one["수요"][k] for k in one["수요"])
res = dict(동별=out, 한대로_두곳=one)
for k, v in out.items(): assert v["대상_노인"] > 0 and v["왕복_분"] > 0, k
json.dump(res, open(os.path.join(ROOT, "ppt/drt_plan_result.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "점"} for k, v in out.items()}, ensure_ascii=False, indent=1)); print(one)
