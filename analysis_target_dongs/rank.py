"""82개 행정동을 '트램에서 멀고, 버스로도 가기 힘들고, 노인이 많은' 순으로 순위 매김.

지표 4개 (모두 노인 인구 가중, 집계구 중심 기준):
  1. 노인 수            : SGIS 2024 동별 65세 이상
  2. 트램역까지 거리     : 가장 가까운 트램 정거장(45곳)까지 직선거리
  3. 버스 운행 횟수      : 485 m(노인 도보권) 안 정류장에 서는 노선의 시간당 운행 합 (60 / 배차)
  4. 생활시설까지 시간   : 정적분석2 C-3, 노인이 병원·복지관·시장까지 걸리는 시간(① 현재) 평균
각 지표를 82개 동 백분위(0~100, 높을수록 불리/많음)로 바꿔 평균 = 종합 점수.

실행: python3 analysis_target_dongs/rank.py   (저장소 루트에서)
출력: analysis_target_dongs/rank_result.csv
"""
import csv, json, math, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
WALK_M = 485  # 노인 도보 630 m ÷ 우회계수 1.3 (서윤님 계산과 같은 기준)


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


dongs = json.load(open(P("public/data/population/daejeon_elderly_dong_gu.json")))["dong"]["features"]
oas = json.load(open(P("public/data/population/daejeon_population_oa.geojson")))["features"]
tram = [f["geometry"]["coordinates"] for f in json.load(open(P("public/data/tram/daejeon_tram_stations.geojson")))["features"]]
rail = tram + [f["geometry"]["coordinates"] for f in json.load(open(P("public/data/subway/daejeon_subway_stations.geojson")))["features"]]
stops = json.load(open(P("public/data/bus/bus_stops.geojson")))["features"]
routes = {r["routeId"]: r for r in json.load(open(P("public/data/bus/bus_route_list.json")))["routes"]}
fac = json.load(open(P("analysis_target_dongs/static_equity_fac.json")))["동별"]

bph = {rid: 60 / r["intervalMin"] for rid, r in routes.items() if r.get("intervalMin")}
stop_pts = [(f["geometry"]["coordinates"], f["properties"]["routeIds"]) for f in stops]

acc = {f["properties"]["dong"]: [0, 0.0, 0.0, 0.0] for f in dongs}  # 노인, 노인×트램거리, 노인×버스운행, 노인×철도역거리
for oa in oas:
    e = oa["properties"]["elderlyPop"] or 0
    if not e:
        continue
    c = centroid(oa["geometry"])
    d = next((f["properties"]["dong"] for f in dongs if inside(c[0], c[1], f["geometry"])), None)
    if d is None:
        continue
    near = {rid for p, rids in stop_pts if dist(c, p) <= WALK_M for rid in rids}
    a = acc[d]
    a[0] += e
    a[1] += e * min(dist(c, t) for t in tram)
    a[2] += e * sum(bph.get(r, 0) for r in near)
    a[3] += e * min(dist(c, t) for t in rail)

rows = []
for f in dongs:
    n = f["properties"]["dong"]
    e_oa, ed, eb, er = acc[n]
    fx = fac.get(n)
    if not e_oa or not fx:
        print("건너뜀:", n)
        continue
    rows.append({
        "구": f["properties"]["gu"], "동": n,
        "노인수": f["properties"]["e"],
        "노인비율": round(100 * f["properties"]["e"] / f["properties"]["t"], 1),
        "트램역거리_m": round(ed / e_oa),
        "철도역거리_m": round(er / e_oa),
        "버스운행_회per시": round(eb / e_oa, 1),
        "시설시간_분": round((fx["1|병원급 이상"] + fx["1|복지관"] + fx["1|전통시장"]) / 3, 1),
    })

cols = [("노인수", 1), ("트램역거리_m", 1), ("버스운행_회per시", -1), ("시설시간_분", 1)]
for k, sign in cols:
    for r, p in zip(rows, pct([sign * r[k] for r in rows])):
        r["백분위_" + k] = round(p)
for r, p in zip(rows, pct([r["철도역거리_m"] for r in rows])):
    r["백분위_철도역거리_m"] = round(p)
for r in rows:
    r["종합점수"] = round(sum(r["백분위_" + k] for k, _ in cols) / len(cols), 1)
    # 참고 점수: 트램 대신 트램+지하철역 거리 (지하철역 옆 동은 트램 지선이 덜 필요)
    r["종합점수_철도기준"] = round(sum(r["백분위_" + (k if k != "트램역거리_m" else "철도역거리_m")] for k, _ in cols) / len(cols), 1)
for i, r in enumerate(sorted(rows, key=lambda r: -r["종합점수_철도기준"])):
    r["순위_철도기준"] = i + 1
rows.sort(key=lambda r: -r["종합점수"])
for i, r in enumerate(rows):
    r["순위"] = i + 1

assert len(rows) >= 80, len(rows)
assert all(0 <= r["종합점수"] <= 100 for r in rows)

out = P("analysis_target_dongs/rank_result.csv")
with open(out, "w", newline="", encoding="utf-8-sig") as fp:
    w = csv.DictWriter(fp, fieldnames=["순위", "구", "동", "종합점수", "순위_철도기준", "종합점수_철도기준", "노인수", "노인비율", "트램역거리_m", "철도역거리_m", "버스운행_회per시", "시설시간_분"] + ["백분위_" + k for k, _ in cols] + ["백분위_철도역거리_m"])
    w.writeheader()
    w.writerows(rows)
for r in rows[:15]:
    print(r["순위"], r["순위_철도기준"], r["구"], r["동"], r["종합점수"], r["종합점수_철도기준"], r["노인비율"], r["철도역거리_m"], r["노인수"], r["트램역거리_m"], r["버스운행_회per시"], r["시설시간_분"])
for r in rows:
    if r["동"] in ("산성동", "내동", "진잠동"):
        print("대상", r["순위"], r["순위_철도기준"], r["동"], r["종합점수"], r["종합점수_철도기준"], r["노인비율"], r["철도역거리_m"], r["노인수"], r["트램역거리_m"], r["버스운행_회per시"], r["시설시간_분"])
