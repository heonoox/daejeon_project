"""정적 분석 + 정원 제한: 버스가 정원(57명)에 차면 못 탄 승객은 ① 다른 노선 버스(같은 정류장 또는 200 m 안 정류장에서 타서 내릴 곳 근처까지 비슷한 경로로 가는 노선, 빈자리 있을 때)
   ② 없으면 다음 버스를 기다린다. 버스 한 대씩 정류장 순서대로 돌려 본다(05~12시, 평일).
  - 수요: 정류장별 시간대 승차(실측)가 시간 안에 고르게 온다. 내리는 곳은 tram_shift.py와 같은 OD 추정.
  - 크기 맞춤: 지금 배차·정원 제한 없이 돌린 결과가 실측 최대 재차(버스 1대)와 같도록 수요 배율을 맞춘다.
  - 다른 노선 빈자리: 그 노선의 실측 재차(평일 평균, 버스 1대)로 57명까지 남는 자리 × 시간당 대수. 갈아탄 사람은 그 노선 배차의 절반을 기다린다고 본다.
  - 못 탄 사람만 트램(선택): 정원 때문에 못 탄 승객 중 트램역 500 m 안 OD는 트램으로(트램 배차 8분의 절반 기다림). '다 옮기면'의 반대쪽 최소치.
  - 트램 전환(선택): 트램역 R m 안에서 타고 다른 트램역 R m 안에서 내리는 승객은 처음부터 트램으로 간다(최대치).
  - 102·605는 같이 줄인다고 보고(8↔11, 9↔12, 10↔13, 12↔16분) 서로의 빈자리는 새 배차·늘어난 재차로 계산.
  shortcut: 다른 노선 빈자리는 102·605 말고는 지금 배차·실측 재차 그대로(다른 노선까지 감차하면 그 노선도 cut에 넣는다).
출력: ppt/overflow_result.json, ppt/정원초과_다음버스_분석.md     실행: python3 ppt/overflow.py
"""
import contextlib, io, json, math, os, runpy
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(ROOT, "ppt/tram_shift.py"))
CAP, RS, OB, STOPS, TURN, near_station, xy, WD = (g[k] for k in ("CAP", "RS", "OB", "STOPS", "TURN", "near_station", "xy", "WD"))
ALL = {r["routeId"]: r for r in json.load(open(os.path.join(ROOT, "public/data/bus/bus_route_list.json")))["routes"]}
BYNO = {r["routeNo"]: r for r in ALL.values() if r["routeType"] == "2"}
H0, H1 = 5, 12
hk = lambda h: f"{h:02d}:00"

def turn_of(rid):
    st = STOPS[rid]; ids = [s["stopId"] for s in st]; t = TURN.get(rid)
    return ids.index(t) if t in ids else max(range(len(st)), key=lambda i: math.dist(xy(st[i]["lng"], st[i]["lat"]), xy(st[0]["lng"], st[0]["lat"])))

def ob_mean(rid, i, h):
    return sum(OB[rid].get(d, {}).get(str(i), {}).get(hk(h), 0) for d in WD) / 5

# 정류장 → (노선, 순번, 방향구간)  : 다른 노선 찾기용
AT = defaultdict(list)
for rid in ALL:
    if rid in STOPS and rid in OB and ALL[rid]["intervalMin"]:
        t = turn_of(rid)
        for i, s in enumerate(STOPS[rid]):
            AT[s["stopId"]].append((rid, i, 0 if i < t else 1))
POS = {rid: {} for rid in ALL}
for sid, lst in AT.items():
    for rid, i, d in lst:
        POS[rid].setdefault(sid, []).append((i, d))

SXY = {s["stopId"]: xy(s["lng"], s["lat"]) for rid in STOPS for s in STOPS[rid]}
WALK = 0.7 * 60                                     # 걷는 속도 m/분 (노인 0.7 m/s, 팀 기준), 비교용 0.9 m/s는 sim(walk=0.9)
_near = {}
def near(sid, Rm):
    if (sid, Rm) not in _near:
        p = SXY[sid]; _near[(sid, Rm)] = [(o, math.dist(p, q)) for o, q in SXY.items() if o == sid or math.dist(p, q) <= Rm]
    return _near[(sid, Rm)]
_alt = {}
def alt_routes(rid, si, sj, nstops, Rm):
    """si 근처(Rm)에서 타서 sj 근처(1.5×Rm)까지 같은 방향으로 가는 다른 노선, 정류장 수가 내 노선의 1.5배+2 이하(비슷한 경로).
    반환: [(노선, 탈 순번, 배차, 걷는 분)] 노선마다 가장 덜 걷는 것 하나, 걷기+기다림 짧은 순"""
    k = (rid, si, sj, Rm, WALK)
    if k not in _alt:
        best = {}
        dest = near(sj, Rm * 1.5)
        for so, wo in near(si, Rm):
            for r2, i, d in AT[so]:
                if r2 == rid: continue
                for sd, wd in dest:
                    for j, dj in POS[r2].get(sd, []):
                        if j > i and dj == d and j - i <= 1.5 * nstops + 2:
                            w = (wo + wd) / WALK
                            if r2 not in best or w < best[r2][3]:
                                best[r2] = (r2, i, ALL[r2]["intervalMin"], w)
        _alt[k] = sorted(best.values(), key=lambda x: x[2] / 2 + x[3])
    return _alt[k]

def sim(no, h2, cap=CAP, R=None, scale=1.0, use_alt=None, tram_over=None, cut=None, walk=0.7):  # use_alt: None=다른 노선 안 탐, 0=같은 정류장만, 200=200 m 안 정류장·비슷한 경로
    global WALK; WALK = walk * 60
    r = BYNO[no]; rid = r["routeId"]; st = STOPS[rid]; n = len(st); ids = [s["stopId"] for s in st]
    turn = turn_of(rid); dt = r["runTimeMin"] / max(turn, 1)          # 정류장 사이 평균 분
    sta = [near_station(xy(s["lng"], s["lat"]), R) for s in st] if R else [None] * n
    sto = [near_station(xy(s["lng"], s["lat"]), tram_over) for s in st] if tram_over else [None] * n  # 못 탄 사람만 트램으로
    tram_h = defaultdict(float); altby = defaultdict(float)
    val = lambda i, h, k: RS[rid]["stops"].get(ids[i], {}).get("byDay", {}).get("평일", {}).get(hk(h), {}).get(k, 0)
    seg = lambda i: (0, turn) if i < turn else (turn, n - 1)
    def od(i, h):   # 정류장 i 승객의 내릴 곳 비율 (트램 전환 승객 빼고), 승차 인원
        a, b = seg(i); down = {j: val(j, h, "alight") for j in range(i + 1, b + 1)}; s = sum(down.values())
        if s <= 0: return {}, 0
        keep = {j: v / s for j, v in down.items() if not (sta[i] is not None and sta[j] is not None and sta[i] != sta[j])}
        return keep, val(i, h, "board") * scale
    wait = defaultdict(lambda: defaultdict(float)); last = {}
    altuse = defaultdict(float)                        # (노선, 순번, 시) 이미 쓴 빈자리
    S = dict(승객=0.0, 처음부터_트램=0.0, 못탄뒤_트램=0.0, 못탄_횟수=0.0, 다른노선=0.0, 추가대기_분=0.0, 최대재차=0.0, 수요최대=0.0)
    load = defaultdict(list)
    t0 = 0.0
    while t0 < (H1 - H0) * 60:
        onboard = defaultdict(float)
        for i in range(n - 1):
            T = t0 + i * dt if i < turn else t0 + turn * dt + (i - turn) * dt
            h = H0 + int(T // 60)
            if h >= H1: break
            onboard.pop(i, None)                       # 내림
            if i == turn: onboard.clear()              # 회차점에서 모두 내림
            frac, b = od(i, h); arr = b * (T - last.get(i, T - h2)) / 60; last[i] = T
            for j, p in frac.items(): wait[i][j] += arr * p
            S["승객"] += arr * sum(frac.values()); S["처음부터_트램"] += arr * (1 - sum(frac.values())) if frac else 0
            if frac: tram_h[h] += arr * (1 - sum(frac.values()))
            want = sum(wait[i].values()); room = max(0.0, cap - sum(onboard.values()))
            S["수요최대"] = max(S["수요최대"], sum(onboard.values()) + want)
            take = min(1.0, room / want) if want > 0 else 0
            for j in list(wait[i]):
                q = wait[i][j]; onboard[j] += q * take; left = q * (1 - take)
                if left > 1e-9 and sto[i] is not None and sto[j] is not None and sto[i] != sto[j]:
                    S["못탄뒤_트램"] += left; S["추가대기_분"] += left * 4; tram_h[h] += left; left = 0.0   # 트램 첨두 8분 배차의 절반
                if left > 1e-9 and use_alt is not None:
                    for r2, i2, h_alt, w in alt_routes(rid, ids[i], ids[j], j - i, use_alt):
                        h_new = (cut or {}).get(ALL[r2]["routeNo"], h_alt)   # 같이 감차되는 노선은 새 배차, 재차도 그만큼 늘어남
                        if h_new / 2 + w >= h2: continue       # 다음 버스가 더 빠르면 안 갈아탐
                        key = (r2, i2, h)
                        free = max(0.0, cap - ob_mean(r2, i2, h) * h_new / h_alt) * h2 / h_new - altuse[key]  # 이 버스 간격 동안 그 노선 빈자리
                        m = min(left, max(0.0, free))
                        if m > 0:
                            altuse[key] += m; altby[ALL[r2]["routeNo"]] += m; left -= m; S["다른노선"] += m; S["추가대기_분"] += m * (h_new / 2 + w)
                        if left <= 1e-9: break
                wait[i][j] = left
                S["못탄_횟수"] += left; S["추가대기_분"] += left * h2        # 다음 버스까지 한 배차 더 기다림
            c = sum(onboard.values()); S["최대재차"] = max(S["최대재차"], c); load[(h, i)].append(c)
        t0 += h2
    S["트램_최대시간"] = f"{hk(max(tram_h, key=tram_h.get))} {max(tram_h.values()):.0f}명" if tram_h and max(tram_h.values()) > 0.5 else "-"
    S["갈아탄_노선"] = ", ".join(f"{k} {v:.0f}명" for k, v in sorted(altby.items(), key=lambda x: -x[1])[:6] if v >= 0.5) or "-"
    S["12시_남은대기"] = sum(sum(w.values()) for w in wait.values())
    pk = max(load, key=lambda k: sum(load[k]) / len(load[k]))
    S["가장붐비는곳"] = f"{hk(pk[0])} {st[pk[1]]['name']} 버스 1대 평균 {sum(load[pk]) / len(load[pk]):.1f}명"
    return {k: (round(v, 1) if isinstance(v, float) else v) for k, v in S.items()}, load

def calibrate(no):
    """정원 제한 없이 지금 배차로 돌린 시간·구간 평균 재차 최대값 = 실측 최대 재차가 되도록 배율"""
    r = BYNO[no]; rid = r["routeId"]; n = len(STOPS[rid])
    real = max((sum(OB[rid].get(d, {}).get(str(i), {}).get(hk(h), 0) for d in WD) / 5, i, h) for i in range(n) for h in range(H0, H1))
    _, load = sim(no, r["intervalMin"], cap=1e9)
    m = sum(load[(real[2], real[1])]) / len(load[(real[2], real[1])]) if load.get((real[2], real[1])) else max(sum(v) / len(v) for v in load.values())
    return real[0] / m, real

out = {}
PLANS = {"102": [8, 9, 10, 12], "605": [11, 12, 13, 16]}
for no, hs in PLANS.items():
    other = [o for o in PLANS if o != no][0]
    sc, real = calibrate(no)
    rows = {}
    for h2 in hs:
        cut = {other: PLANS[other][hs.index(h2)]}          # 102 8·9·10·12분 ↔ 605 11·12·13·16분을 같이 줄인다고 봄
        for R in (None, 300, 500):
            for alt, lab in ((None, "다음버스만"), (0, "다른노선O"), (200, "근처노선O")):
                s, _ = sim(no, h2, R=R, scale=sc, use_alt=alt, cut=cut)
                rows[f"{h2}분|트램{R or 0}m|{lab}"] = s
            s, _ = sim(no, h2, R=R, scale=sc, use_alt=200, cut=cut, walk=0.9)
            rows[f"{h2}분|트램{R or 0}m|근처노선O_빠른걸음"] = s
        s, _ = sim(no, h2, scale=sc, use_alt=200, tram_over=500, cut=cut)
        rows[f"{h2}분|못탄사람만트램500m|근처노선O"] = s
        s, _ = sim(no, h2, scale=sc, use_alt=200, tram_over=500, cut=cut, walk=0.9)
        rows[f"{h2}분|못탄사람만트램500m|근처노선O_빠른걸음"] = s
    out[no] = dict(수요배율=round(sc, 3), 실측최대재차=dict(명=round(real[0], 1), 시간=hk(real[2]), 정류장=STOPS[BYNO[no]["routeId"]][real[1]]["name"]), 결과=rows)
    base = rows[f"{hs[0]}분|트램0m|다음버스만"]
    assert base["최대재차"] <= CAP + 1e-6
    assert rows[f"{hs[-1]}분|트램0m|다음버스만"]["못탄_횟수"] >= base["못탄_횟수"]          # 배차 늘리면 못 탄 사람이 줄 수 없다
    assert rows[f"{hs[-1]}분|트램0m|다른노선O"]["못탄_횟수"] <= rows[f"{hs[-1]}분|트램0m|다음버스만"]["못탄_횟수"] + 1e-6
    assert rows[f"{hs[-1]}분|트램0m|근처노선O_빠른걸음"]["다른노선"] >= rows[f"{hs[-1]}분|트램0m|근처노선O"]["다른노선"] - 1e-6   # 빨리 걸으면 갈아타는 사람이 줄 수 없다
    assert rows[f"{hs[-1]}분|트램0m|근처노선O"]["다른노선"] >= rows[f"{hs[-1]}분|트램0m|다른노선O"]["다른노선"] - 1e-6   # 근처까지 보면 갈아탈 곳이 늘어야
json.dump(out, open(os.path.join(ROOT, "ppt/overflow_result.json"), "w"), ensure_ascii=False, indent=1)

# md 표
md = ["# 정원(57명)을 넘으면: 다음 버스를 기다리거나 다른 노선 버스로 (정적 분석)", "",
      "계산: `ppt/overflow.py` → `ppt/overflow_result.json` (05~12시, 평일, 버스 한 대씩 정류장 순서대로)",
      "- 버스가 57명이면 못 탄 승객은 ① 같은 정류장에서 같은 내릴 곳까지 가는 **다른 노선**에 빈자리가 있으면 그 버스(그 노선 배차의 절반을 기다림), ② 없으면 **다음 버스**(한 배차 더 기다림)",
      "- 다른 노선 빈자리 = (57 − 그 노선 실측 재차) × 시간당 대수. 다음 버스가 더 빨리 오면 갈아타지 않음",
      "- **근처 노선:** 200 m 안 정류장(길 건너·옆 정류장)에서 타서 내릴 곳 300 m 안 정류장까지 같은 방향으로 가고, 거치는 정류장 수가 내 노선의 1.5배+2 이하인 노선(비슷한 경로). 걷는 시간(노인 0.7 m/s)도 더함. 걷기 + 그 노선 배차 절반이 내 노선 배차보다 짧을 때만 갈아탐",
      "- 수요 크기는 지금 배차에서 실측 최대 재차와 같게 맞춤. 트램 R m = 트램역 R m 안에서 타고 다른 트램역 R m 안에서 내리는 승객은 트램으로 (최대치)",
      "- '못 탄 횟수'는 정원 때문에 한 번 남겨진 사람 수(두 번 남겨지면 2로 셈). '추가 대기'는 그 때문에 더 기다린 시간 합", ""]
md += ["## 요약 (출근 시간 포함 05~12시)", "", "| 노선 | 경우 | 트램으로 옮긴 사람 | 트램 가장 많은 시간 | 못 탄 횟수 | 다른 노선으로 | 추가 대기 (사람·분) |", "|---|---|---|---|---|---|---|"]
for no, hs in PLANS.items():
    for k, lab in ((f"{hs[0]}분|트램0m|다음버스만", f"지금 {hs[0]}분"),
                   (f"{hs[-1]}분|트램0m|다음버스만", f"팀안 {hs[-1]}분, 트램 전환 없음, 다음 버스만"),
                   (f"{hs[-1]}분|트램0m|다른노선O", f"팀안 {hs[-1]}분, 트램 전환 없음, 같은 정류장 다른 노선"),
                   (f"{hs[-1]}분|트램0m|근처노선O", f"팀안 {hs[-1]}분, 트램 전환 없음, 근처(200 m) 비슷한 경로 노선까지"),
                   (f"{hs[-1]}분|트램0m|근처노선O_빠른걸음", f"팀안 {hs[-1]}분, 트램 전환 없음, 근처 노선까지 (0.9 m/s로 걸으면)"),
                   (f"{hs[-1]}분|못탄사람만트램500m|근처노선O", f"팀안 {hs[-1]}분, 못 탄 사람만 트램(역 500 m 안) → 근처 노선"),
                   (f"{hs[-1]}분|못탄사람만트램500m|근처노선O_빠른걸음", f"팀안 {hs[-1]}분, 못 탄 사람만 트램 → 근처 노선 (0.9 m/s로 걸으면)"),
                   (f"{hs[-1]}분|트램500m|근처노선O", f"팀안 {hs[-1]}분, 트램역 500 m 안 승객 다 이동, 근처 노선까지")):
        s = out[no]["결과"][k]
        md.append(f"| {no} | {lab} | {s['처음부터_트램'] + s['못탄뒤_트램']:,.0f} | {s['트램_최대시간']} | {s['못탄_횟수']:,.0f} | {s['다른노선']:,.0f} | {s['추가대기_분']:,.0f} |")
md.append("")
md += ["못 탄 승객이 가장 많이 갈아탄 노선 (팀안, 트램 전환 없음, 근처 노선까지):"] + [f"- {no}번 → {out[no]['결과'][f'{PLANS[no][-1]}분|트램0m|근처노선O']['갈아탄_노선']} (0.9 m/s로 걸으면: {out[no]['결과'][f'{PLANS[no][-1]}분|트램0m|근처노선O_빠른걸음']['갈아탄_노선']})" for no in PLANS] + [""]
lo = {no: out[no]["결과"][f"{PLANS[no][-1]}분|못탄사람만트램500m|근처노선O"] for no in PLANS}
hi = {no: out[no]["결과"][f"{PLANS[no][-1]}분|트램500m|근처노선O"] for no in PLANS}
tot = lambda d: sum(v["처음부터_트램"] + v["못탄뒤_트램"] for v in d.values())
pk = lambda d: sum(float(v["트램_최대시간"].split()[1][:-1]) for v in d.values() if v["트램_최대시간"] != "-")
md += ["## 트램 쪽은 얼마나 늘어나나 (102·605 팀안, 트램역 500 m)",
       f"- 102·605에서 트램으로 옮기는 사람 (05~12시): **최소 {tot(lo):,.0f}명**(못 탄 사람만) ~ **최대 {tot(hi):,.0f}명**(트램으로 갈 수 있는 사람 다)",
       f"- 가장 많은 08시: 시간당 {pk(lo):,.0f} ~ {pk(hi):,.0f}명 (두 노선 합, 탑승 기준. 한 구간에 다 몰린다고 본 최대치)",
       f"- 트램 본선 수송능력 2,440명/시(8회 × 305명). 팀 정적 분석 08시 본선 최대 구간(보정 후) ① 약 1,070명 + 위 증가분 = 약 {1070 + pk(lo):,.0f} ~ {1070 + pk(hi):,.0f}명 → {100 * (1070 + pk(lo)) / 2440:.0f} ~ {100 * (1070 + pk(hi)) / 2440:.0f}%",
       "- 트램 하루 이용 예상 89,813명은 그대로: 그 추정은 겹치는 버스 승객을 이미 '최댓값'으로 넣었고 정원을 쓰지 않는다. 바뀌는 건 '102·605에서 몇 명이 옮겨 오나'와 시간당 혼잡률이다.", ""]
for no, o in out.items():
    md += [f"## {no}번 (실측 최대 재차 {o['실측최대재차']['명']}명, {o['실측최대재차']['시간']} {o['실측최대재차']['정류장']})", "",
           "| 배차 | 트램 전환 | 못 탄 승객 처리 | 05~12시 버스 승객 | 트램으로 | 못 탄 횟수 | 다른 노선으로 | 추가 대기 (사람·분) | 못 탄 1명당 | 12시 남은 대기 | 가장 붐비는 곳 |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, s in o["결과"].items():
        h2, R, a = k.split("|")
        hit = s["못탄_횟수"] + s["다른노선"]
        md.append(f"| {h2} | {'없음' if R == '트램0m' else ('못 탄 사람만 (500m)' if R.startswith('못탄') else R[2:] + ' 안 다 이동')} | {dict(다음버스만='다음 버스만', 다른노선O='같은 정류장 다른 노선 → 다음 버스', 근처노선O='근처 200 m 비슷한 경로 노선 → 다음 버스', 근처노선O_빠른걸음='근처 노선 (0.9 m/s로 걸으면) → 다음 버스')[a]} | {s['승객']:,.0f} | {s['처음부터_트램'] + s['못탄뒤_트램']:,.0f} | {s['못탄_횟수']:,.0f} | {s['다른노선']:,.0f} | {s['추가대기_분']:,.0f} | {(s['추가대기_분'] / hit if hit else 0):.1f}분 | {s['12시_남은대기']:.0f} | {s['가장붐비는곳']} |")
    md.append("")
md += ["## 한계",
       "- 수요가 한 시간 안에 고르게 온다고 봄(실제는 출근 몇 분에 몰림 → 못 탄 사람은 이보다 많을 수 있음).",
       "- 102·605는 같이 줄인다고 보고 서로의 빈자리를 새 배차로 계산. 그 밖의 노선은 지금 배차·실측 재차 그대로.",
       "- 근처 노선은 한 번에 가는 노선만 봄(두 번 갈아타는 경로는 안 봄). 걷는 속도는 노인 0.7 m/s(팀 기준), 0.9 m/s 결과를 비교로 따로 표시.",
       "- 실제로 몇 명이 기다리다 포기하는지, 도로 정체로 버스가 몰려 오는지는 SUMO(동적)로 확인."]
open(os.path.join(ROOT, "ppt/정원초과_다음버스_분석.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
