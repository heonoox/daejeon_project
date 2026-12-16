# 지선 버스 1대에 몇 명 타나 — 지금 그 정류장에서 실제로 타는 사람(실측)으로 잼
# 실측: route_stop_ridership.json(노선·정류장·시간대별 승차, 평일 평균), route_stop_onboard_real.json(노선·정류장 순서·시간대별 차 안 인원)
# 지선 정류장 = 지선 경로 60 m 안, 지선 정류장 이름과 같은 기존 정류장(길 양쪽 모두)
# 지선 수요 두 가지:
#   ① 모형: feeder_shapes의 트램·생활 하루 승차(노인 단위 원단위) → 시간대 분포는 그 정류장 실측 승차 분포
#   ② 실측 전환: 그 정류장 지금 승차의 k%가 지선으로 옮긴다(30·50·100%), 한 방향 = 절반
# 1대 최대 인원 = 그 시간 한 방향 승차 ÷ 시간당 운행(60 ÷ 8 = 7.5회) — 모두 트램역(종점)까지 탄다고 봐서 크게 잡음
# 실행: python3 ppt/대화_분석/지선_탑승인원.py → ppt/대화_분석/지선_탑승인원.json, ppt/지선_탑승인원.md
import json, math, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
d = lambda a, b: math.hypot((a[0] - b[0]) * 89900, (a[1] - b[1]) * 110540)
WD = ["월", "화", "수", "목", "금"]; HRS = [f"{h:02d}:00" for h in range(5, 24)]; CAP, TRIPS = 57, 60 / 8
RID = J("public/data/bus/route_stop_ridership.json")["routes"]; ONB = J("public/data/bus/route_stop_onboard_real.json")["routes"]
SEQ = J("public/data/bus/bus_route_stops.json"); ROUTES = {r["routeId"]: r for r in J("public/data/bus/bus_route_list.json")["routes"]}
BS = J("public/data/bus/bus_stops.geojson")["features"]
F = {"석교동": J("ppt/feeder_final_77_result.json")["석교동"]["방사형"], "산성동": J("ppt/대화_분석/배분비교/산성동:6.json")["산성동"]["방사형"]}
out = {}
for dn, r in F.items():
    path = r["경로"][::3] + [r["경로"][-1]]; names = set(r["정류장"])
    sids = {f["properties"]["stopId"] for f in BS if f["properties"]["name"] in names and min(d(f["geometry"]["coordinates"], p) for p in path) <= 60}
    board = {h: 0.0 for h in HRS}; per_route = {}
    for rid, x in RID.items():
        for sid in sids & set(x["stops"]):
            by = x["stops"][sid]["byDay"]
            for h in HRS:
                v = by.get("평일", {}).get(h, {}).get("board", 0)
                board[h] += v; per_route[rid] = per_route.get(rid, 0) + v
    day = sum(board.values()); peak_h = max(HRS, key=lambda h: board[h])
    # 지금 그 정류장을 지나는 기존 노선의 가장 붐빌 때 차 안 인원(평일 평균)
    load = []
    for rid in per_route:
        idx = [i for i, s in enumerate(SEQ.get(rid, [])) if s["stopId"] in sids]
        if rid not in ONB or not idx: continue
        m = max(sum(ONB[rid].get(w, {}).get(str(i), {}).get(h, 0) for w in WD) / 5 for i in idx for h in HRS)
        load.append((ROUTES.get(rid, {}).get("routeNo", rid), round(per_route[rid]), round(m, 1)))
    load.sort(key=lambda t: -t[1])
    model_day = r["트램_하루승차"] + r["생활_하루승차"]
    share = {h: board[h] / day for h in HRS}
    model_peak = model_day / 2 * share[peak_h]                 # 한 방향, 가장 붐비는 시간
    real = {k: board[peak_h] * k / 100 / 2 for k in (30, 50, 100)}
    MID = [f"{h}:00" for h in range(10, 16)]; mid = sum(board[h] for h in MID) / len(MID)   # 낮 평균 시간당 승차
    one_way_max = board[peak_h] * 0.7 / TRIPS   # 출근 시간 한쪽 방향 쏠림을 70%로 크게 잡은 100% 전환
    out[dn] = dict(정류장_수=len(sids), 지금_평일_승차=round(day), 가장_붐비는_시간=peak_h, 그_시간_승차=round(board[peak_h]), 시간대별_승차={h: round(v, 1) for h, v in board.items()},
                   기존노선_승차와_최대차내=load[:8], 모형_하루승차=model_day, 모형_1대_최대=round(model_peak / TRIPS, 1),
                   실측전환_1대_최대={f"{k}%": round(v / TRIPS, 1) for k, v in real.items()}, 쏠림70_100전환_1대=round(one_way_max, 1),
                   낮_시간당_승차=round(mid), 모형_낮_1대=round(model_day / 2 * mid / day / TRIPS, 1))
    assert out[dn]["실측전환_1대_최대"]["100%"] > 0
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/지선_탑승인원.json"), "w"), ensure_ascii=False, indent=1)
for k, v in out.items(): print(k, {a: b for a, b in v.items() if a != "시간대별_승차"})
TG = list(out)
md = ["# 지선 버스 1대에 몇 명 타나 — 지금 그 정류장 실측 승차로", "", "계산: `python3 ppt/대화_분석/지선_탑승인원.py`. 실측 = 대전 버스 정류장·노선·시간대별 승차(평일 평균), 차 안 인원.",
      "- 지선 정류장 = 지선 경로 60 m 안, 지선 정류장과 이름이 같은 기존 정류장(길 양쪽).", f"- 지선 1대 최대 인원 = 그 시간 한 방향 승차 ÷ 시간당 {TRIPS:g}회(8분 배차). 모두 트램역까지 탄다고 봐서 크게 잡았다. 정원 {CAP}명.", "",
      "| | " + " | ".join(TG) + " |", "|---|" + "---|" * len(TG)]
row = lambda name, f: md.append(f"| {name} | " + " | ".join(f(out[k]) for k in TG) + " |")
row("지금 그 정류장 평일 승차(모든 노선)", lambda v: f"{v['지금_평일_승차']:,}명")
row("가장 붐비는 시간 승차", lambda v: f"{v['가장_붐비는_시간']} {v['그_시간_승차']}명")
row("낮(10~16시) 시간당 승차", lambda v: f"{v['낮_시간당_승차']}명")
row("**① 모형** 지선 하루 승차 (트램 + 생활)", lambda v: f"{v['모형_하루승차']:,}회")
row("① 1대 최대 (붐비는 시간)", lambda v: f"**{v['모형_1대_최대']}명**")
row("① 1대 (낮 평균)", lambda v: f"{v['모형_낮_1대']}명")
for k in ("30%", "50%", "100%"): row(f"② 지금 승차의 {k}가 지선으로 → 1대 최대", lambda v, k=k: f"{v['실측전환_1대_최대'][k]}명")
row("② 100% + 출근 방향 쏠림 70% → 1대 최대", lambda v: f"**{v['쏠림70_100전환_1대']}명**")
md += ["", "## 지금 그 정류장을 지나는 기존 노선 (평일 승차, 가장 붐빌 때 차 안 인원)", ""]
for k in TG: md.append(f"- **{k}:** " + ", ".join(f"{n}번 {b:,}명 · 최대 {m}명" for n, b, m in out[k]["기존노선_승차와_최대차내"]))
open(os.path.join(ROOT, "ppt/지선_탑승인원.md"), "w").write("\n".join(md) + "\n"); print("\n".join(md))
