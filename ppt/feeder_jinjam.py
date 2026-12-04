"""진잠 지선 다시 짜기 — 버스 5대, 계룡 방면, 실제 도로(표준노드링크), 기존 정류장만, 기존 지선과 겹침 제한.
  1) 노선 = 시작 정류장(진잠동 안 계룡 방면: 서남쪽) → (경유 정류장 0~1곳: 진잠 시내) → 트램역(진잠네거리·관저네거리·원앙네거리·대정)
     을 도로 최단 경로로 잇고, 그 길 30 m 안 기존 정류장에 모두 선다(길 건너 같은 이름은 하나).
  2) 버스 5대로 되는 배차(16·24분)만: 한 바퀴 = 도로 길이 ÷ 14.4 km/h × 2 + 회차 10분 ≤ 5 × 배차
  3) 효과·탑승 예측은 feeder_life.py와 같은 식(목적지 4종: 트램역·병원·복지관·시장, 노인 0.7 m/s, 60분에서 자름)
  4) 겹침 = 노선 길이 중 기존 노선 길 25 m 안 비율. 기존 지선(41·42·46번 등) 한 노선과 50% 넘게 겹치면 뺀다.
  5) 고르기: 노인 × 줄어든 시간이 가장 큰 노선 (같으면 겹침이 적은 쪽)
출력: ppt/feeder_jinjam_result.json, ppt/진잠지선_계룡방면.md, ppt/진잠지선_계룡방면_지도.png    실행: python3 ppt/feeder_jinjam.py
shortcut: 일방통행 무시, 경유지는 1곳까지만 봄. 실제 운행 전 회차 지점·도로 폭은 현장 확인 필요.
"""
import heapq, json, math, os
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
def pre(f, stop):  # 다른 스크립트의 함수·데이터만 가져오기(본 실행 부분 전까지)
    src = open(os.path.join(ROOT, f)).read(); ns = {"__file__": os.path.join(ROOT, f)}
    exec(src[:src.index(stop)], ns); return ns
L = pre("ppt/feeder_life.py", "def plan(")
N = pre("ppt/feeder_road_stops.py", 'r = J("ppt/feeder_life_result.json")')
J, d, G, XY, snap = N["J"], N["d"], N["G"], N["XY"], N["snap"]
R, centroid, inside, t0, home, now, DEST = L["R"], L["centroid"], L["inside"], L["t0"], L["home"], L["now"], L["DEST"]
WALK_M, NEED_M, WMIN, BMIN, CAP_T, RAIL, LIFE, NEAR = L["WALK_M"], L["NEED_M"], L["WMIN"], L["BMIN"], L["CAP_T"], L["RAIL"], L["LIFE"], L["NEAR"]
B, LAYOVER, OVER_MAX, CAP = 5, 10, 0.5, 57
TERMS = ["진잠네거리(구봉산)", "관저네거리", "원앙네거리(어린이재활병원)", "대정"]
TRAM = {f["properties"]["name"]: tuple(f["geometry"]["coordinates"]) for f in J("public/data/tram/daejeon_tram_stations.geojson")["features"]}
g = L["dong"]["진잠동"]["geometry"]

# 진잠동 노인 집계구: 사는 곳·지금 시간 4종
oas = []
for oa in R["oas"]:
    e = oa["properties"]["elderlyPop"] or 0; c = centroid(oa["geometry"])
    if e and inside(c[0], c[1], g):
        T, need = t0(c)
        oas.append(dict(c=home(oa["geometry"], c), e=e, pop=oa["properties"]["totalPop"] or 0, need=need, T=dict(트램역=T, **{k: now(c, k) for k in DEST})))
KINDS = ["트램역"] + list(DEST)

# 기존 정류장(같은 이름 200 m 안은 하나), 시설 300 m 안 여부
SP = []
for f in J("public/data/bus/bus_stops.geojson")["features"]:
    p, n = tuple(f["geometry"]["coordinates"]), f["properties"]["name"]
    if not any(m == n and d(p, q) <= 200 for q, m in SP): SP.append((p, n))
FAC = {n: {k for k in DEST if any(d(p, q) <= NEAR for q, _ in DEST[k])} for p, n in SP}
jin = [(p, n) for p, n in SP if inside(p[0], p[1], g)]
STARTS = [(p, n) for p, n in jin if p[0] < 127.305 and p[1] < 36.292]   # 계룡 방면(진잠동 서남쪽)
VIAS = [None] + [(p, n) for p, n in jin if p[0] >= 127.305]              # 진잠 시내

def tree(src):  # 한 점에서 도로 최단거리 전체
    s = snap(src); dist = {s: 0}; prev = {}; pq = [(0, s)]
    while pq:
        x, u = heapq.heappop(pq)
        if x > dist[u]: continue
        for v, w, line in G[u]:
            if x + w < dist.get(v, 1e18): dist[v] = x + w; prev[v] = (u, line); heapq.heappush(pq, (x + w, v))
    return s, dist, prev
def walk(tr, dst):  # tree 출발점 → dst 경로 점들
    s, dist, prev = tr; t = snap(dst); pts = []
    if t not in dist: return None, None
    u = t
    while u != s: u, line = prev[u]; pts = line + pts
    return dist[t], pts
TT = {t: tree(TRAM[t]) for t in TERMS}
ST = {n: tree(p) for p, n in STARTS}

# 기존 노선 모양(25 m 겹침 판정용 격자)
routes = {r["routeId"]: r for r in J("public/data/bus/bus_route_list.json")["routes"]}
KIND = {"4": "지선", "2": "간선", "1": "급행", "5": "마을", "3": "간선", "6": "마을", "7": "외곽", "8": "외곽", "9": "외곽"}
GRID = defaultdict(set)
for f in J("public/data/bus/bus_route_lines.geojson")["features"]:
    rid = f["properties"]["routeId"]; co = f["geometry"]["coordinates"]
    for a, b in zip(co, co[1:]):
        k = max(1, int(d(a, b) // 15))
        for i in range(k + 1):
            x, y = a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k
            GRID[(int(x / 0.0003), int(y / 0.0003))].add(rid)
def overlap(pts):
    share, tot = defaultdict(float), 0.0
    for a, b in zip(pts, pts[1:]):
        L_ = d(a, b); tot += L_; m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); gx, gy = int(m[0] / 0.0003), int(m[1] / 0.0003)
        for rid in set().union(*(GRID[(gx + i, gy + j)] for i in (-1, 0, 1) for j in (-1, 0, 1))): share[rid] += L_
    return {rid: v / tot for rid, v in share.items()} if tot else {}

def evaluate(pts, km, h):
    cum = [0.0]
    for a, b in zip(pts, pts[1:]): cum.append(cum[-1] + d(a, b))
    stops = []
    for p, n in SP:
        if min(abs(p[0] - q[0]) for q in pts[::5]) > 0.003: continue
        dd, i = min((d(p, q), i) for i, q in enumerate(pts))
        if dd <= 30: stops.append((cum[i], n, p))
    stops.sort(); stops.append((cum[-1], "★종점", pts[-1]))
    tk = {"트램역": {len(stops) - 1}, **{k: {i for i, (_, n, p) in enumerate(stops) if (k in FAC.get(n, ()) if n != "★종점" else any(d(p, q) <= NEAR for q, _ in DEST[k]))} for k in DEST}}
    gain = 0.0; per = defaultdict(lambda: dict(노인=0, 꼭필요=0, 트램인구=0, 생활노인=0, 줄어든=defaultdict(float)))
    for o in oas:
        ss = [(d(o["c"], p) * WMIN, i) for i, (_, n, p) in enumerate(stops[:-1]) if d(o["c"], p) <= (NEED_M if o["need"] else WALK_M)]
        if not ss: continue
        best = {}
        for k in KINDS:
            ts = [w + h / 2 + abs(stops[i][0] - stops[t][0]) * BMIN for w, i in ss for t in tk[k] if t != i]
            if ts: best[k] = min(ts)
        dlt = {k: min(o["T"][k], CAP_T) - min(v, CAP_T) for k, v in best.items() if v < o["T"][k]}
        if not dlt: continue
        q = per[stops[min(ss)[1]][1]]
        q["노인"] += o["e"]; q["꼭필요"] += o["e"] * o["need"]
        if "트램역" in dlt: q["트램인구"] += o["pop"]
        if set(dlt) - {"트램역"}: q["생활노인"] += o["e"]
        for k, v in dlt.items(): q["줄어든"][k] += o["e"] * v
        gain += o["e"] * sum(dlt.values())
    return gain, stops, per

cands = []
for sp, sn in STARTS:
    for via in VIAS:
        for tn in TERMS:
            if via is None: L1, pts = walk(TT[tn], sp); pts = pts[::-1] if pts else None
            else:
                a, p1 = walk(ST[sn], via[0]); b, p2 = walk(TT[tn], via[0])
                if p1 is None or p2 is None: continue
                L1, pts = a + b, p1 + p2[::-1]
            if not pts: continue
            km = L1 / 1000; cycle = 2 * km / 14.4 * 60 + LAYOVER
            hs = [h for h in (16, 24) if B * h >= cycle]
            if not hs: continue
            ov = overlap(pts); ov_fe = max([v for r_, v in ov.items() if routes.get(r_, {}).get("routeType") == "4"] or [0])
            if ov_fe > OVER_MAX: continue
            h = hs[0]; gain, stops, per = evaluate(pts, km, h)
            cands.append(dict(시작=sn, 경유=via[1] if via else None, 종점=tn, km=km, cycle=cycle, h=h, gain=gain, stops=stops, per=per, ov=ov, ov_fe=ov_fe, pts=pts))
assert cands, "버스 5대·겹침 50% 안에서 되는 노선이 없음"
cands.sort(key=lambda c: (-c["gain"], c["ov_fe"]))
best = cands[0]

def summary(c):
    per = c["per"]; ben = sum(q["노인"] for q in per.values())
    return dict(시작=c["시작"], 경유=c["경유"], 종점=c["종점"], 도로길이_km=round(c["km"], 1), 한바퀴_분=round(c["cycle"]), 배차=c["h"], 필요버스=math.ceil(c["cycle"] / c["h"]),
                정류장수=len(c["stops"]), 더빨라진_노인=ben, 노인1명당_줄어든_분=round(c["gain"] / ben, 1) if ben else 0,
                꼭필요노인_덮음=sum(q["꼭필요"] for q in per.values()), 트램_하루승차=round(sum(2 * q["트램인구"] * RAIL for q in per.values())),
                생활_하루승차=round(sum(q["생활노인"] * LIFE for q in per.values())), 기존지선_최대겹침=round(100 * c["ov_fe"]),
                겹침_노선=[dict(노선=routes[r_]["routeNo"], 종류=KIND.get(routes[r_]["routeType"], "?"), 퍼센트=round(100 * v)) for r_, v in sorted(c["ov"].items(), key=lambda t: -t[1]) if v >= 0.2 and r_ in routes][:6])
top = []
for c in cands:   # 서로 다른 시작·종점 조합으로 상위 5개
    if all((c["시작"], c["종점"]) != (t["시작"], t["종점"]) for t in top): top.append(c)
    if len(top) == 5: break
S = summary(best)
S["정류장"] = [dict(정류장=n.replace("★종점", best["종점"] + " (트램역, 회차)"), 좌표=p, 시설=sorted(FAC.get(n, ())), 노인=best["per"][n]["노인"] if n in best["per"] else 0,
                  꼭필요노인=best["per"][n]["꼭필요"] if n in best["per"] else 0,
                  줄어든_분={k: round(v / best["per"][n]["노인"], 1) for k, v in best["per"][n]["줄어든"].items() if v} if n in best["per"] and best["per"][n]["노인"] else {}) for _, n, p in best["stops"]]
needy_all = sum(o["e"] for o in oas if o["need"])
assert S["필요버스"] <= B and S["기존지선_최대겹침"] <= 100 * OVER_MAX
json.dump(dict(추천=S, 후보수=len(cands), 비교=[summary(c) for c in top], 꼭필요노인_전체=needy_all, 경로=best["pts"]), open(os.path.join(ROOT, "ppt/feeder_jinjam_result.json"), "w"), ensure_ascii=False, indent=1)

f = lambda v: f"{round(v):,}"
md = ["# 진잠 지선 — 계룡 방면, 버스 5대, 실제 도로 · 기존 정류장 · 기존 지선과 겹침 제한", "",
      "계산: `ppt/feeder_jinjam.py` → `ppt/feeder_jinjam_result.json`, 지도 `ppt/진잠지선_계룡방면_지도.png`.", "",
      "## 만든 방법",
      f"- 시작 정류장은 진잠동 안 계룡 방면(서남쪽)의 기존 정류장 {len(STARTS)}곳이다. 경유는 없거나 진잠 시내 기존 정류장 1곳, 종점은 트램역 4곳(진잠네거리·관저네거리·원앙네거리·대정)이다. 이 조합을 **모두** 실제 도로 최단 경로로 이었다.",
      "- 버스는 그 길 30 m 안의 기존 정류장에 모두 선다. 새 정류장은 없다.",
      "- 버스 5대로 16분 또는 24분 배차를 지킬 수 있는 노선만 남겼다. 한 바퀴는 도로 길이 ÷ 14.4 km/h × 2에 회차 10분을 더한다.",
      f"- **기존 지선과 겹침:** 노선 길이 중 기존 노선 길 25 m 안에 있는 비율이다. 기존 지선 한 노선과 {round(100 * OVER_MAX)}% 넘게 겹치면 뺐다. 남은 후보는 {len(cands)}개다.",
      "- 효과·탑승 예측은 생활시설 지선(`feeder_life.py`)과 같은 식이다. 노인이 트램역·병원·복지관·시장까지 줄어드는 시간을 더해, 가장 큰 노선을 골랐다.", "",
      f"## 추천: {S['시작']} → " + (f"{S['경유']} → " if S["경유"] else "") + f"{S['종점']} 트램역",
      f"- **도로 {S['도로길이_km']} km · 한 바퀴 {S['한바퀴_분']}분 · 배차 {S['배차']}분 · 버스 {S['필요버스']}대** (5대 중) · 정류장 {S['정류장수']}곳",
      f"- 더 빨라지는 노인 **{f(S['더빨라진_노인'])}명**, 1명당 목적지 4종 합 {S['노인1명당_줄어든_분']}분 줄어듦",
      f"- 지금 트램에 못 가는 노인 {f(S['꼭필요노인_덮음'])} / {f(needy_all)}명 덮음",
      f"- 하루 탑승 예측: 트램역 가기 {f(S['트램_하루승차'])}명 + 생활시설 가기 {f(S['생활_하루승차'])}명",
      f"- 기존 지선과 최대 겹침 {S['기존지선_최대겹침']}% · 20% 넘게 겹치는 노선: " + (", ".join(f"{o['노선']}번({o['종류']}) {o['퍼센트']}%" for o in S["겹침_노선"]) or "없음"), "",
      "| 순서 | 기존 정류장 | 시설(300 m) | 이 정류장을 쓰는 노인 | 줄어드는 시간(노인 1명 평균) |", "|---|---|---|---|---|"]
for i, s in enumerate(S["정류장"], 1):
    who = f"{f(s['노인'])}명" if s["노인"] else "-"
    if s["꼭필요노인"]: who += f" (그중 트램 못 감 {f(s['꼭필요노인'])}명)"
    cut = " · ".join(f"{k} {v:.0f}분" for k, v in s["줄어든_분"].items() if v >= 1) or "-"
    md.append(f"| {i} | {s['정류장']} | {'·'.join(s['시설']) or '-'} | {who} | {cut} |")
md += ["", "## 다른 후보 (시작·종점 조합별 상위)", "| 시작 → 경유 → 종점 | 도로 · 배차 · 버스 | 정류장 | 더 빨라지는 노인 | 하루 탑승 (트램 + 생활) | 기존 지선 최대 겹침 |", "|---|---|---|---|---|---|"]
for c in [summary(c) for c in top]:
    md.append(f"| {c['시작']} → {c['경유'] or '-'} → {c['종점']} | {c['도로길이_km']} km · {c['배차']}분 · {c['필요버스']}대 | {c['정류장수']}곳 | {f(c['더빨라진_노인'])}명 | {f(c['트램_하루승차'])} + {f(c['생활_하루승차'])} | {c['기존지선_최대겹침']}% |")
md += ["", "## 한계",
       "- 일방통행과 회차 공간은 보지 않았다. 경유지는 1곳까지만 봤다.",
       "- 겹침은 기존 노선 모양 25 m 안을 기준으로 했다. 같은 길을 반대 방향으로 다니는 것도 겹침으로 셌다.",
       "- 탑승 예측 원단위는 생활시설 지선과 같은 가정이다(트램 0.121 × 2, 생활 0.118회/일)."]
open(os.path.join(ROOT, "ppt/진잠지선_계룡방면.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
