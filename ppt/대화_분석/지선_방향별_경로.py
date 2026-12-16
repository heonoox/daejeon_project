"""지선 2개를 '방향이 있는' 도로로 다시 잇는다 (SUMO에 넣을 노선 맞추기).
문제: 처음 노선(feeder_road_stops 계열)은 도로를 양방향으로 봐서, 중앙분리 도로(상·하행이 따로 그려진 링크)에서
      되돌아오는 길이 반대편 차로를 타는 곳이 있었다. SUMO는 방향을 지키므로 그 구간에서 돌아간다.
방법: 노드링크 링크는 F→T 방향만 다닌다. 40 m 안에 반대 방향 짝 링크가 없는 링크는 한 줄로 그려진 양방향 도로로 보고
      역방향도 허용한다(shortcut: 짝 없는 진짜 일방통행도 양방향으로 잡힘 — SUMO 결과와 비교해 남는 차이는 그 탓일 수 있음).
      정류장은 이름이 같은 정류장 중 그 방향 길이 가장 짧아지는 것을 고르고(Viterbi),
      그 정류장에 들르느라 300 m 넘게 돌아가면 '이 방향엔 정류장 없음'으로 보고 건너뛴다.
      실제로 서는 곳은 처음 모델처럼 길 30 m 안 기존 정류장 전부이되, 진행 방향 오른쪽에 있는 것만 센다.
      끝 정류장은 트램역에서 가장 가까운 버스정류장(석교: 한화생명이글스파크, 산성: 갈 때 유천시장 · 올 때 유천동서대전농협)으로 한다.
입력: ppt/feeder_final_77_result.json(석교), ppt/대화_분석/배분비교/산성동:6.json(산성) — 지선안 정류장 순서   출력: ppt/지선_방향별_경로.md, ppt/대화_분석/지선_방향별_경로.json
"""
import heapq, json, math, os
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
d = lambda a, b: math.hypot((a[0] - b[0]) * 89900, (a[1] - b[1]) * 110540)
LAYOVER, HEADWAY, SKIP_M = 10, 8, 300
# 운행 시간은 그 길의 교통포털 실측 버스 속도(ppt/대화_분석/지선_실측속도_방향별.py 출력)로 잡는다
MEAS = json.load(open(os.path.join(ROOT, "ppt/대화_분석/지선_실측속도_방향별.json")))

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

stops_by_name = defaultdict(list); ALL_STOPS = []
for f in J("public/data/bus/bus_stops.geojson")["features"]:
    stops_by_name[f["properties"]["name"]].append((f["properties"]["stopId"], tuple(f["geometry"]["coordinates"])))
    ALL_STOPS.append((f["properties"]["stopId"], tuple(f["geometry"]["coordinates"]), f["properties"]["name"]))
# 끝 = 트램역에서 가장 가까운 버스정류장, 방향별(SUMO에 한쪽 차로에만 있는 정류장이 있어서 갈 때·올 때 따로)
TERMINAL_GO = {"보문산공원(대전한화생명볼파크)": "한화생명이글스파크", "유천(유천시장)": "유천시장"}            # 유천시장: 유천역 124 m, 동쪽 가는 차로
TERMINAL_BACK = {"보문산공원(대전한화생명볼파크)": "한화생명이글스파크", "유천(유천시장)": "유천동서대전농협"}  # 유천동서대전농협: 유천역 53 m, 서쪽 가는 차로

def viterbi(seq):
    """이름 순서 → 이름마다 후보 정류장 중 전체 길이가 가장 짧은 조합. (총길이, 고른 정류장들)"""
    cands = [[(sid, c, snap(c)) for sid, c in stops_by_name[nm]] for nm in seq]
    best = [{k: (0.0, None) for k in range(len(cands[0]))}]
    for i in range(1, len(seq)):
        best.append({k: min(((best[-1][j][0] + route(cands[i - 1][j][2], nb)[0], j) for j in best[-1]), key=lambda x: x[0])
                     for k, (_, _, nb) in enumerate(cands[i])})
    k = min(best[-1], key=lambda k: best[-1][k][0]); total = best[-1][k][0]; pick = []
    for i in range(len(seq) - 1, -1, -1):
        pick.append(k); k = best[i][k][1]
    pick = pick[::-1]
    return total, [(seq[i],) + cands[i][pick[i]] for i in range(len(seq))]

def plan(names, TERMINAL):
    """정류장 이름 순서 → 방향 있는 길. 한쪽에만 있는 정류장에 들르느라 많이 돌면(그 이름을 빼고 다시 골랐을 때
    SKIP_M 넘게 짧아지면) 가장 많이 줄어드는 이름부터 하나씩 뺀다."""
    seq = []
    for nm in names:
        nm = TERMINAL.get(nm, nm)
        if not seq or seq[-1] != nm:
            seq.append(nm)
    total, keep = viterbi(seq); skipped = []
    while len(seq) > 2:
        sv, i = max((total - viterbi(seq[:i] + seq[i + 1:])[0], i) for i in range(1, len(seq) - 1))
        if sv <= SKIP_M:
            break
        skipped.append((seq[i], round(sv))); seq = seq[:i] + seq[i + 1:]; total, keep = viterbi(seq)
    total, pts, legs = 0.0, [], []
    for a, b in zip(keep, keep[1:]):
        L, p = route(a[3], b[3]); total += L; pts += p; legs.append(round(L))
    # 실제로 서는 곳 = 이 방향 길에서 30 m 안, 진행 방향 오른쪽에 있는 기존 정류장 전부(처음 모델과 같은 30 m 규칙 + 방향)
    on = []
    for sid, c, nm in ALL_STOPS:
        dd, at, side = side_of(c, pts)
        if dd <= 30 and side < 0:
            on.append((at, nm, sid, c))
    on.sort()
    st = []
    for at, nm, sid, c in on:
        if not st or st[-1]["이름"] != nm:
            st.append({"이름": nm, "stopId": sid, "lat": c[1], "lng": c[0], "위치_m": round(at)})
    for k in (keep[0], keep[-1]):   # 처음·끝 정류장은 꼭 넣음
        end = st[0] if k is keep[0] else st[-1]
        if end["이름"] == k[0]:   # 길 위 같은 이름 정류장이 이미 끝에 있으면 고른 정류장으로 바꿔 씀(중복 방지)
            end.update({"stopId": k[1], "lat": k[2][1], "lng": k[2][0]})
        elif not any(x["stopId"] == k[1] for x in st):
            st.insert(0 if k is keep[0] else len(st), {"이름": k[0], "stopId": k[1], "lat": k[2][1], "lng": k[2][0], "위치_m": 0 if k is keep[0] else round(total)})
    return {"_ends": (keep[0][3], keep[-1][3]), "정류장": st, "경유": [k[0] for k in keep], "건너뜀": skipped,
            "길이_km": round(total / 1000, 2), "구간_m": legs, "경로": [[round(x, 6), round(y, 6)] for x, y in pts]}

def side_of(p, line):
    """점 p에서 선까지 거리(m), 선 위 위치(m), 부호(음수 = 진행 방향 오른쪽)."""
    best, run = (1e18, 0.0, 0.0), 0.0
    for a, b in zip(line, line[1:]):
        L = d(a, b)
        if L:
            ax, ay, bx, by = (a[0] - p[0]) * 89900, (a[1] - p[1]) * 110540, (b[0] - p[0]) * 89900, (b[1] - p[1]) * 110540
            t = max(0, min(1, -(ax * (bx - ax) + ay * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
            dist = math.hypot(ax + t * (bx - ax), ay + t * (by - ay))
            if dist < best[0]:
                cross = (bx - ax) * (-ay) - (by - ay) * (-ax)   # (b-a) × (p-a)
                best = (dist, run + t * L, cross)
        run += L
    return best

SRC = {"석교 지선": J("ppt/feeder_final_77_result.json")["석교동"]["방사형"], "산성 지선": J("ppt/대화_분석/배분비교/산성동:6.json")["산성동"]["방사형"]}
out = {"설명": __doc__.split("\n")[0], "짝있는_링크": n_twin, "전체_링크": len(links), "노선": {}}
md = ["# 지선 2개, 방향 있는 도로로 다시 잇기 (SUMO 노선 맞추기)", "",
      f"계산: `python3 ppt/대화_분석/지선_방향별_경로.py`. 노드링크 {len(links):,}개 중 {n_twin:,}개는 반대 방향 짝 링크가 따로 있어(중앙분리·상하행 분리) 그 방향으로만 다니게 했다. 정류장은 그 방향 길에 있는 같은 이름 정류장을 고르고, {SKIP_M} m 넘게 돌아가야 들를 수 있으면 그 방향에선 뺐다. 운행 시간은 그 길을 지금 달리는 버스의 교통포털 평일 실측 속도(`지선_실측속도_방향별.py`), 한 바퀴는 가장 느린 시간대 기준, 회차 {LAYOVER}분.", ""]
for name, f in SRC.items():
    names = [s for i, s in enumerate(f["정류장"]) if s not in f["정류장"][i + 1:]]   # 지선안 정류장(중복 처리는 지도와 같음)
    k = len(names)
    go, back = plan(names, TERMINAL_GO), plan(names[::-1], TERMINAL_BACK)
    for x in (go, back):   # 검사: 한 방향 안에서 유턴(진행 방향이 거의 반대로 꺾임)·같은 곳 되돌아오기 없음
        P = [tuple(p) for p in x["경로"]]
        for a, b, c in zip(P, P[1:], P[2:]):
            v1, v2 = ((b[0] - a[0]) * 89900, (b[1] - a[1]) * 110540), ((c[0] - b[0]) * 89900, (c[1] - b[1]) * 110540)
            n1, n2 = math.hypot(*v1), math.hypot(*v2)
            assert not (n1 > 1 and n2 > 1 and (v1[0] * v2[0] + v1[1] * v2[1]) / n1 / n2 < -0.9), (name, "유턴", b)
    go.pop("_ends"); back.pop("_ends")   # 갈 때·올 때는 각각 따로 한 줄로 가는 운행(끝에서 유턴·회차 길 없음)
    M = MEAS[name]; tm = lambda w, sl="하루 05~23시": M["방향"][w]["시간대"][sl]["분"]
    cyc = max(M["한바퀴_분"].values())   # 가장 느린 시간대(실측) 한 바퀴
    old = round(sum(d(a, b) for a, b in zip(f["경로"], f["경로"][1:])) / 1000, 2)
    r = {"갈때": go, "올때": back, "한바퀴_분": round(cyc, 1), "8분배차_필요대수": math.ceil(cyc / HEADWAY), "6대일때_배차_분": round(cyc / 6, 1), "예전_편도_km": old}
    out["노선"][name] = r
    md += [f"## {name}", "",
           "| | 길이 | 시간(실측, 하루 평균) | 정류장 | 이 방향에 없어 뺀 정류장 |", "|---|---|---|---|---|",
           f"| 예전(양방향 가정) | 편도 {old} km × 2 | — | {k}곳 | — |"]
    for lab, x, w in (("갈 때 (동 → 트램역)", go, "갈때"), ("올 때 (트램역 → 동)", back, "올때")):
        md.append(f"| {lab} | {x['길이_km']} km | {tm(w)}분 ({M['방향'][w]['시간대']['하루 05~23시']['속도']} km/h) | {len(x['정류장'])}곳 | {', '.join(f'{n}(+{m} m)' for n, m in x['건너뜀']) or '없음'} |")
    md += ["", "- 갈 때·올 때 모두 한쪽 차로를 따라 한 줄로 간다(유턴·되돌아오기 0곳, 스크립트가 검사함). 끝에서는 운행이 끝나고 반대 방향 첫 정류장에서 새 운행이 시작된다.",
           f"- 시간대별 편도(갈 때/올 때, 분): " + ", ".join(f"{sl} {tm('갈때', sl)}/{tm('올때', sl)}" for sl in M["한바퀴_분"]),
           f"- 한 바퀴(갈 때 + 올 때 + 끝에서 쉬는 시간 {LAYOVER}분, 가장 느린 시간대): **{cyc:.1f}분** → 8분 배차에 **{math.ceil(cyc / HEADWAY)}대** 필요. 6대면 배차 {cyc / 6:.1f}분.",
           f"- 갈 때 정류장: {' → '.join(s['이름'] + '(' + s['stopId'] + ')' for s in go['정류장'])}",
           f"- 올 때 정류장: {' → '.join(s['이름'] + '(' + s['stopId'] + ')' for s in back['정류장'])}", ""]
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/지선_방향별_경로.json"), "w"), ensure_ascii=False, indent=1)
open(os.path.join(ROOT, "ppt/지선_방향별_경로.md"), "w").write("\n".join(md))
print("\n".join(md))
