# 동별 트램 접근 순위 — 직선 × 1.3 대신 실제 도로(국가 표준노드링크) 거리로 다시 계산해 직선 순위와 비교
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
                if r < INF: bus = min(bus, w / VW + wait[rid] + r * BMIN)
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
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/동별_트램접근_실측.json"), "w"), ensure_ascii=False, indent=1)
# 직선 순위(동별_트램접근_순위.json)와 비교한 md
A = {r["동"]: r for r in J("ppt/대화_분석/동별_트램접근_순위.json")}; B = {r["동"]: r for r in out}
rk = lambda S, k: {n: i for i, n in enumerate(sorted(S, key=lambda n: -S[n][k]), 1)}
TG = {"석교동", "산성동", "진잠동"}
md = ["# 동별 트램 접근 — 직선 vs 실측(도로망) 거리", "",
      "계산: `python3 ppt/대화_분석/동별_트램접근_실측.py`. 직선판(`ppt/동별_트램접근_순위.md`)과 같은 식에서 거리만 바꿈.",
      "- **걷기:** 집계구 중심 → 정류장·트램역까지 도로(국가 표준노드링크) 최단거리. 노인 0.7 m/s, 걸어서 15분(630 m) 안 정류장만.",
      "- **버스:** 노선 정류장 순서대로 정류장 사이 도로 최단거리 합, 14.4 km/h. 트램역에서 걸어서 390 m 안 정류장에서 내림. 대기 = 배차 ÷ 2.",
      "- 한계: 도로망에 골목·공원길·단지 안 길이 없어 걷기가 실제보다 조금 길 수 있음(집계구 → 트램역 도로/직선 비 중앙값 1.45, 직선판 가정 1.3). 일방통행 무시.", "",
      f"대전 전체: 20분 밖 {sum(r['밖20'] for r in A.values()):,} → **{sum(r['밖20'] for r in B.values()):,}명**, 30분 밖 {sum(r['밖30'] for r in A.values()):,} → **{sum(r['밖30'] for r in B.values()):,}명**, 못 감 {sum(r['못감'] for r in A.values()):,} → **{sum(r['못감'] for r in B.values()):,}명**", ""]
for k, t, m in [("밖20", "20분 밖 노인 수", 25), ("밖30", "30분 밖 노인 수", 20), ("못감", "못 감(걸어서도 버스 한 번으로도 트램 못 감)", 20)]:
    ra, rb = rk(A, k), rk(B, k)
    md += [f"## {t} 순위 (실측)", "", "| 실측 순위 | 직선 순위 | 동 | 구 | 노인 | 직선 | **실측** | 실측 비율 | 가까운 정류장(도로) | 트램역(도로) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n in sorted(B, key=lambda n: -B[n][k])[:m]:
        r = B[n]; md.append(f"| {rb[n]} | {ra[n]} | {'★' if n in TG else ''}{n} | {r['구']} | {r['노인']:,} | {A[n][k]:,} | **{r[k]:,}** | {round(100 * r[k] / r['노인'])}% | {r['버스정류장_m']} m | {r['트램역_km']} km |")
    md += [""] + [f"- {n}: 직선 {ra[n]}위 → 실측 **{rb[n]}위** ({A[n][k]:,} → {B[n][k]:,}명)" for n in sorted(TG)] + [""]
open(os.path.join(ROOT, "ppt/동별_트램접근_실측.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
