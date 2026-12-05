# 대전 82개 동: 지선 없이 지금(걷기 또는 기존 버스 한 번) 트램역까지 20분·30분 안에 못 가는 노인 순위
# 못 감 = 걸어서도 버스 한 번으로도 트램에 못 감('꼭필요'). 20분 밖 = 못 감 + 20분 넘게 걸림
# 실행: python3 ppt/대화_분석/동별_트램접근_순위.py → ppt/대화_분석/동별_트램접근_순위.json, ppt/동별_트램접근_순위.md
import json, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
src = open(os.path.join(ROOT, "ppt/feeder_life.py")).read(); L = {"__file__": os.path.join(ROOT, "ppt/feeder_life.py")}
exec(src[:src.index("def plan(")], L)
D = L["dong"]; rows = {n: [] for n in D}
TRAM = [tuple(f["geometry"]["coordinates"]) for f in json.load(open(os.path.join(ROOT, "public/data/tram/daejeon_tram_stations.geojson")))["features"]]
BUS = [tuple(f["geometry"]["coordinates"]) for f in L["STOPS"]]
SUB = [tuple(f["geometry"]["coordinates"]) for f in json.load(open(os.path.join(ROOT, "public/data/subway/daejeon_subway_stations.geojson")))["features"]]
for oa in L["R"]["oas"]:
    e = oa["properties"]["elderlyPop"] or 0
    if not e: continue
    c = L["centroid"](oa["geometry"])
    n = next((n for n, f in D.items() if L["inside"](c[0], c[1], f["geometry"])), None)
    if n: T, need = L["t0"](c); rows[n].append((e, T, need, min(L["dist"](c, q) for q in SUB) <= L["WALK_M"], min(L["dist"](c, q) for q in BUS)))
out = []
for n, rs in rows.items():
    E = sum(e for e, *_ in rs)
    if not E: continue
    o20 = sum(e for e, T, nd, *_ in rs if nd or T > 20); o30 = sum(e for e, T, nd, *_ in rs if nd or T > 30)
    out.append(dict(동=n, 구=D[n]["properties"]["gu"], 노인=round(E), 못감=round(sum(e for e, _, nd, *_ in rs if nd)), 밖20=round(o20), 밖30=round(o30), 밖20_비율=round(100 * o20 / E), 밖30_비율=round(100 * o30 / E), 트램역_km=round(min(L["dist"](L["centroid"](D[n]["geometry"]), q) for q in TRAM) / 1000, 1), 버스정류장_m=round(sum(e * bm for e, *_, bm in rs) / E), 지하철_걸어서=round(100 * sum(e for e, _, _, sb, _ in rs if sb) / E)))
out.sort(key=lambda r: -r["밖30"])
assert len(out) > 70
json.dump(out, open(os.path.join(ROOT, "ppt/대화_분석/동별_트램접근_순위.json"), "w"), ensure_ascii=False, indent=1)
TG = {"석교동", "산성동", "진잠동"}
md = ["# 동별 트램 접근 순위 — 지선 없이 트램역까지 20분·30분 안에 못 가는 노인", "",
      "계산: `python3 ppt/대화_분석/동별_트램접근_순위.py`. 지금 = 걷기(0.7 m/s, 485 m) 또는 기존 버스 한 번(배차 ÷ 2 대기 포함) 중 빠른 것, 트램역 300 m 안 정류장까지.",
      "- **못 감:** 걸어서도 버스 한 번으로도 트램에 못 가는 노인.",
      "- **20분 밖 · 30분 밖:** 못 감 + 그 시간보다 오래 걸리는 노인.",
      "- **지하철 걸어서:** 1호선 역까지 걸어서(485 m 안) 갈 수 있는 노인 비율. 높으면 트램이 멀어도 지하철로 다닐 수 있다.",
      "- **트램역 거리:** 동 중심에서 가장 가까운 트램역까지 직선거리. 멀면 지선이 길어진다.",
      "- 순위는 30분 밖 노인 수 순이다. ★는 지금 지선 대상 동.", "",
      "| 순위 | 동 | 구 | 노인 | 30분 밖 | (비율) | 20분 밖 | (비율) | 못 감 | 지하철 걸어서 | 트램역 거리 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for i, r in enumerate(out[:25], 1):
    s = "★" if r["동"] in TG else ""
    md.append(f"| {i} | {s}{r['동']} | {r['구']} | {r['노인']:,} | **{r['밖30']:,}** | {r['밖30_비율']}% | {r['밖20']:,} | {r['밖20_비율']}% | {r['못감']:,} | {r['지하철_걸어서']}% | {r['트램역_km']} km |")
for t in TG:
    i = next(i for i, r in enumerate(out, 1) if r["동"] == t); md.append(f"\n- {t}: 30분 밖 {i}위 / 20분 밖 {sorted(out, key=lambda r: -r['밖20']).index(out[i - 1]) + 1}위")
md += ["", "## 20분 밖 노인 수 순위", "", "버스 정류장 = 노인이 사는 집계구에서 가장 가까운 버스 정류장까지 직선거리(노인 수로 가중 평균).", "",
       "| 순위 | 동 | 구 | 노인 | 20분 밖 | (비율) | 못 감 | 가까운 버스 정류장 | 트램역 거리 | 지하철 걸어서 |", "|---|---|---|---|---|---|---|---|---|---|"]
for i, r in enumerate(sorted(out, key=lambda r: -r["밖20"])[:30], 1):
    md.append(f"| {i} | {'★' if r['동'] in TG else ''}{r['동']} | {r['구']} | {r['노인']:,} | **{r['밖20']:,}** | {r['밖20_비율']}% | {r['못감']:,} | {r['버스정류장_m']} m | {r['트램역_km']} km | {r['지하철_걸어서']}% |")
open(os.path.join(ROOT, "ppt/동별_트램접근_순위.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
