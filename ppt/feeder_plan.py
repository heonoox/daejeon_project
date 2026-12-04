"""지선 3개 다시 짜기 (석교동·산성동·진잠동, 트램 전환 가정 없음, 버스 14대 안).
  1) 동 안 집계구마다 노인이 지금 트램역까지 가는 시간 T0 = min(걷기, 버스 한 번)  (rank.py와 같은 식, 노인 0.7 m/s)
  2) 지선이 꼭 필요한 노인 = 걸어서도 버스 한 번으로도 트램에 못 가는 집계구 노인 (rank.py ②와 같은 정의)
  3) 정류장 고르기: 기존 버스 정류장 중, 그 노인을 걸어서 485 m(직선) 안에 가장 많이 덮는 곳부터 최대 MAX_STOPS곳
  4) 순서: 정류장을 모든 순서로 놓아 보고 트램역(본선)까지 길이가 가장 짧은 순서. 종점 트램역은 가까운 본선역 3곳 중 효과 ÷ 버스가 가장 큰 곳
  5) 길이 = 직선 × 1.3, 속도 14.4 km/h, 한 바퀴 = 편도 × 2 + 회차 10분, 버스 = 올림(한 바퀴 ÷ 배차). 배차는 트램 8분의 배수(16·24분)
  6) 효과: 지선이 더 빠른 노인 = 걷기(정류장까지) + 배차 ÷ 2 + 지선 탑승 < T0
  shortcut: 도로 대신 직선 × 1.3, 정류장 사이 정차 시간은 14.4 km/h에 포함(102번 실측 평균 속도). 실제 도로 경로는 SUMO 도로망으로 확인.
출력: ppt/feeder_plan_result.json, ppt/지선_3개_다시짜기.md     실행: python3 ppt/feeder_plan.py
"""
import contextlib, io, itertools, json, math, os, runpy
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
with contextlib.redirect_stdout(io.StringIO()):
    R = runpy.run_path(os.path.join(ROOT, "analysis_target_dongs/rank.py"))
dist, centroid, inside, INF = R["dist"], R["centroid"], R["inside"], R["INF"]
WALK_M, WMIN, BMIN = R["WALK_M"], R["WALK_MIN_PER_M"], R["BUS_MIN_PER_M"]
ride, wait, stop_pts = R["ride"], R["wait"], R["stop_pts"]
TRAMF = json.load(open(os.path.join(ROOT, "public/data/tram/daejeon_tram_stations.geojson")))["features"]
MAIN = [(f["geometry"]["coordinates"], f["properties"]["name"]) for f in TRAMF if f["properties"]["lineType"] == "본선"]
tram_all = [f["geometry"]["coordinates"] for f in TRAMF]
STOPS = json.load(open(os.path.join(ROOT, "public/data/bus/bus_stops.geojson")))["features"]
DETOUR, LAYOVER, MAX_STOPS, BUDGET = 1.3, 10, 8, 12   # 감차 14대 중 지선 12대, 2대는 예비
CAP_T = 60   # 지금 시간이 60분 넘는 노인(걸어서 수 km)은 60분으로 잘라 단축 시간을 셈 (산내동 −19.8분 같은 착시 방지)
TARGET = ["석교동", "산성동", "진잠동"]
dong = {f["properties"]["dong"]: f for f in R["dongs"]}

def t0(c):  # 지금 트램역까지 시간(분)과 '버스 한 번으로 못 감' 여부 — rank.py 동별 누적과 같은 식
    d_tram = min(dist(c, t) for t in tram_all); bus = INF
    for p, sid, rids in stop_pts:
        w = dist(c, p)
        if w <= WALK_M:
            for rid in rids:
                r = ride.get(rid, {}).get(sid, INF)
                if r < INF: bus = min(bus, w * WMIN + wait[rid] + r * BMIN)
    return min(d_tram * WMIN, bus), (bus == INF and d_tram > WALK_M)

def seg_d(p, a, b):  # 점 p에서 선분 ab까지 거리(m)
    k = math.cos(math.radians(p[1])) * 111320; q = lambda u: ((u[0] - p[0]) * k, (u[1] - p[1]) * 110540)
    (ax, ay), (bx, by) = q(a), q(b); dx, dy = bx - ax, by - ay
    t = max(0, min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy))) if dx or dy else 0
    return math.hypot(ax + t * dx, ay + t * dy)

CAND = {}
def plan(name):
    g = dong[name]["geometry"]
    oas = []
    for oa in R["oas"]:
        e = oa["properties"]["elderlyPop"] or 0
        c = centroid(oa["geometry"])
        if e and inside(c[0], c[1], g):
            T, need = t0(c); oas.append(dict(c=c, e=e, T=T, need=need))
    need = [o for o in oas if o["need"]]
    # 후보 정류장: 꼭 필요한 노인 집계구에서 485 m 안, 이름이 같은 정류장(길 건너편)은 하나만
    cand = {}
    for f in STOPS:
        p = f["geometry"]["coordinates"]; nm = f["properties"]["name"]
        cov = frozenset(i for i, o in enumerate(need) if dist(o["c"], p) <= WALK_M)
        if cov and (nm not in cand or len(cov) > len(cand[nm][1])): cand[nm] = (p, cov)
    # 버스 정류장이 걸어갈 거리 안에 없는 노인도 있다 → 그 집계구 자리에 정류장을 새로 둘 수 있게 후보로 넣음
    for i, o in enumerate(need):
        near = min(STOPS, key=lambda f: dist(o["c"], f["geometry"]["coordinates"]))
        nm = f"신설({near['properties']['name']} {dist(o['c'], near['geometry']['coordinates']):.0f} m 거리)"
        cov = frozenset(j for j, q in enumerate(need) if dist(q["c"], o["c"]) <= WALK_M)
        cand.setdefault(nm, (o["c"], cov))
    # 동 안(또는 300 m 안) 기존 정류장도 후보: 노인이 많은 곳을 지나가게
    for f in STOPS:
        p = f["geometry"]["coordinates"]; nm = f["properties"]["name"]
        if nm not in cand and (inside(p[0], p[1], g) or any(dist(p, o["c"]) <= 300 for o in oas)): cand[nm] = (p, frozenset())
    wc = (sum(o["e"] * o["c"][0] for o in need) / sum(o["e"] for o in need), sum(o["e"] * o["c"][1] for o in need) / sum(o["e"] for o in need))

    def evaluate(stops, tp, h):
        order = sorted(stops, key=lambda s_: -dist(s_[1], tp))          # 트램역에서 먼 정류장부터 (방사형 지선)
        pts = [p for _, p in order] + [tp]
        leg = [dist(a_, b_) * DETOUR for a_, b_ in zip(pts, pts[1:])]
        to_tram = [sum(leg[i:]) for i in range(len(order))]
        km = sum(leg) / 1000; run = km / 14.4 * 60; buses = math.ceil((2 * run + LAYOVER) / h)
        ben = gain = 0.0; need_ok = 0
        for o in oas:
            ts = [dist(o["c"], p) * WMIN + h / 2 + d * BMIN for (_, p), d in zip(order, to_tram) if dist(o["c"], p) <= WALK_M]
            if ts and min(ts) < o["T"]:
                ben += o["e"]; gain += o["e"] * (min(o["T"], CAP_T) - min(ts) if min(ts) < CAP_T else 0)
            if o["need"] and ts: need_ok += o["e"]
        return dict(order=order, km=km, run=run, buses=buses, ben=ben, gain=gain, need_ok=need_ok)

    CAND[name] = {nm: p for nm, (p, _) in cand.items()}
    best = {}
    for tp, tn in sorted(MAIN, key=lambda m: dist(wc, m[0]))[:3]:
        # ① 꼭 필요한 노인을 덮는 정류장부터 (가장 많이 덮는 순)
        pick, covered = [], set()
        while covered != set(range(len(need))):
            nm, (p, cov) = max(cand.items(), key=lambda kv: sum(need[i]["e"] for i in kv[1][1] - covered))
            if not cov - covered: break
            pick.append((nm, p)); covered |= cov
        # ② 24분 배차로 버스 4대 안에서, 노인 시간 단축 합이 가장 많이 늘어나는 정류장을 하나씩 더함
        cur = evaluate(pick, tp, 24)
        while len(pick) < MAX_STOPS:
            tries = [(evaluate(pick + [(nm, p)], tp, 24), (nm, p)) for nm, (p, _) in cand.items() if nm not in dict(pick)]
            tries = [t for t in tries if t[0]["buses"] <= 4 and t[0]["gain"] > cur["gain"] + 500]   # 500 노인·분 이상 늘 때만
            if not tries: break
            cur, add = max(tries, key=lambda t: t[0]["gain"]); pick.append(add)
        # ③ 지나가는 길(150 m 안)에 있는 동 안 기존 정류장은 길이가 거의 안 늘어서 같이 선다
        path = [p for _, p in evaluate(pick, tp, 24)["order"]] + [tp]
        for nm, (p, _) in cand.items():
            if nm not in dict(pick) and not nm.startswith("신설") and inside(p[0], p[1], g) and min(seg_d(p, a_, b_) for a_, b_ in zip(path, path[1:])) <= 150:
                pick.append((nm, p))
        for h in (16, 24):
            e_ = evaluate(pick, tp, h)
            r = dict(동=name, 종점=tn, 정류장=[n for n, _ in e_["order"]], 길이_km=round(e_["km"], 1), 편도_분=round(e_["run"], 1), 배차=h,
                     버스=e_["buses"], 지선이_더빠른_노인=round(e_["ben"]), 시간단축_노인분=round(e_["gain"]),
                     꼭필요한노인=sum(o["e"] for o in need), 꼭필요한노인_덮음=e_["need_ok"], 노인_집계구합=sum(o["e"] for o in oas))
            r["버스1대당_노인"] = round(r["지선이_더빠른_노인"] / r["버스"])
            if h not in best or (r["시간단축_노인분"] / r["버스"]) > best[h]["시간단축_노인분"] / best[h]["버스"]: best[h] = r
    print(name, best[24]["종점"], best[24]["정류장"], best[24]["길이_km"], best[24]["버스"], best[24]["지선이_더빠른_노인"])
    return best

res = {n: plan(n) for n in TARGET}
# 배차: 셋 다 24분에서 시작, 남는 버스가 있으면 꼭 필요한 노인이 많은 동부터 16분으로
choice = {n: 24 for n in TARGET}
for n in sorted(TARGET, key=lambda n: -res[n][24]["꼭필요한노인"]):
    if sum(res[m][choice[m]]["버스"] for m in TARGET) - res[n][24]["버스"] + res[n][16]["버스"] <= BUDGET: choice[n] = 16
final = [res[n][choice[n]] for n in TARGET]
total = sum(r["버스"] for r in final)
assert total <= BUDGET, total
json.dump(dict(배차선택=choice, 지선=final, 비교=res, 버스합계=total, 예산=BUDGET), open(os.path.join(ROOT, "ppt/feeder_plan_result.json"), "w"), ensure_ascii=False, indent=1)
f = lambda v: f"{v:,}"
md = ["# 지선 3개 다시 짜기 (석교동·산성동·진잠동)", "",
      "계산: `ppt/feeder_plan.py` → `ppt/feeder_plan_result.json`. 노인 0.7 m/s, 트램 전환 가정 없음, 감차 14대 중 지선 12대(2대 예비).", "",
      "## 어떻게 짰나",
      "1. 동 안 집계구마다 노인이 지금 트램역까지 가는 시간을 구한다(걷기 또는 버스 한 번 중 빠른 쪽, `rank.py`와 같은 식).",
      "2. **꼭 필요한 노인**(걸어서도 버스 한 번으로도 트램에 못 가는 노인)이 사는 곳을 먼저 정류장으로 덮는다. 걸어서 485 m(실제 길 630 m, 0.7 m/s로 15분) 안.",
      "   - 그 노인은 근처에 버스 정류장이 없거나 있어도 트램으로 가는 버스가 없어서, 정류장을 **새로 두는 곳(신설)**이 많다. 괄호 안은 가장 가까운 기존 정류장과 거리.",
      "3. 그다음 24분 배차로 버스 4대 안에서, 노인 시간 단축이 가장 많이 늘어나는 정류장을 하나씩 더한다.",
      "4. 왕복 노선이다(마을 → 트램역 → 같은 길로 마을). 정류장은 트램역에서 먼 곳부터 차례로 돌고, 트램역 쪽 끝(종점)은 가까운 트램 본선역 3곳 중 버스 1대당 효과가 가장 큰 곳.",
      "5. 길이 = 직선 × 1.3, 14.4 km/h(102번 실측), 한 바퀴 = 편도 × 2 + 회차 10분. 배차는 트램 8분의 배수(16·24분). 버스가 남으면 꼭 필요한 노인이 많은 동부터 16분.", "",
      "## 결과", "| 동 | 노선 (기점 → 종점 트램역) | 길이 | 편도 | 배차 | 버스 | 지선이 더 빠른 노인 | 평균 단축 | 꼭 필요한 노인 덮음 |", "|---|---|---|---|---|---|---|---|---|"]
for r in final:
    md.append(f"| **{r['동']}** | {' → '.join(r['정류장'])} → **{r['종점']}** | {r['길이_km']} km | {r['편도_분']:.0f}분 | {r['배차']}분 | **{r['버스']}대** | {f(r['지선이_더빠른_노인'])}명 | {r['시간단축_노인분'] / max(r['지선이_더빠른_노인'], 1):.0f}분 | {f(r['꼭필요한노인_덮음'])} / {f(r['꼭필요한노인'])}명 |")
md.append(f"| 합계 | | | | | **{total}대** | {f(sum(r['지선이_더빠른_노인'] for r in final))}명 | | {f(sum(r['꼭필요한노인_덮음'] for r in final))} / {f(sum(r['꼭필요한노인'] for r in final))}명 |")
md += ["", "## 배차를 바꾸면", "| 동 | 16분 배차 | 24분 배차 |", "|---|---|---|"]
md += [f"| {n} | {res[n][16]['버스']}대, 노인 {f(res[n][16]['지선이_더빠른_노인'])}명 | {res[n][24]['버스']}대, 노인 {f(res[n][24]['지선이_더빠른_노인'])}명 |" for n in TARGET]
md += ["", "## 팀 초안(11/23, 지환님)과 비교",
       "| 동 | 팀 초안 | 이번 안 |", "|---|---|---|",
       "| 석교동 | (초안은 내동: 대전외국어고 → … → 맑은아침아파트 → 도마네거리, 5.3 km, 16분, 4대) | 위 표. 내동은 노인 모두가 이미 버스 한 번으로 트램에 가서 대상에서 빠짐 |",
       "| 산성동 | 안영동검바위마을 → 사정교 → 한밭가든아파트 → 사정공원 → 보성초 → 산성우성아파트 → 버드내네거리, 10.3 km, 24분, 4대 | 위 표. 꼭 필요한 노인이 사는 남쪽 마을에서 출발하는 것은 같음 |",
       "| 진잠동 | 삼박골 → 사봉 → 서대전IC → 신선마을아파트 → 관저네거리, 9.4 km, 24분, 4대 | 위 표. 서쪽 마을(삼박골)에서 출발하는 것은 같음 |",
       "- 지도: `ppt/지선_3개_지도.png` (`ppt/feeder_map.py`)"]
md += ["", "## 한계",
       "- 도로 대신 직선 × 1.3으로 길이를 잡았다. 실제 도로(특히 산성동 남쪽 마을, 진잠동 외곽)는 더 길 수 있어 SUMO 도로망으로 확인해야 한다.",
       "- 신설 정류장 위치는 집계구 경계 꼭짓점의 평균(중심)이다. 산이 넓은 집계구는 중심이 사람이 사는 곳과 떨어질 수 있어, 실제로는 그 집계구의 마을 도로변에 둔다.",
       f"- 평균 단축은 지금 시간이 {CAP_T}분 넘는 노인을 {CAP_T}분으로 잘라 셌다(먼 마을 노인이 수 km를 걷는다고 계산되는 착시를 막으려고).",
       "- 이미 버스 한 번으로 트램에 빨리 가는 노인이 많은 곳(산성동 아파트 단지 등)은 지선 정류장이 굳이 없어도 되어 덜 들어갔다. 지나는 길에 정류장을 더 두는 것은 길이가 늘지 않으면 자유."]
open(os.path.join(ROOT, "ppt/지선_3개_다시짜기.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
