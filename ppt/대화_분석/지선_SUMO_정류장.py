"""지선 2개 방향별 정류장 → SUMO busStop(id·이름) 대응표.
SUMO busStop id = "stop_" + 정류장 nodeId (bus_stops.geojson). 그 busStop의 차로 방향이 노선 진행 방향과 맞는지
net.xml 차로 모양으로 확인하고, 안 맞거나 없으면 같은 이름 SUMO busStop 중 방향 맞고 가장 가까운 것을 쓴다.
입력: ppt/대화_분석/지선_방향별_경로.json, origin/sumo-pc-files 의 sumo/bus_stops_v5.add.xml · sumo/net.xml.gz
출력: ppt/지선_SUMO_정류장.md, ppt/대화_분석/지선_SUMO_정류장.json
"""
import gzip, io, json, math, os, subprocess, xml.etree.ElementTree as ET
from pyproj import Transformer
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
git = lambda p: subprocess.run(["git", "-C", ROOT, "show", "origin/sumo-pc-files:" + p], capture_output=True, check=True).stdout

BS = {}
for e in ET.fromstring(git("sumo/bus_stops_v5.add.xml")).iter("busStop"):
    BS[e.get("id")] = {"name": e.get("name"), "lane": e.get("lane"), "pos": (float(e.get("startPos")) + float(e.get("endPos"))) / 2}
LANE = {}; off = None
for ev, e in ET.iterparse(io.BytesIO(gzip.decompress(git("sumo/net.xml.gz")))):
    if e.tag == "location":
        off = tuple(map(float, e.get("netOffset").split(","))); proj = e.get("projParameter")
    elif e.tag == "lane":
        LANE[e.get("id")] = [tuple(map(float, p.split(","))) for p in e.get("shape").split()]
    elif e.tag == "edge":
        e.clear()
tr = Transformer.from_crs("EPSG:4326", proj, always_xy=True)
xy = lambda lng, lat: (lambda x, y: (x + off[0], y + off[1]))(*tr.transform(lng, lat))

def at(shape, pos):
    """차로 위 pos(m) 지점 좌표와 진행 방향(단위벡터)."""
    run = 0.0
    for a, b in zip(shape, shape[1:]):
        L = math.dist(a, b)
        if L and run + L >= pos or b == shape[-1]:
            t = min(1, max(0, (pos - run) / L)) if L else 0
            return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), ((b[0] - a[0]) / L, (b[1] - a[1]) / L) if L else (0, 0)
        run += L

def heading(path, p):
    """노선 위 p에 가장 가까운 구간의 진행 방향."""
    best = None
    for a, b in zip(path, path[1:]):
        L = math.dist(a, b)
        if not L:
            continue
        t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L ** 2))
        dd = math.dist(p, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        if best is None or dd < best[0]:
            best = (dd, ((b[0] - a[0]) / L, (b[1] - a[1]) / L))
    return best

NODE = {f["properties"]["stopId"]: f["properties"]["nodeId"] for f in J("public/data/bus/bus_stops.geojson")["features"]}
BYNAME = {}
for k, v in BS.items():
    BYNAME.setdefault(v["name"], []).append(k)

def check(sid, path):
    s = BS[sid]; p, dvec = at(LANE[s["lane"]], s["pos"])
    dd, hvec = heading(path, p)
    return dd, dvec[0] * hvec[0] + dvec[1] * hvec[1], p

out, md = {}, ["# 지선 2개 방향별 정류장 — SUMO busStop 대응", "",
               "계산: `python3 ppt/대화_분석/지선_SUMO_정류장.py`. SUMO 파일은 `sumo-pc-files` 브랜치의 `sumo/bus_stops_v5.add.xml`, `sumo/net.xml.gz`.",
               "- SUMO busStop id = `stop_` + 정류장 nodeId. 차로 방향이 노선 진행 방향과 같은지(방향 일치 = 차로 방향 · 노선 방향 > 0.5), 노선에서 얼마나 떨어졌는지 확인했다.", ""]
for name, r in J("ppt/대화_분석/지선_방향별_경로.json")["노선"].items():
    out[name] = {}
    for leg in ("갈때", "올때"):
        path = [xy(*p) for p in r[leg]["경로"]]
        rows = []
        # shortcut: SUMO 같은 정류장이 연달아 나오면 하나로 합침(이름 같은 정류장 두 개가 한 SUMO 정류장에 붙는 경우)
        for i, st in enumerate(r[leg]["정류장"], 1):
            sid = "stop_" + NODE[st["stopId"]]; note = ""
            ok = sid in BS and BS[sid]["lane"] in LANE
            if ok:
                dd, dot, _ = check(sid, path); ok = dot > 0.5 and dd < 40
            if not ok:   # 같은 이름 SUMO 정류장 중 방향 맞고 가장 가까운 것
                cands = [(check(k, path), k) for k in BYNAME.get(st["이름"], []) if BS[k]["lane"] in LANE]
                cands = [(c[0], k) for c, k in cands if c[1] > 0.5 and c[0] < 80]
                if cands:
                    new = min(cands)[1]
                    note = f"{sid} 대신(방향·위치)" if new != sid else f"종점: 노선 끝 교차로에서 {min(cands)[0]:.0f} m 더 들어간 곳"
                    sid = new; ok = True
                elif i in (1, len(r[leg]["정류장"])) and BYNAME.get(st["이름"]):   # 종점: 한쪽에만 있으면 회차해서 그 차로로 들어옴
                    sid = min(BYNAME[st["이름"]], key=lambda k: check(k, path)[0]); ok = True
                    note = "종점 회차: SUMO에 이 이름 정류장이 반대 차로 하나뿐 → 블록을 돌거나 유턴해 그 차로로 들어와 섬(갈 때·올 때 같은 정류장)"
                else:
                    note = "SUMO에 이 방향 정류장 없음"
            dd, dot, _ = check(sid, path) if sid in BS and BS[sid]["lane"] in LANE else (None, None, None)
            rows.append({"순서": i, "이름": st["이름"], "정류장ID": st["stopId"], "SUMO_busStop": sid if ok else None,
                         "SUMO_이름": BS[sid]["name"] if ok else None, "SUMO_차로": BS[sid]["lane"] if ok else None,
                         "노선까지_m": round(dd, 1) if ok else None, "비고": note})
        rows = [x for j, x in enumerate(rows) if not (j and x["SUMO_busStop"] and x["SUMO_busStop"] == rows[j - 1]["SUMO_busStop"])]
        for j, x in enumerate(rows, 1):
            x["순서"] = j
        out[name][leg] = rows
        lab = "갈 때 (동 → 트램역 앞)" if leg == "갈때" else "올 때 (트램역 앞 → 동)"
        md += [f"## {name} · {lab} · {r[leg]['길이_km']} km", "", "| 순서 | SUMO 이름 | SUMO busStop id | SUMO 차로 | 노선까지 | 비고 |", "|---|---|---|---|---|---|"]
        md += [f"| {x['순서']} | {x['SUMO_이름'] or x['이름']} | {x['SUMO_busStop'] or '—'} | {x['SUMO_차로'] or '—'} | {'' if x['노선까지_m'] is None else str(x['노선까지_m']) + ' m'} | {x['비고']} |" for x in rows]
        md += ["", "SUMO 순서: " + " → ".join(f"{x['SUMO_이름']}({x['SUMO_busStop']})" for x in rows if x["SUMO_busStop"]), ""]
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/지선_SUMO_정류장.json"), "w"), ensure_ascii=False, indent=1)
open(os.path.join(ROOT, "ppt/지선_SUMO_정류장.md"), "w").write("\n".join(md))
print("\n".join(md))
