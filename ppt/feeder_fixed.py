"""지선 3개: 버스를 석교 4·산성 4·진잠 6대로 고정하고, 그 대수로 배차를 지킬 수 있는 거리 안에서 정류장·이유·탑승객 예측.
  - 배차 h(트램 8분의 배수 16·24분)마다 갈 수 있는 편도 최대 = (버스 × h − 회차 10분) ÷ 2 분, 14.4 km/h, 직선 × 1.3
  - 정류장 고르기: feeder_plan.py와 같음(꼭 필요한 노인부터 485 m 안으로 덮고 → 노인 시간 단축이 큰 정류장 → 지나는 길 150 m 안 기존 정류장)
  - 탑승객 예측(트램 이용 예측과 같은 원단위): 지선이 더 빠른 집계구 인구 × 1호선 역세권 주민 1명당 하루 승차 0.209 × 현실화 계수 0.5785
    → 지선으로 트램역에 빨리 닿게 된 사람이 역 주변 주민처럼 철도를 탄다고 봄. 갈 때·올 때 지선을 타므로 × 2
  - 첨두: 대전 시내버스 평일 승차 중 가장 붐비는 1시간 비율로 시간당 승객 → 지선 수송능력(57명 × 시간당 대수)과 비교
  shortcut: 노인·일반인 모두 노인 걷는 속도(0.7 m/s)로 '더 빠른가'를 판단(일반인은 보수적), 신설 정류장은 집계구 중심. 도로 경로는 SUMO로 확인.
출력: ppt/feeder_fixed_result.json, ppt/지선_3개_추천정류장.md     실행: python3 ppt/feeder_fixed.py
"""
import contextlib, io, json, math, os, runpy
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
with contextlib.redirect_stdout(io.StringIO()):
    F = runpy.run_path(os.path.join(ROOT, "ppt/feeder_plan.py"))
R, dist, centroid, inside, t0, seg_d = F["R"], F["dist"], F["centroid"], F["inside"], F["t0"], F["seg_d"]
WALK_M, WMIN, BMIN, MAIN, STOPS, dong = F["WALK_M"], F["WMIN"], F["BMIN"], F["MAIN"], F["STOPS"], F["dong"]
DETOUR, LAYOVER, CAP, CAP_T = 1.3, 10, 57, 60
TR = J("public/data/tram/tram_ridership_estimate.geojson"); RAIL = TR["globalRatio"] * TR["realismFactor"]   # 0.209 × 0.5785
BUSES = {"석교동": 4, "산성동": 4, "진잠동": 6}

# 대전 시내버스 평일 시간대별 승차(실측) → 가장 붐비는 1시간 비율
RS = J("public/data/bus/route_stop_ridership.json")["routes"]
hour = defaultdict(float)
for r in RS.values():
    for s in r["stops"].values():
        for h, v in s["byDay"].get("평일", {}).items(): hour[h] += v["board"]
PEAK = max(hour.values()) / sum(hour.values())
# 정류장 이유에 붙일 근처 시설(300 m 안)
FAC = [(f["geometry"]["coordinates"], f["properties"]["name"]) for p, keep in (("public/data/medical/daejeon_hospitals.geojson", lambda q: q["type"] != "의원"),
       ("public/data/welfare/daejeon_welfare_centers.geojson", lambda q: True), ("public/data/facilities/daejeon_markets.geojson", lambda q: True))
       for f in J(p)["features"] if f.get("geometry") and keep(f["properties"])]

# 건물 위치: 집계구에서 사람이 사는 곳을 집계구 경계 중심 대신 건물 중심 평균으로 잡음(산이 넓은 집계구의 중심은 빈 산일 수 있음)
BLD = [tuple(sum(v) / len(v) for v in zip(*f["geometry"]["coordinates"][0])) for f in J("public/data/buildings/daejeon_buildings_official.geojson")["features"] if f["geometry"]["type"] == "Polygon"]
def home(geom, c):
    xs = [p[0] for poly in ([geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]) for p in poly[0]]
    ys = [p[1] for poly in ([geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]) for p in poly[0]]
    b = [q for q in BLD if min(xs) <= q[0] <= max(xs) and min(ys) <= q[1] <= max(ys) and inside(q[0], q[1], geom)]
    return (sum(q[0] for q in b) / len(b), sum(q[1] for q in b) / len(b)) if b else c

def plan(name, B):
    g = dong[name]["geometry"]
    oas = []
    for oa in R["oas"]:
        e = oa["properties"]["elderlyPop"] or 0; c = centroid(oa["geometry"])
        if e and inside(c[0], c[1], g):
            T, need = t0(c)   # 지금 시간·'꼭 필요' 여부는 rank.py와 같게 집계구 중심으로
            oas.append(dict(c=home(oa["geometry"], c), e=e, pop=oa["properties"]["totalPop"] or 0, T=T, need=need))
    need = [o for o in oas if o["need"]]
    cand = {}
    for i, o in enumerate(need):
        near = min(STOPS, key=lambda f: dist(o["c"], f["geometry"]["coordinates"]))
        cand[f"새 정류장({near['properties']['name']} 근처 {dist(o['c'], near['geometry']['coordinates']):.0f} m)"] = (o["c"], frozenset(j for j, q in enumerate(need) if dist(q["c"], o["c"]) <= WALK_M))
    for f in STOPS:
        p = f["geometry"]["coordinates"]; nm = f["properties"]["name"]
        cov = frozenset(i for i, o in enumerate(need) if dist(o["c"], p) <= WALK_M)
        if nm not in cand and (cov or inside(p[0], p[1], g) or any(dist(p, o["c"]) <= 300 for o in oas)): cand[nm] = (p, cov)
    wc = (sum(o["e"] * o["c"][0] for o in need) / sum(o["e"] for o in need), sum(o["e"] * o["c"][1] for o in need) / sum(o["e"] for o in need))

    def ev(stops, tp, h):
        order = sorted(stops, key=lambda s: -dist(s[1], tp)); pts = [p for _, p in order] + [tp]
        leg = [dist(a, b) * DETOUR for a, b in zip(pts, pts[1:])]; to = [sum(leg[i:]) for i in range(len(order))]
        run = sum(leg) / 1000 / 14.4 * 60; buses = math.ceil((2 * run + LAYOVER) / h)
        per = defaultdict(lambda: dict(노인=0, 꼭필요=0, 인구=0, 지금=0.0, 지선=0.0))
        for o in oas:
            ts = [(dist(o["c"], p) * WMIN + h / 2 + d * BMIN, n) for (n, p), d in zip(order, to) if dist(o["c"], p) <= WALK_M]
            if ts and min(ts)[0] < o["T"]:
                t, n = min(ts); q = per[n]
                q["노인"] += o["e"]; q["꼭필요"] += o["e"] * o["need"]; q["인구"] += o["pop"]; q["지금"] += o["e"] * min(o["T"], CAP_T); q["지선"] += o["e"] * min(t, CAP_T)
        gain = sum(q["지금"] - q["지선"] for q in per.values())
        return dict(order=order, km=sum(leg) / 1000, run=run, buses=buses, per=per, gain=gain)

    best = None
    alt = {}
    for h in (16, 24, 32):
        for tp, tn in sorted(MAIN, key=lambda m: dist(wc, m[0]))[:3]:
            pick, covered = [], set()
            for nm, (p, cov) in sorted(cand.items(), key=lambda kv: -sum(need[i]["e"] for i in kv[1][1])):   # 꼭 필요한 노인부터, 대수 안에서
                if cov - covered and ev(pick + [(nm, p)], tp, h)["buses"] <= B: pick.append((nm, p)); covered |= cov
            cur = ev(pick, tp, h) if pick else dict(gain=0)
            while len(pick) < 10:
                tries = [(ev(pick + [(nm, p)], tp, h), (nm, p)) for nm, (p, _) in cand.items() if nm not in dict(pick)]
                tries = [t for t in tries if t[0]["buses"] <= B and t[0]["gain"] > cur["gain"] + 500]
                if not tries: break
                cur, add = max(tries, key=lambda t: t[0]["gain"]); pick.append(add)
            path = [p for _, p in ev(pick, tp, h)["order"]] + [tp]
            for nm, (p, _) in cand.items():
                if nm not in dict(pick) and not nm.startswith("새") and inside(p[0], p[1], g) and min(seg_d(p, a, b) for a, b in zip(path, path[1:])) <= 150:
                    if ev(pick + [(nm, p)], tp, h)["buses"] <= B: pick.append((nm, p))
            e_ = ev(pick, tp, h); e_.update(left=[(round(need[i]["e"]), min(STOPS, key=lambda f: dist(need[i]["c"], f["geometry"]["coordinates"]))["properties"]["name"]) for i in range(len(need)) if i not in covered], h=h, tn=tn, tp=tp, need_all=sum(o["e"] for o in need), need_cov=sum(need[i]["e"] for i in covered))
            k = (sum(q["노인"] for q in e_["per"].values()), -h)   # 지선이 더 빠른 노인이 가장 많은 안 (배차 32분은 노인이 너무 오래 기다려 비교용만)
            if h not in alt or k > alt[h]["k"]: alt[h] = dict(e_, k=k)
            if h <= 24 and (best is None or k > best["k"]): best = dict(e_, k=k)
    assert best["buses"] <= B
    stops = []
    for n, p in best["order"]:
        q = best["per"].get(n)
        if not q: continue   # 지나가기만 하고 이 정류장이 더 빠른 노인이 없으면 세우지 않음
        fac = sorted((dist(p, fp), fn) for fp, fn in FAC if dist(p, fp) <= 300)
        stops.append(dict(정류장=n, 좌표=p, 노인=q["노인"], 꼭필요노인=q["꼭필요"], 인구=q["인구"],
                          지금_분=round(q["지금"] / q["노인"], 1) if q["노인"] else None, 지선_분=round(q["지선"] / q["노인"], 1) if q["노인"] else None,
                          하루승차_예측=round(2 * q["인구"] * RAIL), 근처시설=[fn for _, fn in fac[:2]]))
    day = sum(s["하루승차_예측"] for s in stops)
    dots = [dict(좌표=o["c"], 노인=o["e"], 꼭필요=o["need"]) for o in oas]   # 지도용(사는 곳 = 건물 중심)
    return dict(집계구=dots, 동=name, 버스=B, 배차=best["h"], 종점=best["tn"], 길이_km=round(best["km"], 1), 편도_분=round(best["run"], 1),
                한바퀴_분=round(2 * best["run"] + LAYOVER), 필요버스=best["buses"], 꼭필요노인=best["need_all"], 꼭필요노인_덮음=best["need_cov"],
                못덮은_꼭필요노인=[dict(노인=e, 근처정류장=n) for e, n in best["left"]], 정류장=stops, 하루승차_예측=day,
                첨두1시간_한방향=round(day * PEAK / 2), 시간당_수송능력=round(CAP * 60 / best["h"]),
                배차별=[dict(배차=h, 종점=a["tn"], 길이_km=round(a["km"], 1), 필요버스=a["buses"], 꼭필요노인_덮음=a["need_cov"], 지선이_더빠른_노인=sum(q["노인"] for q in a["per"].values())) for h, a in sorted(alt.items())])

res = [plan(n, b) for n, b in BUSES.items()]
for x in res: assert x["첨두1시간_한방향"] <= x["시간당_수송능력"], x["동"]
json.dump(dict(첨두비율=round(PEAK, 3), 지선=res), open(os.path.join(ROOT, "ppt/feeder_fixed_result.json"), "w"), ensure_ascii=False, indent=1)

f = lambda v: f"{v:,}"
tm = lambda v: "60분 넘음" if v and v >= CAP_T else f"{v:.0f}분"
md = ["# 지선 3개 추천 정류장 · 이유 · 탑승객 예측 (석교동 4대 · 산성동 4대 · 진잠동 6대)", "",
      "계산: `ppt/feeder_fixed.py` → `ppt/feeder_fixed_result.json`. 노인 0.7 m/s, 트램 전환 가정 없음, 버스 14대(감차 추천안) 전부 지선에 씀.", "",
      "## 정하는 순서",
      "1. **배차 → 갈 수 있는 거리.** 버스 대수가 정해져 있으니, 배차(트램 8분의 배수 16·24분)마다 한 바퀴에 쓸 수 있는 시간이 정해진다. 한 바퀴 = 편도 × 2 + 회차 10분 ≤ 버스 × 배차. 14.4 km/h, 길이는 직선 × 1.3.",
      "   - 4대·16분: 편도 27분(약 6.5 km)까지 · 4대·24분: 43분(10.3 km) · 6대·16분: 43분(10.3 km) · 6대·24분: 67분(16 km)",
      "2. **정류장.** 그 거리 안에서 ① 걸어서도 버스 한 번으로도 트램에 못 가는 노인이 사는 곳(걸어서 485 m 안) ② 노인 시간 단축이 큰 곳 ③ 지나는 길 150 m 안 기존 정류장 순으로 고른다. 지선이 더 빠른 노인이 없는 정류장은 세우지 않는다.",
      "   - 새 정류장 자리는 그 집계구 건물들의 중심(사람이 사는 곳)이다. 괄호는 가장 가까운 기존 정류장과 거리.",
      "3. **배차 고르기.** 16·24분 중 지선이 더 빠른 노인이 가장 많은 쪽. 32분은 노인이 너무 오래 기다려 비교로만 봤다.",
      f"4. **탑승객 예측.** 트램 이용 예측(89,813명)과 같은 원단위: 지선이 더 빠른 사람(전 연령) × 1호선 역세권 주민 1명당 하루 승차 {TR['globalRatio']:.3f} × 현실화 계수 {TR['realismFactor']} × 2(갈 때·올 때). 가장 붐비는 1시간은 대전 시내버스 평일 승차의 {100 * PEAK:.1f}%, 한 방향만 셈.", ""]
for x in res:
    md += [f"## {x['동']} → {x['종점']} 트램역 (버스 {x['버스']}대)",
           f"- **배차 {x['배차']}분** · 길이 {x['길이_km']} km · 편도 {x['편도_분']:.0f}분 · 한 바퀴 {x['한바퀴_분']}분 → 필요 {x['필요버스']}대" + (f" (1대 예비)" if x["필요버스"] < x["버스"] else ""),
           f"- 꼭 필요한 노인 {f(x['꼭필요노인_덮음'])} / {f(x['꼭필요노인'])}명 덮음" + ("".join(f" · 못 덮음: {d['근처정류장']} 근처 {d['노인']}명 → 수요응답형(DRT) 권장" for d in x["못덮은_꼭필요노인"])),
           f"- **하루 탑승 예측 {f(x['하루승차_예측'])}명** · 가장 붐비는 1시간 한 방향 {x['첨두1시간_한방향']}명 / 수송능력 {x['시간당_수송능력']}명 → 여유", "",
           "| 순서 | 정류장 | 이 정류장이 가장 빠른 노인 | 그중 지금 트램에 못 가는 노인 | 트램역까지 지금 → 지선 | 하루 탑승 예측 | 이유 |", "|---|---|---|---|---|---|---|"]
    for i, s in enumerate(x["정류장"], 1):
        why = []
        if s["꼭필요노인"]: why.append(f"걸어서도 버스 한 번으로도 트램에 못 가는 노인 {s['꼭필요노인']}명")
        if s["노인"] - s["꼭필요노인"] > 0: why.append(f"지금보다 {s['지금_분'] - s['지선_분']:.0f}분 빨라지는 노인 {s['노인'] - s['꼭필요노인']}명" if s['지금_분'] - s['지선_분'] >= 1 else f"지나는 길, 조금(1분 안) 빨라지는 노인 {s['노인'] - s['꼭필요노인']}명")
        if s["근처시설"]: why.append("근처 " + "·".join(s["근처시설"]))
        md.append(f"| {i} | {s['정류장']} | {f(s['노인'])}명 | {f(s['꼭필요노인'])}명 | {tm(s['지금_분'])} → {tm(s['지선_분'])} | {f(s['하루승차_예측'])}명 | {'; '.join(why)} |")
    md += [f"| {len(x['정류장']) + 1} | **{x['종점']}** (트램 본선, 회차) | | | | | 트램 8분 배차의 {x['배차'] // 8}배로 맞춰 갈아타기 |", "",
           "배차를 바꾸면: " + " · ".join(f"{a['배차']}분 → {a['필요버스']}대, {a['길이_km']} km, 종점 {a['종점'].split('(')[0]}, 지선이 더 빠른 노인 {f(a['지선이_더빠른_노인'])}명, 꼭 필요한 노인 {f(a['꼭필요노인_덮음'])}명 덮음" for a in x["배차별"]), ""]
md += ["## 합계",
       f"- 지선이 더 빠른 노인 {f(sum(s['노인'] for x in res for s in x['정류장']))}명 · 하루 탑승 예측 {f(sum(x['하루승차_예측'] for x in res))}명 · 버스 {sum(x['필요버스'] for x in res)}대 사용 / {sum(BUSES.values())}대",
       "", "## 한계",
       "- 도로 대신 직선 × 1.3. 산길·외곽은 실제로 더 길 수 있어 SUMO 도로망으로 확인해야 한다.",
       "- '지선이 더 빠른가'는 모두 노인 걸음(0.7 m/s)으로 판단했다. 탑승객 예측의 원단위는 1호선 역세권 평균이라, 노인이 많은 동은 출근 통행이 적어 이보다 적을 수 있다.",
       f"- 지금 시간이 {CAP_T}분 넘는 노인은 {CAP_T}분으로 잘라 셌다. 걸어서 수 km인 먼 마을은 지선으로도 1시간 가까이 걸려 수요응답형(DRT)이 맞다.",
       "- 지선 정류장이 같은 동 안에서 서로 가까우면(예: 석교동행정복지센터 근처 2곳) 실제로는 하나로 합쳐도 된다."]
open(os.path.join(ROOT, "ppt/지선_3개_추천정류장.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
