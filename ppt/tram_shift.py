"""정적 분석: 102·605번 승객 중 트램으로 대신 갈 수 있는 비율, 그걸 반영한 감차 후 혼잡.
  1) 노선 안 OD 추정: 정류장 i에서 탄 사람은 같은 방향 뒤 정류장 j에서 하차 인원에 비례해 내린다(평일, 시간대별 실측 승하차)
  2) 트램 대체 가능: 탄 정류장·내린 정류장이 모두 트램역 R m 안이고, 가장 가까운 트램역이 서로 다름
  3) 감차 후 버스 1대 최대 재차 = 지금 최대 재차(실측) x 새 배차 ÷ 지금 배차 x (1 - 가장 붐비는 구간의 대체 가능 비율)
  shortcut: 트램이 더 느리거나 돌아가도 옮긴다고 본 '최대치', 실제 전환율은 SUMO로 확인
출력: ppt/tram_shift_result.json     실행: python3 ppt/tram_shift.py
"""
import glob, json, math, os, re
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
KX, KY = 111320 * math.cos(math.radians(36.35)), 110540
xy = lambda lng, lat: (lng * KX, lat * KY)
CAP = 57                       # 버스 1대 정원 (팀 확정 값. 지하철 1편성 474명, 트램 1편성 305명)
WD = ["월", "화", "수", "목", "금"]
PLAN = {"102": 12, "605": 16}

L = {r["routeNo"]: r for r in J("public/data/bus/bus_route_list.json")["routes"] if r["routeType"] == "2"}
STOPS = J("public/data/bus/bus_route_stops.json")
RS = J("public/data/bus/route_stop_ridership.json")["routes"]
OB = J("public/data/bus/route_stop_onboard_real.json")["routes"]
tram = [xy(*f["geometry"]["coordinates"]) for f in J("public/data/tram/daejeon_tram_stations.geojson")["features"]]
raw = "".join(open(f).read() for f in sorted(glob.glob(os.path.join(ROOT, "public/data/bus/raw/route_info_all/*.xml"))))
TURN = {m.group(1): (re.search(r"<TURN_STOP_ID>(\d+)<", i) or [None, None])[1]
        for i in re.findall(r"<itemList>(.*?)</itemList>", raw, re.S) for m in [re.search(r"<ROUTE_CD>(\d+)<", i)]}

def near_station(p, R):
    d, k = min((math.dist(p, t), k) for k, t in enumerate(tram))
    return k if d <= R else None

def analyse(no, R=300):
    r = L[no]; rid = r["routeId"]; st = STOPS[rid]; n = len(st)
    ids = [s["stopId"] for s in st]
    t = TURN.get(rid)
    turn = ids.index(t) if t in ids else max(range(n), key=lambda i: math.dist(xy(st[i]["lng"], st[i]["lat"]), xy(st[0]["lng"], st[0]["lat"])))
    sta = [near_station(xy(s["lng"], s["lat"]), R) for s in st]
    hours = sorted({h for s in RS[rid]["stops"].values() for h in s["byDay"].get("평일", {})})
    val = lambda i, h, k: RS[rid]["stops"].get(ids[i], {}).get("byDay", {}).get("평일", {}).get(h, {}).get(k, 0)
    tot = rep = 0.0
    load = defaultdict(float); load_rep = defaultdict(float)   # (시간, 구간 k→k+1) 차 안 인원
    for a, b in ((0, turn), (turn, n - 1)):                  # 회차점을 넘어 타는 승객은 없다고 본다
        for h in hours:
            for i in range(a, b):
                bi = val(i, h, "board")
                down = [(j, val(j, h, "alight")) for j in range(i + 1, b + 1)]
                s = sum(v for _, v in down)
                if bi <= 0 or s <= 0:
                    continue
                for j, v in down:
                    q = bi * v / s
                    ok = sta[i] is not None and sta[j] is not None and sta[i] != sta[j]
                    tot += q; rep += q * ok
                    for k in range(i, j):
                        load[(h, k)] += q; load_rep[(h, k)] += q * ok
    pk = max(load, key=load.get)
    # 실측 최대 재차(버스 1대, 평일 평균)와 그 시간·정류장
    cells = [(i, tt) for i in OB[rid].get("월", {}) for tt in OB[rid]["월"][i]]
    real = max(((sum(OB[rid].get(d, {}).get(i, {}).get(tt, 0) for d in WD) / 5, int(i), tt) for i, tt in cells))
    rk = (real[2], min(real[1], n - 2))
    share_real_cell = load_rep[rk] / load[rk] if load.get(rk) else None
    return dict(노선=no, 반경_m=R, 회차순번=turn, 평일승객_추정=round(tot), 트램대체가능=round(rep),
                대체가능비율_하루=round(100 * rep / tot, 1),
                추정최대구간=dict(시간=pk[0], 구간=f"{st[pk[1]]['name']}→{st[pk[1] + 1]['name']}", 대체가능비율=round(100 * load_rep[pk] / load[pk], 1)),
                실측최대재차=dict(명=round(real[0], 1), 시간=real[2], 정류장=st[rk[1]]["name"],
                               그구간_대체가능비율=round(100 * share_real_cell, 1) if share_real_cell is not None else None),
                배차=r["intervalMin"])

res = {}
for no, h2 in PLAN.items():
    rows = {R: analyse(no, R) for R in (300, 500, 600)}  # 트램역까지 걸어갈 거리 가정별
    a = rows[300]; now = a["실측최대재차"]["명"]; after = now * h2 / a["배차"]
    res[no] = dict(배차=f"{a['배차']}→{h2}분", 평일승객_추정=a["평일승객_추정"], 실측최대재차=a["실측최대재차"],
                   감차후_옮기는사람없을때=round(after, 1),
                   정원안에_들려면_필요한_비율=round(100 * max(0, 1 - CAP / after), 1),
                   지금보다_안붐비려면_필요한_비율=round(100 * max(0, 1 - now / after), 1),
                   반경별={f"{R}m": dict(대체가능비율_하루=x["대체가능비율_하루"],
                                        최대재차구간_대체가능비율=x["실측최대재차"]["그구간_대체가능비율"],
                                        감차후_다옮기면=round(after * (1 - (x["실측최대재차"]["그구간_대체가능비율"] or 0) / 100), 1))
                          for R, x in rows.items()})
assert res["102"]["반경별"]["300m"]["대체가능비율_하루"] < res["102"]["반경별"]["600m"]["대체가능비율_하루"]

# 감차 방식별 남는 버스 (route_buses.py와 같은 식: 최소 = 시간표만, 추정 = 출퇴근 -2분·회차 15분)
need = lambda no, h, Lr, d: math.ceil((2 * L[no]["runTimeMin"] + Lr) / max(h - d, 1))
def spare(p102, p605):  # 버스 대수는 가장 자주 다니는 배차가 정한다
    m = sum(need(no, L[no]["intervalMin"], 0, 0) - need(no, h, 0, 0) for no, h in (("102", p102), ("605", p605)))
    e = sum(need(no, L[no]["intervalMin"], 15, 2) - need(no, h, 15, 2) for no, h in (("102", p102), ("605", p605)))
    return f"{m}~{e}대"
res["감차방식별_남는버스"] = {
    "팀안 (102: 12분, 605: 16분)": spare(12, 16),
    "출근 시간 102 8분 유지, 나머지 12분": spare(8, 16) + " (버스 대수는 출근 시간 배차가 정하므로 102에서는 0대)",
    "출근 시간 102 10분, 나머지 12분": spare(10, 16),
    "단계 1 (102: 10분, 605: 13분)": spare(10, 13),
    "단계 2 (102: 12분, 605: 16분)": spare(12, 16),
}
json.dump(res, open(os.path.join(ROOT, "ppt/tram_shift_result.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
