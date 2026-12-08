# 후보 동마다 같은 규칙으로 지선을 하나 그려, 트램역 30분 밖 → 안으로 들어오는 노인을 같은 기준으로 비교
# 기준: 동별_트램접근_실측속도.py와 같음(도로 거리 · 노선별 실측 속도 · 노인 0.7 m/s · 걸어서 630 m · 대기 = 배차 ÷ 2)
# 지선 규칙(모든 동 같게): 시작 = 그 동 30분 밖 노인의 무게중심, 끝 = 도로로 가장 가까운 트램역, 최단 도로, 400 m마다 정류장,
#   8분 배차, 속도 = 전체 노선 실측 중앙값, 필요 대수 = (왕복 + 종점 10분) ÷ 8분 올림
# shortcut: 지선 하나 · 직선 경로라 실제 설계(석교 · 산성)보다 단순. 실제 설계 값은 FEEDER=1 결과(126번)와 나란히 본다.
# 20분 기준도 같이 낸다(밖20 · 안으로20). 절감_노인분 = 지선으로 줄어든 역까지 시간 × 노인 수(60분 상한).
# 실행: python3 ppt/대화_분석/지선_후보동_30분.py  (RAIL=1: 목적지 트램역 + 1호선 역, 동별_트램접근_실측속도.py를 RAIL=1로 먼저 실행)
import os, heapq, math, json
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "동별_트램접근_실측속도.py")
s = open(P).read(); s = s[:s.index("rows = {n: [] for n in D}")]
os.environ.pop("FEEDER", None)
g = {"__file__": P, "__name__": "x"}; exec(compile(s, P, "exec"), g)
G, XY, node, dij, D, R, L, SN, RIDS, ride, wait, SP, MED, DT = (g[k] for k in "G XY node dij D R L SN RIDS ride wait SP MED DT".split())
WALK, VW, INF = g["WALK"], g["VW"], g["INF"]
TN = {node(t)[0] for t in g["TRAM"]}
RAIL = bool(os.environ.get("RAIL"))
if RAIL:   # 철도역(트램 + 1호선) 기준: 30분 밖 노인 상위 12개 동 + 진잠
    RK = json.load(open(os.path.join(os.path.dirname(P), "동별_트램접근_실측속도_철도.json")))
    DONGS = list(dict.fromkeys([r["동"] for r in sorted(RK, key=lambda r: -r["밖30"])[:12]] + [r["동"] for r in sorted(RK, key=lambda r: -r["밖20"])[:12]] + ["진잠동"]))
else:
    DONGS = ["산성동", "노은1동", "석교동", "산내동", "노은3동", "진잠동"]
OA = {n: [] for n in DONGS}
for oa in R["oas"]:
    e = oa["properties"]["elderlyPop"] or 0
    if not e: continue
    c = L["centroid"](oa["geometry"])
    dn = next((n for n in DONGS if L["inside"](c[0], c[1], D[n]["geometry"])), None)
    if not dn: continue
    n0, o0 = node(c); W = dij([(n0, o0)], cut=WALK)
    walk = DT.get(n0, INF) + o0; bus = INF
    for n, x in W.items():
        for sid, o in SN.get(n, []):
            w = x + o
            if w > WALK: continue
            for rid in RIDS.get(sid, []):
                r = ride.get(rid, {}).get(sid, INF)
                if r < INF: bus = min(bus, w / VW + wait[rid] + r * 60 / (SP[rid] * 1000))
    OA[dn].append(dict(e=e, c=c, W=W, T=min(walk / VW, bus)))
def path_to_tram(src):
    dist, prev, pq = {src: 0}, {}, [(0, src)]
    while pq:
        x, u = heapq.heappop(pq)
        if x > dist[u]: continue
        if u in TN:
            p = [u]
            while p[-1] in prev: p.append(prev[p[-1]])
            return p[::-1], x
        for v, w, _ in G[u]:
            if x + w < dist.get(v, INF): dist[v] = x + w; prev[v] = u; heapq.heappush(pq, (x + w, v))
out = []
for dn in DONGS:
    os_ = OA[dn]; far = [o for o in os_ if o["T"] > 30]
    E = sum(o["e"] for o in os_); b30 = sum(o["e"] for o in far)
    cx = sum(o["e"] * o["c"][0] for o in far) / b30; cy = sum(o["e"] * o["c"][1] for o in far) / b30
    pth, Lm = path_to_tram(node((cx, cy))[0])
    cum = [0.0]
    for a, b in zip(pth, pth[1:]): cum.append(cum[-1] + min(w for v, w, _ in G[a] if v == b))
    stops, nxt = {}, 0.0
    for nd, x in zip(pth, cum):
        if x >= nxt: stops[nd] = Lm - x; nxt = x + 400
    v = MED * 1000 / 60   # m/분
    newT = lambda o: min([o["T"]] + [x / VW + 4 + stops[n] / v for n, x in o["W"].items() if n in stops])
    a30 = sum(o["e"] for o in far if newT(o) <= 30)
    b20 = sum(o["e"] for o in os_ if o["T"] > 20); a20 = sum(o["e"] for o in os_ if o["T"] > 20 and newT(o) <= 20)
    bus = math.ceil((2 * Lm / v + 10) / 8)
    sav = sum(o["e"] * max(0, min(o["T"], 60) - min(newT(o), 60)) for o in os_)  # 동 노인 전체가 줄인 시간(노인·분), 60분 상한
    out.append(dict(동=dn, 노인=round(E), 밖30=round(b30), 지선_km=round(Lm / 1000, 1), 필요_대수=bus, 안으로30=round(a30), 대당=round(a30 / bus), 밖20=round(b20), 안으로20=round(a20), 대당20=round(a20 / bus), 절감_노인분=round(sav), 대당_절감=round(sav / bus), 노인당_절감=round(sav / E, 1)))
    print(out[-1])
json.dump(out, open(os.path.join(os.path.dirname(P), "지선_후보동_30분" + ("_철도" if RAIL else "") + ".json"), "w"), ensure_ascii=False, indent=1)
