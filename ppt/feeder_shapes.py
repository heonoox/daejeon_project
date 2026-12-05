"""지선 모양 비교 — 방사형(트램역 1곳) · 트램역 2곳 지나는 긴 선 · 원형(한 방향) · 원형(양방향), 석교 4 · 산성 5 · 진잠 5대.
  목표: 노인이 트램역·생활시설(병원급·복지관·시장)에 빨리 가게. 효과 식은 feeder_life/feeder_jinjam과 같음(노인 0.7 m/s, 목적지 4종 합, 60분에서 자름).
  - 트램역 갈아타기: 노선이 지나는 '모든' 트램역(300 m 안 정류장)에서 됨(종점만이 아님)
  - 길: 실제 도로(표준노드링크) 최단 경로, 지나는 기존 정류장 30 m 안 모두 정차, 새 정류장 없음
  - 선: 한 바퀴 = 길이 × 2 ÷ 14.4 km/h + 회차 10분 / 원형 한 방향: 길이 ÷ 14.4 km/h + 10분, 타면 한 방향으로만 감
    원형 한 방향은 갈 때·올 때를 평균(왕복이면 꼭 한 바퀴 → 평균 반 바퀴 탐). 원형 양방향: 버스를 두 방향에 나눔(배차는 대수가 적은 쪽 기준), 가까운 방향으로 감
  - 배차는 트램 8분의 배수(8·16·24분) 중 버스 대수로 되는 가장 짧은 것
  - 왔다 갔다 금지: 선은 경유점이 시작 → 끝 방향으로 차례대로(200 m 여유), 도로 길이 ≤ 시작~끝 직선 × 1.6, 같은 길로 돌아옴. 원형은 중심을 한 방향으로 한 바퀴
  - 트램 선로와 나란히 25% 넘게 달리거나 같은 길을 10% 넘게 되돌아가는 노선은 뺌(트램과 중복·지그재그 방지)
  - 노선 짜기: 경유 후보(근처 트램역, 노인이 많은 정류장, 시설 앞 정류장)를 효과가 가장 크게 느는 자리에 하나씩 끼워 넣음
출력: ppt/feeder_shapes_result.json, ppt/지선_모양비교.md     실행: python3 ppt/feeder_shapes.py
shortcut: 끼워 넣기(greedy)라 최선이 아닐 수 있음, 일방통행·회차 공간 무시.
"""
import json, math, os
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
src = open(os.path.join(ROOT, "ppt/feeder_jinjam.py")).read(); ns = {"__file__": os.path.join(ROOT, "ppt/feeder_jinjam.py")}
exec(src[:src.index("cands = []")], ns)
L, N, SP, FAC, TRAM, d, tree, walk, overlap, routes, KIND = (ns[k] for k in ("L", "N", "SP", "FAC", "TRAM", "d", "tree", "walk", "overlap", "routes", "KIND"))
R, centroid, inside, t0, home, now, DEST = L["R"], L["centroid"], L["inside"], L["t0"], L["home"], L["now"], L["DEST"]
WALK_M, NEED_M, WMIN, BMIN, CAP_T, RAIL, LIFE, NEAR = L["WALK_M"], L["NEED_M"], L["WMIN"], L["BMIN"], L["CAP_T"], L["RAIL"], L["LIFE"], L["NEAR"]
KINDS = ["트램역"] + list(DEST)
TRAMNEAR = {n: any(d(p, t) <= NEAR for t in TRAM.values()) for p, n in SP}
OBJ = os.environ.get("OBJ", "시간")   # 시간: 노인 × 줄어든 분 / 경유: 탈 수 있는 노인 × 이 버스로 갈 수 있는 목적지 종류 수(트램역·병원·복지관·시장)
FAST = 2 if OBJ == "최종" else 0   # 최종: 2분 넘게 빨라져야 "빨라짐"(그 아래는 체감 못 함)
BACK = 0.03 if OBJ == "최종" else 0.10   # 같은 길 되돌아가기 허용 비율(교차로 회전 정도만)
BUSES = {"석교동": 4, "산성동": 5, "진잠동": 5}
GYE = os.environ.get("GYE") == "1"   # 진잠만, 계룡 방면(진잠동 서남쪽) 정류장을 꼭 지나고, 기존 지선 한 노선과 50% 넘게 겹치면 뺌
GYE_D = json.load(open(os.path.join(ROOT, "ppt/대화_분석/진잠_계룡수요.json"))) if GYE else {}
GYE_ST = set(GYE_D.get("정류장_좌표", {}))   # 계룡시 정류장(대전 경계 밖)
GYE_USE = GYE_D.get("정류장별_낮_승하차", {})   # 평일 낮 10~16시 대전 버스 승하차
if GYE: BUSES = {"진잠동": 5}
if os.environ.get("ONLY"): BUSES = {k: int(v) for k, v in (x.split(":") for x in os.environ["ONLY"].split(","))}   # 예: ONLY=석교동:6 (결과는 화면에만)
V, LAY = 14.4, 10

# 트램 선로 격자(지선이 트램과 나란히 달리는지 판정), 같은 길 되돌아가기 판정
TGRID = set()
for v in json.load(open(os.path.join(ROOT, "public/data/tram/daejeon_tram_line_shape.json"))).values():
    co = v["line"]
    for a_, b_ in zip(co, co[1:]):
        k = max(1, int(d(a_, b_) // 15))
        for i in range(k + 1): TGRID.add((int((a_[0] + (b_[0] - a_[0]) * i / k) / 0.0003), int((a_[1] + (b_[1] - a_[1]) * i / k) / 0.0003)))
def shape_ok(pts):  # 트램과 나란히 25% 넘게, 같은 길 되돌아가기 10% 넘게면 안 됨
    tot = tram = back = 0.0; seen = {}
    for j, (a_, b_) in enumerate(zip(pts, pts[1:])):
        L_ = d(a_, b_); tot += L_; m = ((a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2); c = (int(m[0] / 0.0003), int(m[1] / 0.0003))
        if any((c[0] + i, c[1] + k) in TGRID for i in (-1, 0, 1) for k in (-1, 0, 1)): tram += L_
        if c in seen and tot - seen[c] > 300: back += L_
        seen.setdefault(c, tot)
    return tot > 0 and tram / tot <= 0.25 and back / tot <= BACK

def oas_of(name):
    g = L["dong"][name]["geometry"]; out = []
    for oa in R["oas"]:
        e = oa["properties"]["elderlyPop"] or 0; c = centroid(oa["geometry"])
        if e and inside(c[0], c[1], g):
            T, need = t0(c)
            out.append(dict(c=home(oa["geometry"], c), e=e, pop=oa["properties"]["totalPop"] or 0, need=need, T=dict(트램역=T, **{k: now(c, k) for k in DEST})))
    return out

def waypoints(oas):
    wc = (sum(o["e"] * o["c"][0] for o in oas) / sum(o["e"] for o in oas), sum(o["e"] * o["c"][1] for o in oas) / sum(o["e"] for o in oas))
    W = [(f"★{n}", p) for n, p in TRAM.items() if d(p, wc) <= 3500]
    def pick(cand, k):
        out = []
        for n, p in cand:
            if all(d(p, q) >= 400 for _, q in W + out): out.append((n, p))
            if len(out) == k: break
        return out
    score = lambda p: sum(o["e"] for o in oas if d(o["c"], p) <= (NEED_M if o["need"] else WALK_M))
    W += pick(sorted(((n, p) for p, n in SP if d(p, wc) <= 3000), key=lambda t: -score(t[1])), 10)            # 노인이 많은 정류장
    W += pick(sorted(((n, p) for p, n in SP if FAC.get(n) and d(p, wc) <= 3000), key=lambda t: d(t[1], wc)), 8)  # 시설 앞 정류장
    if GYE:   # 계룡 방면 정류장 후보(노인 많은 순)
        W += pick(sorted(((n, p) for p, n in ns["STARTS"]), key=lambda t: -score(t[1])), 6)   # 진잠 서남쪽(계룡 방면)
        W += pick(sorted(((n, tuple(p)) for n, p in GYE_D["정류장_좌표"].items() if GYE_USE.get(n, 0) > 0 and d(p, wc) <= 7000), key=lambda t: -GYE_USE.get(t[0], 0)), 8)   # 계룡 승하차 많은 정류장
    if OBJ == "최종":   # 트램에 못 가는 노인 가까운 정류장 (새로 닿는 노인 후보)
        nscore = lambda p: sum(o["e"] for o in oas if o["need"] and d(o["c"], p) <= NEED_M)
        W += pick(sorted(((n, p) for p, n in SP if d(p, wc) <= 4000 and nscore(p) > 0), key=lambda t: -nscore(t[1])), 5)
    return W

def run(name, B):
    oas = oas_of(name); W = waypoints(oas); P = dict(W)
    TR = {n: tree(p) for n, p in W}
    SEG = {}
    def seg(a, b):  # 경유점 a → b 도로 길, 그 길의 정류장
        if (a, b) not in SEG:
            Lm, pts = walk(TR[a], P[b])
            st = []
            if pts:
                bb = (min(q[0] for q in pts) - 0.0005, max(q[0] for q in pts) + 0.0005, min(q[1] for q in pts) - 0.0005, max(q[1] for q in pts) + 0.0005)
                for p, n in SP:
                    if bb[0] <= p[0] <= bb[1] and bb[2] <= p[1] <= bb[3]:
                        dd, at = N["near_line"](p, pts)
                        if dd <= 30: st.append((at, n, p))
            SEG[(a, b)] = (Lm, pts, sorted(st)) if pts else None   # 도로가 이어지지 않는 경유점(작은 섬)은 못 씀
        return SEG[(a, b)]
    def build(seq, loop):
        legs = list(zip(seq, seq[1:] + seq[:1])) if loop else list(zip(seq, seq[1:]))
        stops, off, pts = [], 0.0, []
        for a, b in legs:
            if seg(a, b) is None: return None
            Lm, line, st = seg(a, b)
            if a.startswith("★"): stops.append((off, a, P[a]))
            for at, n, p in st:
                if not stops or stops[-1][1] != n: stops.append((off + at, n, p))
            off += Lm; pts += line
        if not loop and seq[-1].startswith("★"): stops.append((off, seq[-1], P[seq[-1]]))
        return off, stops, pts
    def orderly(seq, loop):  # 왔다 갔다 금지: 선은 시작 → 끝 방향으로 차례대로, 원형은 중심을 한 방향으로 돎
        q = [P[n] for n in seq]
        if loop:
            cx, cy = sum(x for x, _ in q) / len(q), sum(y for _, y in q) / len(q)
            ang = [math.atan2((y - cy) * 110540, (x - cx) * 89900) for x, y in q]
            dif = [(ang[(i + 1) % len(q)] - ang[i] + math.pi) % (2 * math.pi) - math.pi for i in range(len(q))]
            return all(v > 0 for v in dif) or all(v < 0 for v in dif)
        (ax, ay), (bx, by) = q[0], q[-1]; ux, uy = (bx - ax) * 89900, (by - ay) * 110540; n_ = math.hypot(ux, uy)
        if n_ < 500: return False
        pr = [((x - ax) * 89900 * ux + (y - ay) * 110540 * uy) / n_ for x, y in q]
        return all(b_ >= a_ - 200 for a_, b_ in zip(pr, pr[1:]))
    def ev(seq, shape):
        if not orderly(seq, shape.startswith("원형")): return None
        loop = shape.startswith("원형"); b_ = build(seq, loop)
        if b_ is None: return None
        Lm, stops, pts = b_; km = Lm / 1000
        if not loop and Lm > 1.6 * d(P[seq[0]], P[seq[-1]]): return None   # 선은 시작~끝 직선의 1.6배 안 (돌아가는 길 금지)
        if not stops or not shape_ok(pts): return None
        if GYE:
            if not any(n in GYE_ST for n in seq): return None
            if max([v for r_, v in overlap(pts).items() if routes.get(r_, {}).get("routeType") == "4"] or [0]) > float(os.environ.get("OVMAX", "0.5")): return None
        run_min = km / V * 60
        if loop:
            bd = (B // 2, B - B // 2) if shape == "원형양방향" else (B,)
            h = next((h for h in (8, 16, 24, 32) if min(bd) * h >= run_min + LAY), None)
        else: h = next((h for h in (8, 16, 24) if B * h >= 2 * run_min + LAY), None)
        if h is None or (shape != "원형양방향" and h > 24): return None
        tram = {i for i, (_, n, p) in enumerate(stops) if n.startswith("★") or TRAMNEAR.get(n)}
        if not tram: return None
        tk = {"트램역": tram, **{k: {i for i, (_, n, p) in enumerate(stops) if (k in FAC.get(n, ()) if not n.startswith("★") else any(d(p, q) <= NEAR for q, _ in DEST[k]))} for k in DEST}}
        def ride(i, j):
            x = stops[j][0] - stops[i][0]
            if not loop: return abs(x)
            return Lm / 2 if shape == "원형" else min(x % Lm, (-x) % Lm)   # 한 방향 원형: 갈 때 + 올 때 = 한 바퀴 → 왕복 평균은 반 바퀴
        nk = need_ok = 0.0; kf = defaultdict(float)
        who = {}   # 집계구 번호 → 빨라지는 목적지 (두 노선 합칠 때 겹치는 사람 빼려고)
        gain = 0.0; per = defaultdict(lambda: dict(노인=0, 꼭필요=0, 트램인구=0, 생활노인=0))
        for oi, o in enumerate(oas):
            ss = [(d(o["c"], p) * WMIN, i) for i, (_, n, p) in enumerate(stops) if not n.startswith("★") and d(o["c"], p) <= (NEED_M if o["need"] else WALK_M)]
            if not ss: continue
            best = {}
            for k in KINDS:
                ts = [w + h / 2 + ride(i, t) * BMIN for w, i in ss for t in tk[k] if t != i]
                if ts: best[k] = min(ts)
            dlt = {k: min(o["T"][k], CAP_T) - min(v, CAP_T) for k, v in best.items() if v < o["T"][k]}
            dlt = {k: v for k, v in dlt.items() if v > FAST}
            if not dlt: continue
            q = per[stops[min(ss)[1]][1]]; q["노인"] += o["e"]; q["꼭필요"] += o["e"] * o["need"]
            if "트램역" in dlt: q["트램인구"] += o["pop"]
            if set(dlt) - {"트램역"}: q["생활노인"] += o["e"]
            gain += o["e"] * sum(dlt.values()); nk += o["e"] * len(dlt); need_ok += o["e"] * (o["need"] and "트램역" in dlt)
            for k in dlt: kf[k] += o["e"]
            who[oi] = sorted(dlt)
        acc = 0.0   # 경유 점수: 걸어서 탈 수 있는 노인 × 이 노선이 데려다주는 목적지 종류 수 (지금보다 빠른지는 안 봄)
        for o in oas:
            ss = {i for i, (_, n, p) in enumerate(stops) if not n.startswith("★") and d(o["c"], p) <= (NEED_M if o["need"] else WALK_M)}
            if ss: acc += o["e"] * sum(1 for k in KINDS if tk[k] - ss or (tk[k] & ss and len(ss) > 1))
        fac = {k: sorted({stops[i][1].lstrip("★") for i in tk[k]}) for k in KINDS}
        mins = gain
        if OBJ == "경유": gain = acc + 50 * sum(map(len, fac.values()))   # 시설 정류장 하나당 작은 가산(동점 깨기)
        gye = sum(GYE_USE.get(n, 0) for _, n, _ in stops if n in GYE_ST)   # 계룡 정류장 평일 낮 승하차(트램 갈아타기 잠재 이용자)
        if OBJ == "최종": gain = nk + 0.1 * mins + need_ok + gye   # 빨라지는 (노인 × 목적지 종류) + 줄어든 분 조금 + 트램에 새로 닿는 노인 한 번 더
        ntram = len({n for n, p in W if n.startswith("★") and any(d(p, s[2]) <= NEAR for s in stops)})
        return dict(seq=seq, shape=shape, km=km, h=h, stops=stops, pts=pts, per=per, gain=gain, acc=acc, fac=fac, ntram=ntram, mins=mins, nk=nk, kf=dict(kf), need_ok=need_ok, gye=gye, who=who)
    trams = [n for n, _ in W if n.startswith("★")]; others = [n for n, _ in W]
    out = {}
    for shape in ("방사형", "트램2곳", "원형", "원형양방향"):
        if shape == "트램2곳": seeds = [[a, b] for a in trams for b in trams if a < b]
        elif shape == "방사형": seeds = [[w, t] for t in trams for w in others if w != t and not w.startswith("★")]
        else: seeds = [[t, a, b] for t in trams for a in others for b in others if t != a and a < b and b != t]   # 원형은 세 점부터(두 점은 같은 길 왕복)
        cands = sorted((e for e in (ev(s, shape) for s in seeds) if e and (shape != "트램2곳" or e["ntram"] >= 2)), key=lambda e: -e["gain"])
        best_ = None
        for cur in cands[:3 if OBJ == "최종" else 1]:   # 최종: 좋은 출발점 3개에서 각각 키워 보고 가장 좋은 것
            while cur:
                tries = []
                for w in others:
                    if w in cur["seq"]: continue
                    rng = range(0, len(cur["seq"])) if shape == "방사형" else range(0, len(cur["seq"]) + 1)   # 방사형은 끝(트램역)을 안 바꿈
                    for i in rng:
                        e = ev(cur["seq"][:i] + [w] + cur["seq"][i:], shape)
                        if e and e["gain"] > cur["gain"] + 300 and (shape != "트램2곳" or e["ntram"] >= 2): tries.append(e)
                if OBJ == "최종" and len(cur["seq"]) > 3:   # 빼기: 경유점을 빼서 더 좋아지면 뺌
                    for i in range(len(cur["seq"]) - (1 if shape == "방사형" else 0)):
                        e = ev(cur["seq"][:i] + cur["seq"][i + 1:], shape)
                        if e and e["gain"] > cur["gain"] + 300 and (shape != "트램2곳" or e["ntram"] >= 2): tries.append(e)
                if not tries: break
                cur = max(tries, key=lambda e: e["gain"])
            if cur and (best_ is None or cur["gain"] > best_["gain"]): best_ = cur
        cur = best_
        if cur: out[shape] = cur
    needy = sum(o["e"] for o in oas if o["need"])
    rows = {}
    for shape, e in out.items():
        per = e["per"]; ben = sum(q["노인"] for q in per.values())
        walkable = sum(o["e"] for o in oas if any(d(o["c"], p) <= (NEED_M if o["need"] else WALK_M) for _, n, p in e["stops"] if not n.startswith("★")))
        ov = overlap(e["pts"]); fe = max([v for r, v in ov.items() if routes.get(r, {}).get("routeType") == "4"] or [0])
        rows[shape] = dict(경유=[n.lstrip("★") + (" (트램역)" if n.startswith("★") else "") for n in e["seq"]], 도로길이_km=round(e["km"], 1), 배차=e["h"], 정류장수=len(e["stops"]),
                           지나는_트램역=e["ntram"], 더빨라진_노인=round(ben), 노인1명당_줄어든_분=round(e["mins"] / ben, 1) if ben else 0, 줄어든_노인분_합=round(e["mins"]), 목적지별_빨라지는_노인={k: round(v) for k, v in e["kf"].items()}, 점수=round(e["gain"]), 계룡_정류장=[n for _, n, _ in e["stops"] if n in GYE_ST], 계룡_낮_승하차=round(e["gye"]), 정류장별_빨라지는_노인={n.lstrip("★"): round(q["노인"]) for n, q in per.items()}, 경유점_종류={n.lstrip("★"): ("트램역" if n.startswith("★") else "") for n in e["seq"]},
                           꼭필요노인_덮음=round(sum(q["꼭필요"] for q in per.values())), 꼭필요노인_전체=round(needy), 걸어서_탈수있는_노인=round(walkable),
                           트램_하루승차=round(sum(2 * q["트램인구"] * RAIL for q in per.values())), 생활_하루승차=round(sum(q["생활노인"] * LIFE for q in per.values())),
                           기존지선_최대겹침=round(100 * fe), 경유점수=round(e["acc"]), 집계구별_빨라짐={str(i): v for i, v in e["who"].items()}, 집계구_노인={str(i): o["e"] for i, o in enumerate(oas) if i in e["who"]}, 경유시설=e["fac"], 정류장=[n.lstrip("★") for _, n, _ in e["stops"]], 경로=e["pts"])
    return rows

res = {n: run(n, b) for n, b in BUSES.items()}
for n, rows in res.items():
    assert rows, n
    for r in rows.values(): assert r["배차"] <= 32 and r["지나는_트램역"] >= 1
if OBJ != "시간":
    json.dump(res, open(os.path.join(ROOT, "ppt/feeder_final_only_result.json" if os.environ.get("ONLY") else "ppt/feeder_access_result.json" if OBJ == "경유" else "ppt/feeder_final_gye_result.json" if GYE else "ppt/feeder_final_result.json"), "w"), ensure_ascii=False, indent=1)
    for n, rows in res.items():
        for s_, r in rows.items(): print(n, s_, r["경유"], r["도로길이_km"], r["배차"], r["정류장수"], "트램", r["지나는_트램역"], "탈수있는", r["걸어서_탈수있는_노인"], "점수", r["경유점수"], "빨라짐", r["더빨라진_노인"], r["줄어든_노인분_합"], "겹침", r["기존지선_최대겹침"], {k: len(v) for k, v in r["경유시설"].items()}, r["목적지별_빨라지는_노인"], "새로닿음", r["꼭필요노인_덮음"], "점수", r["점수"], "계룡", r["계룡_낮_승하차"], r["계룡_정류장"])
    raise SystemExit
json.dump(res, open(os.path.join(ROOT, "ppt/feeder_shapes_result.json"), "w"), ensure_ascii=False, indent=1)

f = lambda v: f"{round(v):,}"
md = ["# 지선 모양 비교 — 방사형 · 트램역 2곳 지나는 긴 선 · 원형 (석교 4 · 산성 5 · 진잠 5대)", "",
      "계산: `ppt/feeder_shapes.py` → `ppt/feeder_shapes_result.json`. 목표는 노인이 트램역·병원·복지관·시장에 빨리 가는 것이다.", "",
      "## 계산 조건",
      "- 실제 도로 최단 경로로 잇고, 지나는 기존 정류장에 모두 선다. 새 정류장은 없다.",
      "- 트램은 종점만이 아니라 노선이 지나는 **모든 트램역**(300 m 안 정류장)에서 갈아탄다.",
      "- **방사형:** 동 → 트램역 1곳(종점). **트램역 2곳:** 트램역 두 곳 이상을 지나는 선. 양방향으로 다니고, 한 바퀴 = 길이 × 2 ÷ 14.4 km/h + 회차 10분이다.",
      "- **원형(한 방향):** 버스가 모두 한 방향으로 돈다. 한 바퀴 = 길이 ÷ 14.4 km/h + 10분이고, 탄 사람은 그 방향으로만 간다. 갈 때 짧게 타면 올 때 길게 타야 해서, 갈 때·올 때를 평균하면 언제나 반 바퀴를 탄다고 셌다.",
      "- **원형(양방향):** 버스를 두 방향에 나눠서, 가까운 방향으로 간다. 대신 방향마다 버스가 절반이라 배차가 길다.",
      "- 배차는 트램 8분의 배수(8·16·24분) 중 버스 대수로 되는 가장 짧은 것이다. 노선은 근처 트램역, 노인이 많은 정류장, 시설 앞 정류장을 효과가 가장 크게 느는 자리에 하나씩 끼워 넣어 만들었다.",
      "- **왔다 갔다 금지:** 선은 경유점이 시작에서 끝 방향으로 차례대로 놓이고(200 m 여유), 도로 길이가 시작~끝 직선거리의 1.6배를 넘지 않는다. 버스는 같은 길로 돌아온다. 원형은 중심을 한 방향으로 한 바퀴 돈다.",
      "- 트램 선로와 나란히 25% 넘게 달리거나 같은 길을 10% 넘게 되돌아가는 노선은 뺐다(트램과 중복, 지그재그 방지).",
      "- '더 빨라지는 노인'은 지금(걷기, 기존 버스 한 번)보다 빨라지는 노인만 센다. 옮겨 타기만 하고 시간이 안 줄면 0이다.", ""]
for n, rows in res.items():
    md += [f"## {n} (버스 {BUSES[n]}대)", "", "| 모양 | 경유 | 도로 · 배차 | 정류장 | 지나는 트램역 | 더 빨라지는 노인 | 1명당 | 노인 × 줄어든 분 합 | 트램 못 가는 노인 덮음 | 하루 탑승 (트램 + 생활) | 기존 지선 겹침 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    top = max(rows.values(), key=lambda r: r["줄어든_노인분_합"])
    for s, r in rows.items():
        b = "**" if r is top else ""
        md.append(f"| {b}{s}{b} | {' → '.join(r['경유'])} | {r['도로길이_km']} km · {r['배차']}분 | {r['정류장수']}곳 | {r['지나는_트램역']}곳 | {b}{f(r['더빨라진_노인'])}명{b} | {r['노인1명당_줄어든_분']}분 | {f(r['줄어든_노인분_합'])} | {f(r['꼭필요노인_덮음'])} / {f(r['꼭필요노인_전체'])} | {f(r['트램_하루승차'])} + {f(r['생활_하루승차'])} | {r['기존지선_최대겹침']}% |")
    md.append("")
md += ["## 한계", "- 끼워 넣기 방식이라 최선의 노선이라는 보장은 없다. 일방통행·회차 공간·도로 폭은 보지 않았다.",
       "- 원형 한 방향은 반대쪽으로 가려면 한 바퀴를 거의 다 돌아야 해서, 효과는 노선 모양에 크게 좌우된다."]
open(os.path.join(ROOT, "ppt/지선_모양비교.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
