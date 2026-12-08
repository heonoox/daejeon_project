"""82개 행정동을 '트램에서 멀고, 버스 한 번으로도 트램역에 가기 힘들고, 노인이 많은' 순으로 순위 매김.

종합 점수 지표 4개 (모두 노인 인구 가중, 집계구 중심 기준):
  1. 노인 수              : SGIS 2024 동별 65세 이상
  2. 트램역까지 거리       : 가장 가까운 트램 정거장(45곳)까지 직선거리
  3. 트램역까지 시간       : 걸어가기 vs 버스 한 번(갈아타지 않고) 중 빠른 쪽
                            버스 = 정류장까지 걷기 + 대기(배차÷2) + 탑승(트램역 300 m 안 정류장까지, 14.4 km/h)
  4. 생활시설까지 시간     : 정적분석2 C-3, 노인이 병원·복지관·시장까지 걸리는 시간(① 현재) 평균
각 지표를 82개 동 백분위(0~100, 많을수록·길수록 높음)로 바꿔 평균 = 종합 점수.

실행: python3 analysis_target_dongs/rank.py   (저장소 루트에서)
출력: analysis_target_dongs/rank_result.csv
"""
import csv, json, math, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
WALK_M = 485        # 노인 도보권: 0.7 m/s × 15분 = 630 m ÷ 우회계수 1.3 (서윤님 계산과 같은 기준)
TRAM_STOP_M = 300   # 트램역 근처 정류장 (회의록 4-1 기준)
WALK_MIN_PER_M = 1.3 / 0.7 / 60   # 직선 1 m를 노인(0.7 m/s, 팀 기준)이 걷는 분
BUS_MIN_PER_M = 60 / 14400        # 버스 14.4 km/h (102번 실제, 지선 초안과 같은 값)
INF = float("inf")


def dist(a, b):
    dx = math.radians(b[0] - a[0]) * math.cos(math.radians(a[1])) * 6371000
    dy = math.radians(b[1] - a[1]) * 6371000
    return math.hypot(dx, dy)


def centroid(g):
    ring = g["coordinates"][0] if g["type"] == "Polygon" else max((p[0] for p in g["coordinates"]), key=len)
    return sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)


def inside(x, y, g):
    for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
        r, ins, j = poly[0], False, len(poly[0]) - 1
        for i in range(len(r)):
            (xi, yi), (xj, yj) = r[i], r[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                ins = not ins
            j = i
        if ins:
            return True
    return False


def pct(values):
    """값 -> 백분위(0~100). 같은 값은 평균 순위."""
    s = sorted(values)
    return [100 * (sum(v < x for v in s) + (sum(v == x for v in s) - 1) / 2) / (len(s) - 1) for x in values]


def ride_to_tram(seq, tram):
    """노선 정류장 순서에서, 각 정류장 -> 진행 방향으로 처음 만나는 트램역 근처 정류장까지 거리(m)."""
    pts = [(s["lng"], s["lat"]) for s in seq]
    near = [min(dist(p, t) for t in tram) <= TRAM_STOP_M for p in pts]
    out = [INF] * len(pts)
    for i in range(len(pts) - 1, -1, -1):
        out[i] = 0 if near[i] else (dist(pts[i], pts[i + 1]) + out[i + 1] if i + 1 < len(pts) else INF)
    best = {}
    for s, d in zip(seq, out):
        best[s["stopId"]] = min(best.get(s["stopId"], INF), d)
    return best


dongs = json.load(open(P("public/data/population/daejeon_elderly_dong_gu.json")))["dong"]["features"]
oas = json.load(open(P("public/data/population/daejeon_population_oa.geojson")))["features"]
tram = [f["geometry"]["coordinates"] for f in json.load(open(P("public/data/tram/daejeon_tram_stations.geojson")))["features"]]
stops = json.load(open(P("public/data/bus/bus_stops.geojson")))["features"]
routes = {r["routeId"]: r for r in json.load(open(P("public/data/bus/bus_route_list.json")))["routes"]}
seqs = json.load(open(P("public/data/bus/bus_route_stops.json")))
fac = json.load(open(P("analysis_target_dongs/static_equity_fac.json")))["동별"]

# 노선별: 정류장 -> 트램역 근처까지 탑승 거리, 대기 = 배차 ÷ 2
ride = {rid: ride_to_tram(seq, tram) for rid, seq in seqs.items() if routes.get(rid, {}).get("intervalMin")}
wait = {rid: routes[rid]["intervalMin"] / 2 for rid in ride}
stop_pts = [(f["geometry"]["coordinates"], f["properties"]["stopId"], f["properties"]["routeIds"]) for f in stops]

# 동별 누적: 노인, 노인×트램거리, 노인×트램역시간, 버스 한 번으로 못 가는 노인
acc = {f["properties"]["dong"]: [0, 0.0, 0.0, 0] for f in dongs}
for oa in oas:
    e = oa["properties"]["elderlyPop"] or 0
    if not e:
        continue
    c = centroid(oa["geometry"])
    d = next((f["properties"]["dong"] for f in dongs if inside(c[0], c[1], f["geometry"])), None)
    if d is None:
        continue
    d_tram = min(dist(c, t) for t in tram)
    bus = INF
    for p, sid, rids in stop_pts:
        w = dist(c, p)
        if w > WALK_M:
            continue
        for rid in rids:
            r = ride.get(rid, {}).get(sid, INF)
            if r < INF:
                bus = min(bus, w * WALK_MIN_PER_M + wait[rid] + r * BUS_MIN_PER_M)
    walk = d_tram * WALK_MIN_PER_M
    a = acc[d]
    a[0] += e
    a[1] += e * d_tram
    a[2] += e * min(walk, bus)
    a[3] += e * (bus == INF and d_tram > WALK_M)  # 걸어서도, 버스 한 번으로도 못 감

rows = []
for f in dongs:
    n = f["properties"]["dong"]
    e_oa, ed, et, eno = acc[n]
    fx = fac.get(n)
    if not e_oa or not fx:
        print("건너뜀:", n)
        continue
    rows.append({
        "구": f["properties"]["gu"], "동": n,
        "노인수": f["properties"]["e"],
        "노인비율": round(100 * f["properties"]["e"] / f["properties"]["t"], 1),
        "트램역거리_m": round(ed / e_oa),
        "트램역시간_분": round(et / e_oa, 1),
        "버스한번불가_노인비율": round(100 * eno / e_oa, 1),
        "시설시간_분": round((fx["1|병원급 이상"] + fx["1|복지관"] + fx["1|전통시장"]) / 3, 1),
    })

cols = ["노인수", "트램역거리_m", "트램역시간_분", "시설시간_분"]
for k in cols:
    for r, p in zip(rows, pct([r[k] for r in rows])):
        r["백분위_" + k] = round(p)
for r in rows:
    r["종합점수"] = round(sum(r["백분위_" + k] for k in cols) / len(cols), 1)
rows.sort(key=lambda r: -r["종합점수"])
for i, r in enumerate(rows):
    r["순위"] = i + 1

assert len(rows) >= 80, len(rows)
assert all(0 <= r["종합점수"] <= 100 for r in rows)
assert all(r["트램역시간_분"] <= r["트램역거리_m"] * WALK_MIN_PER_M + 0.1 for r in rows)  # 걷기보다 길 수 없음

out = P("analysis_target_dongs/rank_result.csv")
with open(out, "w", newline="", encoding="utf-8-sig") as fp:
    w = csv.DictWriter(fp, fieldnames=["순위", "구", "동", "종합점수", "노인수", "노인비율", "트램역거리_m", "트램역시간_분", "버스한번불가_노인비율", "시설시간_분"] + ["백분위_" + k for k in cols])
    w.writeheader()
    w.writerows(rows)
for r in rows[:20] + [r for r in rows if r["동"] in ("산성동", "내동", "진잠동")]:
    print(r["순위"], r["구"], r["동"], r["종합점수"], r["노인수"], r["노인비율"], r["트램역거리_m"], r["트램역시간_분"], r["버스한번불가_노인비율"], r["시설시간_분"])

# 대상 동 선정: 점수 순으로 보되, 지선이 '필요'하고 '닿는' 동만
#   필요: 걸어서도 버스 한 번으로도 트램에 못 가는 노인이 있다 (0%면 이미 버스 한 번으로 감)
#   닿음: 트램역까지 직선 3 km 이하 (실제 길 3.9 km, 지선 14.4 km/h로 약 16분). 더 멀면 짧은 지선이 아니라 새 간선
FEEDER_MAX_M = 3000
pick = [r for r in rows if r["버스한번불가_노인비율"] > 0 and r["트램역거리_m"] <= FEEDER_MAX_M][:3]
print("선정:", [(r["순위"], r["동"]) for r in pick])
for th in (2500, 3000, 3500, 4000):  # 기준 거리를 바꿔도 같은 3개 동인지
    assert [r["동"] for r in rows if r["버스한번불가_노인비율"] > 0 and r["트램역거리_m"] <= th][:3] == [r["동"] for r in pick], th
