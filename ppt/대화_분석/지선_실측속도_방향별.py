# 지선 갈 때 · 올 때 길의 실측 버스 속도 — 그 길을 지금 달리는 기존 버스의 정류장 사이 속도(교통포털 평일, 15분 단위)
# 입력: route_segment_speed.json, bus_stops.geojson, ppt/대화_분석/지선_방향별_경로.json(방향별 경로)
# 방법: 기존 노선 구간(정류장 a→b) 두 정류장이 모두 그 방향 경로 40 m 안이고 경로 진행 순서와 같으면 경로 위에 놓는다.
#       10 m 칸마다 겹치는 구간 속도의 조화평균, 실측 없는 칸은 그 방향 평균으로 채움 → 시간 = Σ 10 m ÷ 속도.
# shortcut: 정류장 사이 속도에 정차 시간이 들어 있는지 자료에 안 적혀 있음 → 들어 있다고 봄.
# 실행: python3 ppt/대화_분석/지선_실측속도_방향별.py → ppt/대화_분석/지선_실측속도_방향별.json
import json, math, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
SPD = J("public/data/bus/route_segment_speed.json")["routes"]
XY = {f["properties"]["stopId"]: tuple(f["geometry"]["coordinates"]) for f in J("public/data/bus/bus_stops.geojson")["features"]}
DIR = J("ppt/대화_분석/지선_방향별_경로.json")["노선"]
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
for fn, r in DIR.items():
    res = {}
    for way in ("갈때", "올때"):
        line = r[way]["경로"]; total = near(line[0], line)[1]
        bb = (min(p[0] for p in line) - 0.001, max(p[0] for p in line) + 0.001, min(p[1] for p in line) - 0.001, max(p[1] for p in line) + 0.001)
        pos = {}
        for sid, p in XY.items():
            if bb[0] <= p[0] <= bb[1] and bb[2] <= p[1] <= bb[3]:
                (dd, at), _ = near(p, line)
                if dd <= 40: pos[sid] = at
        segs = []
        for rid, x in SPD.items():
            for key, byday in x["segments"].items():
                a_, b_ = key.split(">")
                if a_ in pos and b_ in pos and pos[b_] > pos[a_] and 20 < pos[b_] - pos[a_] < 1500:
                    wk = byday.get("평일", {}); sp = {}
                    for s, hs in SLOTS.items():
                        v = [wk[t] for t in wk if t[:2] in hs and wk[t] and wk[t] > 0]
                        if v: sp[s] = len(v) / sum(1 / u for u in v)
                    if sp: segs.append((pos[a_], pos[b_], sp, x["routeNo"]))
        n = int(total // STEP) + 1; row = {}
        for s in SLOTS:
            cell = [[] for _ in range(n)]
            for s0, s1, sp, _ in segs:
                if s in sp:
                    for i in range(int(s0 // STEP), min(n, int(s1 // STEP) + 1)): cell[i].append(sp[s])
            cov = [len(c) / sum(1 / u for u in c) if c else None for c in cell]
            got = [v for v in cov if v]
            fill = len(got) / sum(1 / v for v in got)
            mins = sum(STEP / 1000 / (v or fill) * 60 for v in cov)
            row[s] = dict(분=round(mins, 1), 속도=round(total / 1000 / (mins / 60), 1), 실측비율=round(100 * len(got) / n))
        res[way] = dict(길이_km=round(total / 1000, 2), 구간수=len(segs), 노선=sorted({s[3] for s in segs}, key=lambda t: (len(t), t)), 시간대=row)
        assert row["하루 05~23시"]["실측비율"] > 50, (fn, way, row)
    cyc = {s: round(res["갈때"]["시간대"][s]["분"] + res["올때"]["시간대"][s]["분"] + 10, 1) for s in SLOTS}
    out[fn] = dict(방향=res, 한바퀴_분=cyc, 배차8분_필요대수={s: math.ceil(v / 8) for s, v in cyc.items()})
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/지선_실측속도_방향별.json"), "w"), ensure_ascii=False, indent=1)
for k, v in out.items():
    for w, x in v["방향"].items(): print(k, w, x["길이_km"], "km", {s: (y["분"], y["속도"], y["실측비율"]) for s, y in x["시간대"].items()})
    print("  한바퀴", v["한바퀴_분"], "필요", v["배차8분_필요대수"])
