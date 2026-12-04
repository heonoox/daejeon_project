"""정적 분석: 배차를 늘려도 부담이 작아 버스를 줄일 수 있는 노선 찾기 (평일 실측 기준).
  버스 대수 = route_buses.py와 같은 식: 올림((운행시간 x 2 + 회차 휴식 L) ÷ (배차 − 2분)), 대전 113개 노선 합계가 운행 1,030대에 맞는 식
  대상: 대전 시내버스(세종·청주·계룡 연계 제외) 중 실측 승하차·재차가 있는 노선
  늘어나는 대기 = 하루 승차 x (새 배차 - 지금 배차) ÷ 2   (기다림 = 배차의 절반)
  혼잡 = 가장 붐비는 시간·정류장의 버스 1대 재차인원(실측) x 새 배차 ÷ 지금 배차  (같은 승객이 덜 자주 오는 버스에 나눠 탐)
  배차는 1분씩 늘려 보며, 혼잡이 CAP을 넘기 직전까지를 '늘릴 수 있는 최대'로 본다. 트램으로 옮겨 가는 승객은 빼지 않았다(보수적).
입력: public/data/bus/{bus_route_list, route_stop_ridership, route_stop_onboard_real}.json, ppt/route_overlap_result.json
출력: ppt/headway_cut_result.json      실행: python3 ppt/headway_cut.py
"""
import json, math, os, runpy
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
CAP = 57          # 버스 1대 정원(팀 확정 값). 차종별 정원 자료가 생기면 노선별 값으로
MAX_X = 1.5       # 배차는 지금의 1.5배까지만 (102: 8→12분과 같은 비율)
MAX_H = 20        # 새 배차 20분 이하만 (긴 배차 노선을 더 늘리면 한 사람의 대기가 너무 커짐)
OV = 30           # 트램 겹침 후보: 정류장 30% 이상이 트램 300 m 안 (12/4 40% 검토 후 30% 유지, 30·50·60% 비교는 감차후보_계산식.md 8절)
MAX_ADD = 2       # 배차는 최대 +2분까지만 (12/4 팀 결정: 5분씩 늘리면 시민 불만이 큼)
WD = ["월", "화", "수", "목", "금"]

routes = J("public/data/bus/bus_route_list.json")["routes"]
RS = J("public/data/bus/route_stop_ridership.json")["routes"]
OB = J("public/data/bus/route_stop_onboard_real.json")["routes"]
ov = {r["노선"]: r["트램300m안_비율"] for r in J("ppt/route_overlap_result.json")["노선별"]}
RB = runpy.run_path(os.path.join(ROOT, "ppt/route_buses.py"), run_name="rb")   # 회차 휴식 L·출퇴근 단축을 같은 값으로
need = lambda run, h: math.ceil((2 * run + RB["L"]) / max(h - RB["PEAK"], 1))
CITY_IDS = {r["routeId"] for r in RB["city"]}

rows = []
for r in routes:
    rid, h, run = r["routeId"], r["intervalMin"], r["runTimeMin"]
    if rid not in CITY_IDS or rid not in RS or rid not in OB or not h or not run:
        continue
    board = sum(v["board"] for s in RS[rid]["stops"].values() for v in s["byDay"].get("평일", {}).values())
    cells = [(i, t) for i in OB[rid].get("월", {}) for t in OB[rid]["월"][i]]
    peak = max((sum(OB[rid].get(d, {}).get(i, {}).get(t, 0) for d in WD) / 5 for i, t in cells), default=0)
    best = None
    for h2 in range(h + 1, min(math.floor(h * MAX_X), h + MAX_ADD) + 1):
        if peak * h2 / h > CAP or h2 > MAX_H:
            break
        if need(run, h2) < need(run, h):
            best = h2
    row = dict(노선=r["routeNo"], 배차=h, 운행시간=run, 버스=need(run, h), 평일승차=round(board),
               최대재차=round(peak, 1), 트램300m안_비율=ov.get(r["routeNo"]))
    if best:
        saved = need(run, h) - need(run, best)
        add = board * (best - h) / 2
        row.update(새배차=best, 줄이는버스=saved, 새최대재차=round(peak * best / h, 1),
                   늘어나는대기_인분=round(add), 버스1대당_인분=round(add / saved))
    rows.append(row)

cand = sorted([x for x in rows if "새배차" in x], key=lambda x: x["버스1대당_인분"])
plan = {no: next(x for x in rows if x["노선"] == no) for no in ("102", "605")}
for no, h2 in (("102", 12), ("605", 16)):  # 팀 개편안 그대로 넣었을 때
    p = plan[no]
    p["개편안"] = dict(새배차=h2, 줄이는버스=p["버스"] - need(p["운행시간"], h2), 새최대재차=round(p["최대재차"] * h2 / p["배차"], 1),
                    늘어나는대기_인분=round(p["평일승차"] * (h2 - p["배차"]) / 2))
assert all(x["새최대재차"] <= CAP and x["줄이는버스"] >= 1 for x in cand)
for no in ("102", "605"):  # 혼잡 기준을 지키려면 붐비는 구간 승객 중 몇 %가 트램으로 옮겨야 하나
    e = plan[no]["개편안"]; e["트램으로_옮겨야할_비율"] = round(max(0, 1 - CAP / e["새최대재차"]) * 100, 1)
tram = [x for x in cand if (x["트램300m안_비율"] or 0) >= OV]
res = dict(기준=dict(혼잡기준_명=CAP, 배차최대배수=MAX_X, 새배차최대_분=MAX_H, 최대늘림_분=MAX_ADD, 트램겹침_퍼센트=OV), 분석노선수=len(rows), 후보노선수=len(cand),
           후보합계_줄이는버스=sum(x["줄이는버스"] for x in cand), 트램겹침후보=tram, 트램겹침후보_줄이는버스=sum(x["줄이는버스"] for x in tram), 후보=cand, 개편안_102_605=plan)
json.dump(res, open(os.path.join(ROOT, "ppt/headway_cut_result.json"), "w"), ensure_ascii=False, indent=1)
print(len(rows), "개 노선 중 후보", len(cand), "개, 줄일 수 있는 버스", res["후보합계_줄이는버스"])
print("트램 겹침 후보", len(tram), "개, 버스", res["트램겹침후보_줄이는버스"])
for x in tram:
    print(x)
for no, p in plan.items():
    print(no, p)
