"""지선 3개 다시 짜기 — 출근이 아니라 '트램역 + 생활시설(병원급 이상·복지관·전통시장) 가기'가 목적, 기존 정류장만 사용.
  버스는 석교 4 · 산성 4 · 진잠 6대 고정(감차 추천안 14대), 배차는 트램 8분의 배수 16·24분.
  1) 지금 시간(집계구마다, 노인 0.7 m/s): 목적지 4종(트램역·병원·복지관·시장) 각각
       min(가장 가까운 곳까지 걷기, 485 m 안 정류장 → 기존 버스 한 번 → 목적지 300 m 안 정류장)   ← rank.py 트램역 시간과 같은 식
  2) 지선 시간: 485 m 안 지선 정류장까지 걷기 + 배차 ÷ 2 + 지선 타고(양방향) 목적지 300 m 안 첫 지선 정류장(또는 트램 종점)까지
  3) 효과 = Σ 노인 × (지금 − 지선 중 줄어든 시간, 60분에서 자름), 목적지 4종을 같은 무게로 더함
  4) 정류장 고르기: 후보 = 기존 버스 정류장만(동 안·사는 곳 300 m 안 + 동에서 3 km 안 생활시설 300 m 안). 버스 대수 안에서 효과가 가장 큰 정류장부터 하나씩.
     종점 = 노인 무게중심에서 가까운 트램 본선역 3곳 중 효과가 가장 큰 곳. 이 지선으로 더 빨라지는 노인이 없는 정류장은 세우지 않음.
  5) 탑승객 예측(두 갈래, 겹칠 수 있어 따로 보여 줌)
     - 트램역 가기: 트램역이 빨라진 사람(전 연령) × 1호선 역세권 원단위 0.209 × 현실화 0.5785 × 2(왕복)   ← feeder_fixed.py와 같음
     - 생활시설 가기: 생활시설이 빨라진 노인 × 대전 시내버스 평일 낮(10~16시) 승차 ÷ 대전 인구   ← 노인 통행 실측이 없어 '낮 시간 승차 = 생활 통행'으로 봄
  shortcut: 도로 대신 직선 × 1.3, 내린 정류장 → 시설 걷기와 갈아타기는 뺌(rank.py와 같음), 트램 타고 시설 가기는 뺌. SUMO 도로망으로 길이 확인 필요.
출력: ppt/feeder_life_result.json, ppt/지선_3개_생활시설.md     실행: python3 ppt/feeder_life.py
"""
import contextlib, io, json, math, os, runpy
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
with contextlib.redirect_stdout(io.StringIO()):
    F = runpy.run_path(os.path.join(ROOT, "ppt/feeder_fixed.py"))
R, dist, centroid, inside, t0, home = F["R"], F["dist"], F["centroid"], F["inside"], F["t0"], F["home"]
WALK_M, WMIN, BMIN, MAIN, STOPS, dong, RAIL = F["WALK_M"], F["WMIN"], F["BMIN"], F["MAIN"], F["STOPS"], F["dong"], F["RAIL"]
INF, NEAR, DETOUR, LAYOVER, CAP, CAP_T, FAR = float("inf"), 300, 1.3, 10, 57, 60, 3000
NEED_M = 700   # 트램에 못 가는 노인은 기존 정류장까지 조금 더(최대 700 m ≈ 22분) 걸어도 지선을 쓸 수 있게 — 정류장을 새로 안 짓는 대신
BUSES = {"석교동": 4, "산성동": 4, "진잠동": 6}
pt = lambda f: tuple(f["geometry"]["coordinates"])
DEST = {"병원": [(pt(f), f["properties"]["name"]) for f in J("public/data/medical/daejeon_hospitals.geojson")["features"] if f.get("geometry") and f["properties"].get("type") in ("병원", "종합병원")],
        "복지관": [(pt(f), f["properties"]["name"]) for f in J("public/data/welfare/daejeon_welfare_centers.geojson")["features"] if f.get("geometry") and f["properties"].get("orgType") == "복지관" and ("복지관" in f["properties"]["name"] or "노인" in f["properties"]["name"]) and "장애인" not in f["properties"]["name"]],  # 사회복지관·노인복지시설만(협의회·연구소 등 사무실 제외)
        "시장": [(pt(f), f["properties"]["name"]) for f in J("public/data/facilities/daejeon_markets.geojson")["features"] if f.get("geometry")]}
KINDS = ["트램역"] + list(DEST)

# 기존 버스 한 번으로 목적지(시설 300 m 안 정류장)까지: rank.py ride_to_tram을 목적지 종류별로
routes = {r["routeId"]: r for r in J("public/data/bus/bus_route_list.json")["routes"]}
seqs = J("public/data/bus/bus_route_stops.json")
def ride_to(seq, pts):
    xy = [(s["lng"], s["lat"]) for s in seq]; near = [any(dist(p, t) <= NEAR for t in pts) for p in xy]
    out = [INF] * len(xy)
    for i in range(len(xy) - 1, -1, -1):
        out[i] = 0 if near[i] else (dist(xy[i], xy[i + 1]) + out[i + 1] if i + 1 < len(xy) else INF)
    best = {}
    for s, d in zip(seq, out): best[s["stopId"]] = min(best.get(s["stopId"], INF), d)
    return best
RIDE = {k: {rid: ride_to(seq, [p for p, _ in v]) for rid, seq in seqs.items() if routes.get(rid, {}).get("intervalMin")} for k, v in DEST.items()}
WAIT = {rid: routes[rid]["intervalMin"] / 2 for rid in RIDE["병원"]}
SPT = [(pt(f), f["properties"]["stopId"], f["properties"]["routeIds"]) for f in STOPS]
def now(c, k):  # 지금 목적지 k까지 분: 걷기 vs 기존 버스 한 번
    walk = min(dist(c, p) for p, _ in DEST[k]) * WMIN; bus = INF
    for p, sid, rids in SPT:
        w = dist(c, p)
        if w <= WALK_M:
            for rid in rids:
                r = RIDE[k].get(rid, {}).get(sid, INF)
                if r < INF: bus = min(bus, w * WMIN + WAIT[rid] + r * BMIN)
    return min(walk, bus)

# 낮 시간 승차 원단위: 대전 시내버스 평일 10~16시 승차 ÷ 대전 인구
RS = J("public/data/bus/route_stop_ridership.json")["routes"]
DAY = sum(v["board"] for r in RS.values() for s in r["stops"].values() for h, v in s["byDay"].get("평일", {}).items() if "10:00" <= h <= "15:00")
POP = sum(o["properties"]["totalPop"] or 0 for o in R["oas"])
LIFE = DAY / POP

def plan(name, B):
    g = dong[name]["geometry"]; oas = []
    for oa in R["oas"]:
        e = oa["properties"]["elderlyPop"] or 0; c = centroid(oa["geometry"])
        if e and inside(c[0], c[1], g):
            T, need = t0(c); h_ = home(oa["geometry"], c)
            oas.append(dict(c=h_, e=e, pop=oa["properties"]["totalPop"] or 0, need=need, T=dict(트램역=T, **{k: now(c, k) for k in DEST})))
    wc = (sum(o["e"] * o["c"][0] for o in oas) / sum(o["e"] for o in oas), sum(o["e"] * o["c"][1] for o in oas) / sum(o["e"] for o in oas))
    # 후보: 기존 정류장만(같은 이름은 하나), 동 안·사는 곳 300 m 안·동 근처 생활시설 300 m 안
    fac_near = [(p, k, n) for k, v in DEST.items() for p, n in v if dist(p, wc) <= FAR]
    cand = {}
    for f in STOPS:
        p = pt(f); nm = f["properties"]["name"]
        same = [n for n in cand if n.split("#")[0] == nm]
        if any(dist(p, cand[n]) <= 200 for n in same): continue   # 길 건너 같은 이름 정류장은 하나만
        if same: nm = f"{nm}#{len(same) + 1}"
        fk = {k for q, k, _ in fac_near if dist(p, q) <= NEAR}
        if fk or inside(p[0], p[1], g) or any(dist(p, o["c"]) <= (NEED_M if o["need"] else NEAR) for o in oas): cand[nm] = p
    near_k = {nm: {k for k in DEST if any(dist(p, q) <= NEAR for q, _ in DEST[k])} for nm, p in cand.items()}
    walk = {nm: [dist(o["c"], p) for o in oas] for nm, p in cand.items()}

    def ev(pick, tp, h):
        order = sorted(pick, key=lambda n: -dist(cand[n], tp)); pts = [cand[n] for n in order] + [tp]
        leg = [dist(a, b) * DETOUR for a, b in zip(pts, pts[1:])]; pos = [sum(leg[:i]) for i in range(len(pts))]
        run = pos[-1] / 1000 / 14.4 * 60; buses = math.ceil((2 * run + LAYOVER) / h)
        tk = {"트램역": {len(order)}, **{k: {i for i, n in enumerate(order) if k in near_k[n]} | ({len(order)} if any(dist(tp, q) <= NEAR for q, _ in DEST[k]) else set()) for k in DEST}}
        gain, per = 0.0, defaultdict(lambda: dict(노인=0, 인구=0, 꼭필요=0, 트램인구=0, 생활노인=0, 줄어든={k: 0.0 for k in KINDS}))
        for j, o in enumerate(oas):
            ss = [(walk[n][j] * WMIN, i) for i, n in enumerate(order) if walk[n][j] <= (NEED_M if o["need"] else WALK_M)]
            if not ss: continue
            best = {}
            for k in KINDS:
                ts = [w + h / 2 + abs(pos[i] - pos[t]) * BMIN for w, i in ss for t in tk[k] if t != i]   # 타는 곳이 곧 시설 앞이면 지선이 필요 없음
                if ts: best[k] = min(ts)
            d = {k: min(o["T"][k], CAP_T) - min(best[k], CAP_T) for k in best if best[k] < o["T"][k]}
            if not d: continue
            i0 = min(ss)[1]; q = per[order[i0]]   # 그 노인이 쓰는 정류장 = 가장 가까운 지선 정류장
            q["노인"] += o["e"]; q["인구"] += o["pop"]; q["꼭필요"] += o["e"] * o["need"]
            if "트램역" in d: q["트램인구"] += o["pop"]
            if set(d) - {"트램역"}: q["생활노인"] += o["e"]
            for k, v in d.items(): q["줄어든"][k] += o["e"] * v
            gain += o["e"] * sum(d.values())
        return dict(order=order, km=pos[-1] / 1000, run=run, buses=buses, per=per, gain=gain, h=h, tp=tp)

    covd = lambda order: {j for j, o in enumerate(oas) if o["need"] and any(walk[n][j] <= NEED_M for n in order)}
    best = None
    for h in (16, 24):
        for tp, tn in sorted(MAIN, key=lambda m: dist(wc, m[0]))[:3]:
          for first in (True, False):   # 트램에 못 가는 노인을 먼저 덮는 안 / 안 덮는 안 둘 다 보고 더 빨라지는 노인이 많은 쪽
              pick, got = [], set()   # ① 트램에 못 가는 노인부터 덮고(버스 대수 안에서)
              for n in [] if not first else sorted(cand, key=lambda n: -sum(o["e"] for j, o in enumerate(oas) if o["need"] and walk[n][j] <= NEED_M)):
                  cov = {j for j, o in enumerate(oas) if o["need"] and walk[n][j] <= NEED_M}
                  if cov - got and ev(pick + [n], tp, h)["buses"] <= B: pick.append(n); got |= cov
              cur = ev(pick, tp, h)   # ② 그다음 노인 × 줄어든 시간이 가장 크게 느는 정류장
              while len(pick) < 12:
                  tries = [ev(pick + [n], tp, h) for n in cand if n not in pick]
                  tries = [t for t in tries if t["buses"] <= B and t["gain"] > cur["gain"] + 300]
                  if not tries: break
                  cur = max(tries, key=lambda t: t["gain"]); pick = cur["order"]
              # 지나가기만 하고 효과 없는 정류장은 빼기
              for n in list(cur["order"]):
                  t = ev([m for m in cur["order"] if m != n], tp, h)
                  if t["gain"] >= cur["gain"] - 1 and covd(t["order"]) >= covd(cur["order"]): cur = t
              cur.update(tn=tn, k=(sum(q["노인"] for q in cur["per"].values()), cur["gain"]))
              if best is None or cur["k"] > best["k"]: best = cur
    assert best["buses"] <= B
    stops = []
    for n in best["order"]:
        q = best["per"].get(n); p = cand[n]
        fac = sorted((dist(p, fp), k, fn) for k, v in DEST.items() for fp, fn in v if dist(p, fp) <= NEAR)
        stops.append(dict(정류장=n.split("#")[0], 좌표=p, 근처시설=[f"{fn}({k})" for _, k, fn in fac[:3]], 노인=q["노인"] if q else 0, 꼭필요노인=q["꼭필요"] if q else 0,
                          줄어든_분={k: round(v / q["노인"], 1) for k, v in q["줄어든"].items() if v} if q else {},
                          트램_하루승차=round(2 * q["트램인구"] * RAIL) if q else 0, 생활_하루승차=round(q["생활노인"] * LIFE) if q else 0))
    covered = {j for j, o in enumerate(oas) if any(walk[n][j] <= NEED_M for n in best["order"])}
    left = [dict(노인=o["e"], 근처정류장=min(STOPS, key=lambda f: dist(o["c"], pt(f)))["properties"]["name"]) for j, o in enumerate(oas) if o["need"] and j not in covered]
    tot = lambda k: round(sum(s[k] for s in stops))
    ben = sum(s["노인"] for s in stops)
    return dict(집계구=[dict(좌표=o["c"], 노인=o["e"], 꼭필요=o["need"]) for o in oas], 동=name, 버스=B, 배차=best["h"], 종점=best["tn"], 종점좌표=best["tp"],
                길이_km=round(best["km"], 1), 편도_분=round(best["run"], 1), 한바퀴_분=round(2 * best["run"] + LAYOVER), 필요버스=best["buses"],
                정류장=stops, 더빨라진_노인=ben, 노인1명당_줄어든_분=round(best["gain"] / ben, 1) if ben else 0,
                꼭필요노인=sum(o["e"] for o in oas if o["need"]), 꼭필요노인_덮음=sum(o["e"] for j, o in enumerate(oas) if o["need"] and j in covered), 못덮은_꼭필요노인=left,
                트램_하루승차=tot("트램_하루승차"), 생활_하루승차=tot("생활_하루승차"), 시간당_수송능력=round(CAP * 60 / best["h"]))

res = [plan(n, b) for n, b in BUSES.items()]
for x in res:
    assert all(not s["정류장"].startswith("새") for s in x["정류장"])   # 기존 정류장만
    assert x["필요버스"] <= x["버스"]
json.dump(dict(낮시간_승차원단위=round(LIFE, 4), 트램원단위=round(RAIL, 4), 지선=res), open(os.path.join(ROOT, "ppt/feeder_life_result.json"), "w"), ensure_ascii=False, indent=1)

f = lambda v: f"{round(v):,}"
md = ["# 지선 3개 — 트램역 + 생활시설 가기 (기존 정류장만, 석교 4 · 산성 4 · 진잠 6대)", "",
      "계산: `ppt/feeder_life.py` → `ppt/feeder_life_result.json`. 출근이 아니라 노인이 **트램역·병원·복지관·전통시장**에 빨리 가는 것을 목적으로 다시 짰다. 정류장은 새로 짓지 않고 **이미 있는 버스 정류장만** 쓴다.", "",
      "## 정하는 순서",
      "1. **지금 시간.** 동 안 집계구(노인이 사는 건물 중심)마다 목적지 4종(트램역·병원급 이상·복지관·전통시장) 각각 '걸어가기'와 '485 m 안 정류장에서 기존 버스 한 번' 중 빠른 시간. 노인 0.7 m/s.",
      "2. **지선 시간.** 485 m 안 지선 정류장까지 걷기 + 배차 ÷ 2 + 지선 타고 목적지 300 m 안 지선 정류장(트램은 종점)까지. 지선은 양방향으로 다니므로 시설이 정류장 앞뒤 어느 쪽이든 된다.",
      "3. **정류장.** 후보는 기존 정류장만(길 건너 같은 이름은 하나) — 동 안, 사는 곳 300 m 안, 동에서 3 km 안 생활시설 300 m 안. 버스 대수(배차 16·24분) 안에서 '노인 × 줄어든 시간(목적지 4종 합, 60분에서 자름)'이 가장 크게 느는 정류장부터 하나씩 넣는다. 단, 먼저 **걸어서도 버스 한 번으로도 트램에 못 가는 노인**이 사는 곳을 덮는다. 새 정류장을 안 짓는 대신 이 노인은 기존 정류장까지 최대 700 m(약 22분) 걷는 것으로 봤다(다른 노인은 485 m).",
      "4. **종점.** 노인이 사는 곳 가운데에서 가까운 트램 본선역 3곳 중 효과가 가장 큰 곳.",
      f"5. **탑승객 예측.** ① 트램역 가기 = 트램역이 빨라진 사람(전 연령) × 1호선 역세권 원단위 {RAIL:.3f}(0.209 × 현실화 0.5785) × 2(왕복). ② 생활시설 가기 = 생활시설이 빨라진 노인 × 대전 시내버스 평일 낮(10~16시) 승차 ÷ 대전 인구 = {LIFE:.3f}회/일. 노인 통행 실측이 없어 '낮 시간 버스 = 생활 통행'으로 본 가정이다.", ""]
for x in res:
    md += [f"## {x['동']} → {x['종점']} 트램역 (버스 {x['버스']}대)",
           f"- **배차 {x['배차']}분** · 길이 {x['길이_km']} km · 편도 {x['편도_분']:.0f}분 · 한 바퀴 {x['한바퀴_분']}분 → 필요 {x['필요버스']}대" + (" (예비 있음)" if x["필요버스"] < x["버스"] else ""),
           f"- 더 빨라지는 노인 **{f(x['더빨라진_노인'])}명**, 1명당 목적지 4종 합 {x['노인1명당_줄어든_분']}분 줄어듦",
           f"- 트램에 걸어서도 버스 한 번으로도 못 가는 노인 {f(x['꼭필요노인_덮음'])} / {f(x['꼭필요노인'])}명 덮음" + "".join(f" · 못 덮음: {d['근처정류장']} 근처 {d['노인']}명 → 수요응답형(DRT)" for d in x["못덮은_꼭필요노인"]),
           f"- **하루 탑승 예측: 트램역 가기 {f(x['트램_하루승차'])}명 + 생활시설 가기 {f(x['생활_하루승차'])}명** (시간당 수송능력 {x['시간당_수송능력']}명)", "",
           "| 순서 | 기존 정류장 | 근처 생활시설(300 m) | 이 정류장을 쓰는 노인 | 줄어드는 시간(노인 1명 평균) | 이유 |", "|---|---|---|---|---|---|"]
    for i, s in enumerate(x["정류장"], 1):
        cut = " · ".join(f"{k} {v:.0f}분" for k, v in s["줄어든_분"].items() if v >= 1) or "1분 안"
        why = []
        if s["근처시설"]: why.append("내려서 바로 " + "·".join(c.split("(")[1][:-1] for c in s["근처시설"]))
        if s["노인"]: why.append(f"노인 {f(s['노인'])}명 타는 곳")
        if s["꼭필요노인"]: why.append(f"그중 {f(s['꼭필요노인'])}명은 지금 트램에 못 감")
        md.append(f"| {i} | {s['정류장']} | {', '.join(s['근처시설']) or '-'} | {f(s['노인'])}명 | {cut if s['노인'] else '-'} | {'; '.join(why)} |")
    md += [f"| {len(x['정류장']) + 1} | **{x['종점']}** (트램 본선, 회차) | | | | 트램 8분 배차의 {x['배차'] // 8}배로 맞춰 갈아타기 |", ""]
md += ["## 합계",
       f"- 더 빨라지는 노인 {f(sum(x['더빨라진_노인'] for x in res))}명 · 하루 탑승 예측 트램역 {f(sum(x['트램_하루승차'] for x in res))} + 생활시설 {f(sum(x['생활_하루승차'] for x in res))}명 · 버스 {sum(x['필요버스'] for x in res)}대 / {sum(BUSES.values())}대",
       "", "## 이전안(출근·트램역만, 새 정류장 허용)과 다른 점",
       "- 새 정류장 없이 기존 정류장만 쓰므로 정류장에서 485 m 넘게 떨어진 마을은 덮지 못한다 → 그 노인은 수요응답형(DRT)으로.",
       "- 트램역만이 아니라 병원·복지관·시장 앞 정류장을 지나도록 골라, 트램을 안 타는 노인도 지선을 쓸 이유가 생긴다.",
       "", "## 한계",
       "- 도로 대신 직선 × 1.3. 산길·외곽은 실제로 더 길 수 있어 SUMO 도로망으로 확인해야 한다.",
       "- 기존 버스는 갈아타지 않는 한 번만 셌고, 내린 정류장에서 시설까지 걷는 시간과 트램 타고 시설 가기는 뺐다.",
       "- 생활시설 탑승 원단위는 전 연령 낮 시간 평균이라 실제 노인 통행과 다를 수 있다. 두 갈래 탑승은 같은 사람이 겹칠 수 있다."]
open(os.path.join(ROOT, "ppt/지선_3개_생활시설.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
