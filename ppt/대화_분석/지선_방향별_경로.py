"""지선 2개를 '방향이 있는' 도로로 다시 잇는다 (SUMO에 넣을 노선 맞추기).
문제: 처음 노선(feeder_road_stops 계열)은 도로를 양방향으로 봐서, 중앙분리 도로(상·하행이 따로 그려진 링크)에서
      되돌아오는 길이 반대편 차로를 타는 곳이 있었다. SUMO는 방향을 지키므로 그 구간에서 돌아간다.
방법: 노드링크 링크는 F→T 방향만 다닌다. 40 m 안에 반대 방향 짝 링크가 없는 링크는 한 줄로 그려진 양방향 도로로 보고
      역방향도 허용한다(shortcut: 짝 없는 진짜 일방통행도 양방향으로 잡힘 — SUMO 결과와 비교해 남는 차이는 그 탓일 수 있음).
      정류장은 이름이 같은 정류장 중 그 방향 길이 가장 짧아지는 것을 고르고(Viterbi),
      그 정류장에 들르느라 300 m 넘게 돌아가면 '이 방향엔 정류장 없음'으로 보고 건너뛴다.
      끝 정류장은 트램역 이름 대신 역 앞 버스정류장(석교: 한화생명이글스파크, 산성: 유천동서대전농협)으로 한다.
입력: public/data/scenario/virtual_scenario.json(지선 정류장 순서)   출력: ppt/지선_방향별_경로.md, ppt/대화_분석/지선_방향별_경로.json
"""
import heapq, json, math, os
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
d = lambda a, b: math.hypot((a[0] - b[0]) * 89900, (a[1] - b[1]) * 110540)
SPEED, LAYOVER, HEADWAY, SKIP_M = 14.4, 10, 8, 300

links = []
for f in J("public/data/nodelink/daejeon_link.geojson")["features"]:
    p = f["properties"]
    if p["ROAD_RANK"] in ("101", "102"):
        continue
    line = [tuple(q) for part in f["geometry"]["coordinates"] for q in part]
    links.append((p["F_NODE"], p["T_NODE"], p["LENGTH"], line))
start_grid = defaultdict(list)
for i, (_, _, _, line) in enumerate(links):
    start_grid[(round(line[0][0], 3), round(line[0][1], 3))].append(i)

def has_twin(i):
    a, b = links[i][3][0], links[i][3][-1]
    for dx in (-0.001, 0, 0.001):
        for dy in (-0.001, 0, 0.001):
            for j in start_grid[(round(b[0] + dx, 3), round(b[1] + dy, 3))]:
                if j != i and d(links[j][3][0], b) < 40 and d(links[j][3][-1], a) < 40:
                    return True
    return False

G = defaultdict(list); XY = {}
n_twin = 0
for i, (F, T, L, line) in enumerate(links):
    XY[F], XY[T] = line[0], line[-1]
    G[F].append((T, L, line))
    if has_twin(i):
        n_twin += 1
    else:
        G[T].append((F, L, line[::-1]))
cell = defaultdict(list)
for n, p in XY.items():
    cell[(round(p[0], 2), round(p[1], 2))].append(n)

def snap(p):
    c = (round(p[0], 2), round(p[1], 2))
    return min((n for dx in (-0.01, 0, 0.01) for dy in (-0.01, 0, 0.01) for n in cell[(round(c[0] + dx, 2), round(c[1] + dy, 2))]), key=lambda n: d(XY[n], p))

_cache = {}
def route(s, t):
    if (s, t) in _cache:
        return _cache[(s, t)]
    dist = {s: 0}; prev = {}; pq = [(0, s)]
    while pq:
        x, u = heapq.heappop(pq)
        if u == t:
            break
        if x > dist[u]:
            continue
        for v, w, line in G[u]:
            if x + w < dist.get(v, 1e18):
                dist[v] = x + w; prev[v] = (u, line); heapq.heappush(pq, (x + w, v))
    if t not in dist:
        _cache[(s, t)] = (1e18, [])
        return _cache[(s, t)]
    pts, u = [], t
    while u != s:
        u, line = prev[u]; pts = list(line) + pts
    _cache[(s, t)] = (dist[t], pts)
    return _cache[(s, t)]

stops_by_name = defaultdict(list)
for f in J("public/data/bus/bus_stops.geojson")["features"]:
    stops_by_name[f["properties"]["name"]].append((f["properties"]["stopId"], tuple(f["geometry"]["coordinates"])))
TERMINAL = {"보문산공원(대전한화생명볼파크)": "한화생명이글스파크", "유천(유천시장)": "유천동서대전농협"}

def plan(names):
    """정류장 이름 순서 → 방향 있는 길. 이름마다 후보 정류장 중 전체 길이가 가장 짧은 조합(Viterbi)."""
    seq = []
    for nm in names:
        nm = TERMINAL.get(nm, nm)
        if not seq or seq[-1] != nm:
            seq.append(nm)
    cands = [[(sid, c, snap(c)) for sid, c in stops_by_name[nm]] for nm in seq]
    best = [{k: (0.0, None) for k in range(len(cands[0]))}]
    for i in range(1, len(seq)):
        layer = {}
        for k, (_, _, nb) in enumerate(cands[i]):
            layer[k] = min(((best[-1][j][0] + route(cands[i - 1][j][2], nb)[0], j) for j in best[-1]), key=lambda x: x[0])
        best.append(layer)
    k = min(best[-1], key=lambda k: best[-1][k][0]); pick = []
    for i in range(len(seq) - 1, -1, -1):
        pick.append(k); k = best[i][k][1]
    pick = pick[::-1]
    chosen = [(seq[i],) + cands[i][pick[i]] for i in range(len(seq))]
    # 그 정류장에 들르느라 많이 돌아가면 이 방향엔 정류장이 없는 것으로 보고 뺀다
    keep, skipped = [chosen[0]], []
    for i in range(1, len(chosen) - 1):
        a, b, c = keep[-1][3], chosen[i][3], chosen[i + 1][3]
        via = route(a, b)[0] + route(b, c)[0]
        direct = route(a, c)[0]
        if via - direct > SKIP_M:
            skipped.append((chosen[i][0], round(via - direct)))
        else:
            keep.append(chosen[i])
    keep.append(chosen[-1])
    total, pts, legs = 0.0, [], []
    for a, b in zip(keep, keep[1:]):
        L, p = route(a[3], b[3]); total += L; pts += p; legs.append(round(L))
    return {"정류장": [{"이름": k[0], "stopId": k[1], "lat": k[2][1], "lng": k[2][0]} for k in keep], "건너뜀": skipped,
            "길이_km": round(total / 1000, 2), "구간_m": legs, "경로": [[round(x, 6), round(y, 6)] for x, y in pts]}

V = J("public/data/scenario/virtual_scenario.json")
out = {"설명": __doc__.split("\n")[0], "짝있는_링크": n_twin, "전체_링크": len(links), "노선": {}}
md = ["# 지선 2개, 방향 있는 도로로 다시 잇기 (SUMO 노선 맞추기)", "",
      f"계산: `python3 ppt/대화_분석/지선_방향별_경로.py`. 노드링크 {len(links):,}개 중 {n_twin:,}개는 반대 방향 짝 링크가 따로 있어(중앙분리·상하행 분리) 그 방향으로만 다니게 했다. 정류장은 그 방향 길에 있는 같은 이름 정류장을 고르고, {SKIP_M} m 넘게 돌아가야 들를 수 있으면 그 방향에선 뺐다. 속도 {SPEED} km/h, 회차 {LAYOVER}분.", ""]
for f in V["feeders"]:
    name = f["route"]["routeNo"]
    k = (len(f["stops"]) + 1) // 2
    names = [s["name"] for s in f["stops"][:k]]
    go, back = plan(names), plan(names[::-1])
    cyc = (go["길이_km"] + back["길이_km"]) / SPEED * 60 + LAYOVER
    old = f["route"]["runDistKm"]
    r = {"갈때": go, "올때": back, "한바퀴_분": round(cyc, 1), "8분배차_필요대수": math.ceil(cyc / HEADWAY), "6대일때_배차_분": round(cyc / 6, 1), "예전_편도_km": old}
    out["노선"][name] = r
    md += [f"## {name}", "",
           "| | 길이 | 시간(14.4 km/h) | 정류장 | 이 방향에 없어 뺀 정류장 |", "|---|---|---|---|---|",
           f"| 예전(양방향 가정) | 편도 {old} km × 2 | 편도 {old / SPEED * 60:.1f}분 | {k}곳 | — |"]
    for lab, x in (("갈 때 (동 → 트램역)", go), ("올 때 (트램역 → 동)", back)):
        md.append(f"| {lab} | {x['길이_km']} km | {x['길이_km'] / SPEED * 60:.1f}분 | {len(x['정류장'])}곳 | {', '.join(f'{n}(+{m} m)' for n, m in x['건너뜀']) or '없음'} |")
    md += ["", f"- 한 바퀴(왕복 + 회차 {LAYOVER}분): **{cyc:.1f}분** → 8분 배차에 **{math.ceil(cyc / HEADWAY)}대** 필요. 6대면 배차 {cyc / 6:.1f}분.",
           f"- 갈 때 정류장: {' → '.join(s['이름'] + '(' + s['stopId'] + ')' for s in go['정류장'])}",
           f"- 올 때 정류장: {' → '.join(s['이름'] + '(' + s['stopId'] + ')' for s in back['정류장'])}", ""]
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/지선_방향별_경로.json"), "w"), ensure_ascii=False, indent=1)
open(os.path.join(ROOT, "ppt/지선_방향별_경로.md"), "w").write("\n".join(md))
print("\n".join(md))
