# 지선 운행 시간을 실측 구간 속도로 — 지선이 지나는 길을 지금 달리는 기존 버스의 정류장 사이 실제 속도(평일, 15분 단위)
# 입력: public/data/bus/route_segment_speed.json(노선별 정류장→정류장 실측 속도 km/h), bus_stops.geojson
#       석교 ppt/feeder_final_77_result.json, 산성 ppt/대화_분석/배분비교/산성동:6.json (지선 도로 경로)
# 방법: 기존 노선 구간(정류장 a→b) 중 두 정류장이 모두 지선 경로 40 m 안이고, 경로 위 순서가 지선 진행 방향과 같으면(돌아올 때는 반대) 그 구간을 지선 경로 [a, b] 위에 놓음.
#       경로를 10 m 칸으로 나눠 칸마다 겹치는 구간 속도의 조화평균 → 시간 = Σ 10 m ÷ 속도. 실측 구간이 없는 칸은 그 방향 평균 속도로 채움(비율 표시).
# shortcut: 정류장 사이 속도가 정차 시간을 포함하는지는 자료에 안 적혀 있음 → 포함으로 봄. 회차 10분은 그대로.
# 실행: python3 ppt/대화_분석/지선_실측속도.py → ppt/대화_분석/지선_실측속도.json, ppt/지선_실측속도.md
import json, math, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
SPD = J("public/data/bus/route_segment_speed.json")["routes"]
XY = {f["properties"]["stopId"]: tuple(f["geometry"]["coordinates"]) for f in J("public/data/bus/bus_stops.geojson")["features"]}
F = {"석교동": J("ppt/feeder_final_77_result.json")["석교동"]["방사형"], "산성동": J("ppt/대화_분석/배분비교/산성동:6.json")["산성동"]["방사형"]}
K = 89900
def near(p, line):  # 점 p → 꺾은선까지 거리(m), 시작부터 위치(m)
    best, run = (1e18, 0.0), 0.0
    for a, b in zip(line, line[1:]):
        ax, ay, bx, by = (a[0] - p[0]) * K, (a[1] - p[1]) * 110540, (b[0] - p[0]) * K, (b[1] - p[1]) * 110540
        L = math.hypot(bx - ax, by - ay)
        if L:
            t = max(0, min(1, -(ax * (bx - ax) + ay * (by - ay)) / L ** 2)); best = min(best, (math.hypot(ax + t * (bx - ax), ay + t * (by - ay)), run + t * L))
        run += L
    return best, run
SLOTS = {"출근 07~09시": ["07", "08"], "낮 10~16시": ["10", "11", "12", "13", "14", "15"], "퇴근 17~19시": ["17", "18"], "하루 05~23시": [f"{h:02d}" for h in range(5, 23)]}
STEP = 10
out = {}
for dn, r in F.items():
    line = r["경로"]; total = near(line[0], line)[1]
    bb = (min(p[0] for p in line) - 0.001, max(p[0] for p in line) + 0.001, min(p[1] for p in line) - 0.001, max(p[1] for p in line) + 0.001)
    pos = {}
    for sid, p in XY.items():
        if bb[0] <= p[0] <= bb[1] and bb[2] <= p[1] <= bb[3]:
            (dd, at), _ = near(p, line)
            if dd <= 40: pos[sid] = at
    res = {}
    for way in ("가는 길", "오는 길"):
        segs = []   # (시작 m, 끝 m, {슬롯: 조화평균 속도}, 노선)
        for rid, x in SPD.items():
            for key, byday in x["segments"].items():
                a, b = key.split(">")
                if a in pos and b in pos and ((pos[b] > pos[a]) == (way == "가는 길")) and 20 < abs(pos[b] - pos[a]) < 1500:
                    wk = byday.get("평일", {}); sp = {}
                    for s, hs in SLOTS.items():
                        v = [wk[t] for t in wk if t[:2] in hs and wk[t] and wk[t] > 0]
                        if v: sp[s] = len(v) / sum(1 / u for u in v)
                    if sp: segs.append((min(pos[a], pos[b]), max(pos[a], pos[b]), sp, x["routeNo"]))
        n = int(total // STEP) + 1; row = {}
        for s in SLOTS:
            cell = [[] for _ in range(n)]
            for s0, s1, sp, _ in segs:
                if s in sp:
                    for i in range(int(s0 // STEP), min(n, int(s1 // STEP) + 1)): cell[i].append(sp[s])
            cov = [len(c) / sum(1 / u for u in c) if c else None for c in cell]
            got = [v for v in cov if v]
            fill = len(got) / sum(1 / v for v in got) if got else None
            mins = sum(STEP / 1000 / (v or fill) * 60 for v in cov) if fill else None
            row[s] = dict(분=round(mins, 1) if mins else None, 평균속도=round(total / 1000 / (mins / 60), 1) if mins else None, 실측비율=round(100 * len(got) / n))
        res[way] = dict(구간수=len(segs), 노선=sorted({s[3] for s in segs}, key=lambda t: (len(t), t)), 시간대=row)
    cyc = {s: round(res["가는 길"]["시간대"][s]["분"] + res["오는 길"]["시간대"][s]["분"] + 10, 1) for s in SLOTS}
    need = {s: math.ceil(v / 8) for s, v in cyc.items()}
    out[dn] = dict(길이_km=round(total / 1000, 2), 모형_편도_분=round(total / 1000 / 14.4 * 60, 1), 방향=res, 한바퀴_분=cyc, 배차8분_필요대수=need)
    assert all(res[w]["시간대"]["하루 05~23시"]["실측비율"] > 50 for w in res), (dn, res)
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/지선_실측속도.json"), "w"), ensure_ascii=False, indent=1)
for k, v in out.items():
    print(k, v["길이_km"], "모형", v["모형_편도_분"])
    for w, x in v["방향"].items(): print(" ", w, x["구간수"], x["노선"][:12], {s: (y["분"], y["평균속도"], y["실측비율"]) for s, y in x["시간대"].items()})
    print("  한바퀴", v["한바퀴_분"], "필요", v["배차8분_필요대수"])
