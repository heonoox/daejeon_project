"""지선 효과를 '방향별 정류장'으로 다시 계산 (1안: 석교 6대 · 산성 7대 · 예비 1대, 8분 배차).
효과 식은 ppt/feeder_shapes.py(OBJ=최종)와 같다: 노인 0.7 m/s로 정류장까지 걷고, 기다림 = 배차 ÷ 2, 버스 속도는 그 지선 길의 교통포털 평일 실측(하루 05~23시, ppt/대화_분석/지선_실측속도_방향별.json),
목적지 4종(트램역·병원·복지관·시장) 중 지금보다 2분 넘게 빨라지는 노인을 센다.
다른 점: 노선을 '갈 때 정류장 → 올 때 정류장' 한 바퀴로 보고, 탄 정류장에서 진행 방향으로만 간다.
          길 한쪽에만 있는 정류장은 그 방향에서만 탈 수 있다(ppt/대화_분석/지선_방향별_경로.json).
검증: 예전 노선(양방향 같은 정류장, 처음 경로 30 m 규칙)을 이 식에 넣으면 예전 결과(석교 4,114 · 산성 3,604명)가 그대로 나왔다.
출력: ppt/대화_분석/지선_방향별_효과.json, 화면 출력
"""
import json, math, os
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
os.environ["OBJ"] = "최종"
src = open(os.path.join(ROOT, "ppt/feeder_shapes.py")).read()
ns = {"__file__": os.path.join(ROOT, "ppt/feeder_shapes.py")}
exec(src[:src.index("def run(")], ns)
g = ns.get
oas_of, SP, FAC, TRAM, DEST, KINDS, NEAR, WALK_M, NEED_M, WMIN, BMIN, CAP_T, FAST, RAIL, LIFE, d = (g(k) for k in
    ("oas_of", "SP", "FAC", "TRAM", "DEST", "KINDS", "NEAR", "WALK_M", "NEED_M", "WMIN", "BMIN", "CAP_T", "FAST", "RAIL", "LIFE", "d"))
TRAMNEAR = g("TRAMNEAR")
LAY, H = 10, 8
MEAS = json.load(open(os.path.join(ROOT, "ppt/대화_분석/지선_실측속도_방향별.json")))

def evaluate(dong, stops, Ltot, BMIN):
    """stops: [(한 바퀴 위치 m, 이름, (lng, lat))] 한 바퀴 순서. 탄 곳에서 진행 방향으로 (위치 차 mod Ltot)만큼 탄다."""
    oas = oas_of(dong)
    is_tram_pt = lambda n: n in TRAM
    tk = {"트램역": {i for i, (_, n, p) in enumerate(stops) if is_tram_pt(n) or TRAMNEAR.get(n)}}
    for k in DEST:
        tk[k] = {i for i, (_, n, p) in enumerate(stops) if (k in FAC.get(n, ()) if not is_tram_pt(n) else any(d(p, q) <= NEAR for q, _ in DEST[k]))}
    ride = lambda i, j: (stops[j][0] - stops[i][0]) % Ltot
    ben = mins = need_ok = 0.0; kf = defaultdict(float); per = defaultdict(float); tram_pop = life_e = 0.0
    for o in oas:
        ss = [(d(o["c"], p) * WMIN, i) for i, (_, n, p) in enumerate(stops) if not is_tram_pt(n) and d(o["c"], p) <= (NEED_M if o["need"] else WALK_M)]
        if not ss:
            continue
        best = {}
        for k in KINDS:
            ts = [w + H / 2 + ride(i, t) * BMIN for w, i in ss for t in tk[k] if t != i]
            if ts:
                best[k] = min(ts)
        dlt = {k: min(o["T"][k], CAP_T) - min(v, CAP_T) for k, v in best.items() if v < o["T"][k]}
        dlt = {k: v for k, v in dlt.items() if v > FAST}
        if not dlt:
            continue
        ben += o["e"]; mins += o["e"] * sum(dlt.values()); need_ok += o["e"] * (o["need"] and "트램역" in dlt)
        per[stops[min(ss)[1]][1]] += o["e"]
        for k in dlt:
            kf[k] += o["e"]
        if "트램역" in dlt:
            tram_pop += o["pop"]
        if set(dlt) - {"트램역"}:
            life_e += o["e"]
    return {"더빨라진_노인": round(ben), "노인1명당_줄어든_분": round(mins / ben, 1) if ben else 0, "목적지별_빨라지는_노인": {k: round(v) for k, v in kf.items()},
            "트램에_처음_닿는_노인": round(need_ok), "트램_하루승차": round(2 * tram_pop * RAIL), "생활_하루승차": round(life_e * LIFE),
            "정류장별_빨라지는_노인": {n: round(v) for n, v in sorted(per.items(), key=lambda x: -x[1])}}

V = json.load(open(os.path.join(ROOT, "public/data/scenario/virtual_scenario.json")))
DIR = json.load(open(os.path.join(ROOT, "ppt/대화_분석/지선_방향별_경로.json")))["노선"]
DONG = {"석교 지선": "석교동", "산성 지선": "산성동"}
NEAR_LINE = g("N")["near_line"]
out = {}
for f in V["feeders"]:
    name = f["route"]["routeNo"]
    # 새: 갈 때 경로 위 정류장 → 올 때 경로 위 정류장
    r = DIR[name]; stops = []; base = 0.0
    for leg in ("갈때", "올때"):
        line = [tuple(p) for p in r[leg]["경로"]]
        for s in r[leg]["정류장"]:
            _, at = NEAR_LINE((s["lng"], s["lat"]), line)
            stops.append((base + at, s["이름"], (s["lng"], s["lat"])))
        base += r[leg]["길이_km"] * 1000
    m = MEAS[name]["방향"]; day = "하루 05~23시"
    bmin = sum(m[w]["시간대"][day]["분"] for w in m) / base   # 실측 하루 평균: 1 m 타는 데 걸리는 분
    new = evaluate(DONG[name], stops, base, bmin)
    out[name] = {"방향별": new, "한바퀴_분": r["한바퀴_분"], "버스": 6 if name == "석교 지선" else 7}
    print(name, "방향별   ", new["더빨라진_노인"], new["노인1명당_줄어든_분"], new["목적지별_빨라지는_노인"], new["트램에_처음_닿는_노인"], new["트램_하루승차"], new["생활_하루승차"])
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/지선_방향별_효과.json"), "w"), ensure_ascii=False, indent=1)
