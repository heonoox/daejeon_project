# RAIL=1: 목적지를 트램역 + 1호선 역으로 → 파일 이름에 _철도
# FEEDER=1: 석교 · 산성 지선(방향별 정류장, 8분, 지선 길 실측 하루 속도)을 노선에 더해 계산 → ..._지선.json
# 동별_트램접근_실측.py와 같은 계산에서 버스 속도만 14.4 km/h → 노선별 교통포털 평일 실측 속도(구간 속도 05~23시 조화평균, 없는 노선은 전체 중앙값)
# 걷기: 집계구 중심 → 정류장·트램역 도로 최단거리(노인 0.7 m/s, 걸어서 15분 = 630 m 안 정류장)
# 버스: 노선 정류장 순서대로 정류장 사이 도로 최단거리 합(14.4 km/h), 트램역까지 걸어서 390 m(=300 m × 1.3) 안 정류장에서 내림, 대기 = 배차 ÷ 2
# shortcut: 도로는 양방향(일방통행 무시), 고속도로·도시고속도로 제외, 점 → 가장 가까운 도로 꼭짓점까지는 직선으로 더함. 인도 전용 길(공원·단지 안 길)은 도로망에 없어 걷기가 조금 길게 나올 수 있음.
# 실행: python3 ppt/대화_분석/동별_트램접근_실측.py → ppt/대화_분석/동별_트램접근_실측.json, ppt/동별_트램접근_실측.md
import heapq, json, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
src = open(os.path.join(ROOT, "ppt/feeder_road_stops.py")).read(); N = {"__file__": os.path.join(ROOT, "ppt/feeder_road_stops.py")}
exec(src[:src.index("def path(")], N)
G, XY, snap, d = N["G"], N["XY"], N["snap"], N["d"]
src = open(os.path.join(ROOT, "ppt/feeder_life.py")).read(); L = {"__file__": os.path.join(ROOT, "ppt/feeder_life.py")}
exec(src[:src.index("def plan(")], L)
R = L["R"]; D = L["dong"]
WALK, NEAR, VW, BMIN, INF = 630, 390, 0.7 * 60, 60 / 14400, float("inf")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
TRAM = [tuple(f["geometry"]["coordinates"]) for f in J("public/data/tram/daejeon_tram_stations.geojson")["features"]]
SUB = [tuple(f["geometry"]["coordinates"]) for f in J("public/data/subway/daejeon_subway_stations.geojson")["features"]]
if os.environ.get("RAIL"): TRAM = TRAM + SUB   # RAIL=1: 트램역 + 1호선 역 중 가까운 곳(철도역)

def dij(srcs, cut=INF, goal=None):  # srcs: [(node, 시작거리)]
    dist = {}; pq = [(x, n) for n, x in srcs]; heapq.heapify(pq)
    while pq:
        x, u = heapq.heappop(pq)
        if u in dist: continue
        dist[u] = x
        if u == goal or x > cut: break
        for v, w, _ in G[u]:
            if v not in dist: heapq.heappush(pq, (x + w, v))
    return dist
def node(p):
    try: n = snap(p)
    except ValueError: n = min(XY, key=lambda k: d(XY[k], p))   # 대전 도로망 밖(계룡·세종 등) 정류장
    return n, d(XY[n], p)
DT = dij([node(t) for t in TRAM])                     # 도로 꼭짓점 → 가장 가까운 트램역 걷는 거리
for k in list(N["cell"]): N["cell"][k] = [n for n in N["cell"][k] if n in DT]   # 끊긴 도로 조각엔 붙이지 않음
for n in [n for n in XY if n not in DT]: del XY[n]
DS = dij([node(s) for s in SUB])
# 정류장: 꼭짓점별로 모음
SN = {}
for f in L["STOPS"]:
    p = tuple(f["geometry"]["coordinates"]); n, o = node(p)
    SN.setdefault(n, []).append((f["properties"]["stopId"], o))
stopnode = {sid: (n, o) for n, v in SN.items() for sid, o in v}
# 노선: 정류장 → 트램역 근처 정류장까지 도로 거리
seg = {}
def road(a, b):
    if (a, b) not in seg: seg[a, b] = seg[b, a] = dij([(a, 0)], goal=b).get(b, INF)
    return seg[a, b]
SEG = json.load(open(os.path.join(ROOT, "public/data/bus/route_segment_speed.json")))["routes"]
FEED = {}
if os.environ.get("FEEDER"):
    DIRS = json.load(open(os.path.join(ROOT, "ppt/대화_분석/지선_방향별_경로.json")))["노선"]
    MS = json.load(open(os.path.join(ROOT, "ppt/대화_분석/지선_실측속도_방향별.json")))
    for nm, r in DIRS.items():
        for leg in ("갈때", "올때"):
            rid = f"F_{nm}_{leg}"; FEED[rid] = MS[nm]["방향"][leg]["시간대"]["하루 05~23시"]["속도"]
            L["seqs"][rid] = [{"stopId": x["stopId"], "lng": x["lng"], "lat": x["lat"]} for x in r[leg]["정류장"]]
            L["routes"][rid] = {"intervalMin": 8}
def hspeed(rid):
    v = [w for sg in SEG.get(rid, {}).get("segments", {}).values() for k, w in (sg.get("평일") or {}).items() if "05" <= k[:2] <= "23" and w]
    return len(v) / sum(1 / x for x in v) if v else None
SP = {rid: hspeed(rid) for rid in L["seqs"]}
import statistics
MED = statistics.median([v for v in SP.values() if v])
print("실측 속도 노선", sum(1 for v in SP.values() if v), "/", len(SP), "중앙", round(MED, 1), "km/h")
SP = {k: v or MED for k, v in SP.items()}; SP.update(FEED)
ride, wait = {}, {}
for rid, seq in L["seqs"].items():
    iv = L["routes"].get(rid, {}).get("intervalMin")
    if not iv: continue
    ns = [stopnode.get(s["stopId"]) or node((s["lng"], s["lat"])) for s in seq]
    near = [DT.get(n, INF) + o <= NEAR for n, o in ns]
    out = [INF] * len(ns)
    for i in range(len(ns) - 1, -1, -1):
        out[i] = 0 if near[i] else (road(ns[i][0], ns[i + 1][0]) + out[i + 1] if i + 1 < len(ns) else INF)
    best = {}
    for s, x in zip(seq, out): best[s["stopId"]] = min(best.get(s["stopId"], INF), x)
    ride[rid], wait[rid] = best, iv / 2
RIDS = {f["properties"]["stopId"]: f["properties"]["routeIds"] for f in L["STOPS"]}
RIDS = {k: list(v) for k, v in RIDS.items()}
for rid in FEED:
    for x in L["seqs"][rid]: RIDS.setdefault(x["stopId"], []).append(rid)
rows = {n: [] for n in D}
for oa in R["oas"]:
    e = oa["properties"]["elderlyPop"] or 0
    if not e: continue
    c = L["centroid"](oa["geometry"])
    dn = next((n for n, f in D.items() if L["inside"](c[0], c[1], f["geometry"])), None)
    if not dn: continue
    n0, o0 = node(c); W = dij([(n0, o0)], cut=WALK)
    walk = DT.get(n0, INF) + o0; bus = INF; bm = INF
    for n, x in W.items():
        for sid, o in SN.get(n, []):
            w = x + o
            if w > WALK: continue
            bm = min(bm, w)
            for rid in RIDS.get(sid, []):
                r = ride.get(rid, {}).get(sid, INF)
                if r < INF: bus = min(bus, w / VW + wait[rid] + r * 60 / (SP[rid] * 1000))
    T = min(walk / VW, bus); need = bus == INF and walk > WALK
    rows[dn].append((e, T, need, DS.get(n0, INF) + o0 <= WALK, bm if bm < INF else min(L["dist"](c, q) for q in [tuple(f["geometry"]["coordinates"]) for f in L["STOPS"]]) * 1.3, walk))
out = []
for n, rs in rows.items():
    E = sum(r[0] for r in rs)
    if not E: continue
    o20 = sum(e for e, T, nd, *_ in rs if nd or T > 20); o30 = sum(e for e, T, nd, *_ in rs if nd or T > 30)
    out.append(dict(동=n, 구=D[n]["properties"]["gu"], 노인=round(E), 못감=round(sum(e for e, _, nd, *_ in rs if nd)), 밖20=round(o20), 밖30=round(o30),
                    밖20_비율=round(100 * o20 / E), 밖30_비율=round(100 * o30 / E), 트램역_km=round(sum(r[0] * r[5] for r in rs) / E / 1000, 1),
                    버스정류장_m=round(sum(r[0] * r[4] for r in rs) / E), 지하철_걸어서=round(100 * sum(r[0] for r in rs if r[3]) / E),
                    평균_분=round(sum(r[0] * min(r[1], 60) for r in rs) / E, 1)))
assert len(out) > 70 and all(r["밖20"] >= r["밖30"] for r in out)
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/동별_트램접근_실측속도" + ("_철도" if os.environ.get("RAIL") else "") + ("_지선" if FEED else "") + ".json"), "w"), ensure_ascii=False, indent=1)
B = sorted(out, key=lambda r: -r["밖30"])
print("대전 노인", sum(r["노인"] for r in out), "30분 밖", sum(r["밖30"] for r in out), "20분 밖", sum(r["밖20"] for r in out), "못감", sum(r["못감"] for r in out))
print("30분 밖 20% 넘는 동", sum(1 for r in out if r["밖30_비율"] >= 50))
for i, r in enumerate(B[:15], 1): print(i, r["동"], r["노인"], r["밖30"], r["밖30_비율"], r["밖20"], r["못감"], r["트램역_km"])
for r in out:
    if r["동"] in ("석교동", "산성동", "산내동"): print("*", r)
