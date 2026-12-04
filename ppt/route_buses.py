"""노선별 운행 버스 대수 추정 (노선별 공식 대수가 공개되지 않아 시간표로 역산).
  대수 = 올림((편도 운행시간 x 2 + 회차 휴식 L) ÷ 출퇴근 배차),  출퇴근 배차 = 평일 배차 - 2분
  근거: 보유 1,094대 - 예비 64대 = 운행 1,030대(현재 값). 버스운송사업조합 답변: 출퇴근 시간에는 평균 배차를 약 2~3분 줄여 운행
    → 버스 대수는 가장 자주 다니는 출퇴근 배차가 정한다. 2~3분 중 작은 쪽(2분)을 써서 적게 잡는다.
  회차 휴식 L: 대전 시내버스 113개 노선 합계가 1,030대에 가장 가깝게 되는 값. 세종·계룡 등 광역 노선에도 같은 방식을 쓴다.
출력: ppt/노선별_버스대수_추정.md     실행: python3 ppt/route_buses.py
"""
import csv, json, math, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
R = J("public/data/bus/bus_route_list.json")["routes"]
ov = {r["노선"]: r["트램300m안_비율"] for r in J("ppt/route_overlap_result.json")["노선별"]}
STOPS = J("public/data/bus/bus_route_stops.json")
FLEET, SPARE = 1094, 64  # 보유 대수, 예비차 (팀 확인 값)
RUN = FLEET - SPARE       # 운행 버스 1,030대 (조합 답변의 964대는 예전 값)
PEAK = 2                  # 출퇴근 배차 단축(분)
# shortcut: 유형 코드 뜻은 노선 번호·기종점으로 추정, 공식 코드표 확인 필요
GROUP = {"1": "대전 급행", "2": "대전 간선", "4": "대전 지선", "5": "대전 마을",
         "6": "대전 대덕특구 순환", "3": "세종 연계", "7": "세종 연계", "8": "청주·오송 연계", "9": "계룡·논산 연계"}
CITY = ("1", "2", "4", "5", "6")  # 6 = 대덕특구 순환(탑립동·봉산동, 대전 노선)
need = lambda r, h, L, d=PEAK: math.ceil((2 * r["runTimeMin"] + L) / max(h - d, 1))
city = [r for r in R if r["routeType"] in CITY]
L = min(range(0, 91), key=lambda L: abs(sum(need(r, r["intervalMin"], L) for r in city) - RUN))
assert len(R) == 141 and len(city) == 113
assert abs(sum(need(r, r["intervalMin"], L) for r in city) - RUN) <= 10, L

def ends(r):
    st = STOPS.get(r["routeId"], [])
    return f"{st[0]['name']} ~ {max(st, key=lambda s: math.dist((s['lat'], s['lng']), (st[0]['lat'], st[0]['lng'])))['name']}" if st else ""

rows = []
for r in R:
    h = r["intervalMin"]
    rows.append(dict(r=r, g=GROUP[r["routeType"]], base=need(r, h, 0, 0), n=need(r, h, L), p1=need(r, h + 1, L), p2=need(r, h + 2, L)))
sums = {}
for x in rows:
    s = sums.setdefault(x["g"], [0, 0, 0]); s[0] += 1; s[1] += x["base"]; s[2] += x["n"]
cut = {no: (need(r, r["intervalMin"], L), need(r, h2, L)) for no, h2 in (("102", 12), ("605", 16)) for r in city if r["routeNo"] == no}
spare = sum(a - b for a, b in cut.values())
low = sum(need(r, r["intervalMin"], 0, 0) - need(r, h2, 0, 0) for no, h2 in (("102", 12), ("605", 16)) for r in city if r["routeNo"] == no)
assert low == 13 and spare >= low, (cut, low)  # 시간표만으로 센 13대가 가장 적게 잡은 값

out = [f"# 노선별 운행 버스 대수 추정 (141개 노선, 평일)\n",
       "## 계산 방법",
       f"- 대수 = 올림((편도 운행시간 × 2 + 회차 휴식 {L}분) ÷ 출퇴근 배차). 출퇴근 배차 = 평일 배차 − {PEAK}분. 시간표: 대전 버스 노선정보 API(`public/data/bus/bus_route_list.json`)",
       f"- 운행 버스 **{RUN:,}대** = 보유 {FLEET:,}대 − 예비 {SPARE}대. 버스운송사업조합 답변: 출퇴근 시간에는 평균 배차를 약 2~3분 줄여 운행 → 버스 대수는 출퇴근 배차가 정하므로 2분(적게 잡는 쪽)을 썼다.",
       f"- 회차 휴식 {L}분은 대전 시내버스 113개 노선 합계가 {RUN:,}대에 맞도록 정한 값이다.",
       "- 세종·계룡 등 광역 노선도 같은 방식(같은 휴식 시간)으로 계산했다. 맞춰 볼 공식 합계가 없어 검증은 못 했다.",
       "- 검증: 차량등록정보 대전 번호판 1,071대(`ppt/bus_registration_count.json`)와도 비슷하다. 등록정보는 차 1대가 평균 23개 노선에 기록돼 노선별로는 쓸 수 없다.",
       "- 범위: 왼쪽은 출퇴근 단축·회차 휴식 없이 시간표만으로 센 최소값, 오른쪽이 추정 대수. 노선별로 ±2~3대 틀릴 수 있다.",
       f"- 감차 확인(개편안 102번 8→12분, 605번 11→16분): 이 방식이면 102번 {cut['102'][0]}→{cut['102'][1]}대, 605번 {cut['605'][0]}→{cut['605'][1]}대 → {spare}대. 출퇴근 단축·휴식 없이 시간표만으로 세면 {low}대 → **남는 버스는 적게 잡아도 {low}대**\n",
       "## 합계", "| 구분 | 노선 수 | 시간표만 | 휴식 포함 추정 |", "|---|---|---|---|"]
for g in dict.fromkeys(GROUP.values()):
    if g in sums:
        out.append(f"| {g} | {sums[g][0]} | {sums[g][1]} | {sums[g][2]} |")
ct = [sum(sums[GROUP[t]][i] for t in CITY) for i in (0, 1, 2)]
out.append(f"| **대전 시내버스 소계** | **{ct[0]}** | **{ct[1]}** | **{ct[2]}** (실제 {RUN:,}) |")
out.append(f"| 전체 | {len(R)} | {sum(x['base'] for x in rows)} | {sum(x['n'] for x in rows)} |\n")
for g in dict.fromkeys(GROUP.values()):
    grp = sorted([x for x in rows if x["g"] == g], key=lambda x: -x["n"])
    if not grp:
        continue
    out += [f"## {g} ({len(grp)}개 노선, {sum(x['n'] for x in grp)}대)",
            "| 노선 | 기점 ~ 반환점 | 편도(분) | 배차(분) | 추정 대수 | 범위(시간표만~추정) | 배차 +1분 | 배차 +2분 | 트램 300 m 안 정류장 % |",
            "|---|---|---|---|---|---|---|---|---|"]
    for x in grp:
        r, n = x["r"], x["n"]
        out.append(f"| {r['routeNo']} | {ends(r)} | {r['runTimeMin']} | {r['intervalMin']} | **{n}** | {x['base']}~{n} | {x['p1']} ({x['p1'] - n:+d}) | {x['p2']} ({x['p2'] - n:+d}) | {ov.get(r['routeNo'], '')} |")
    out.append("")
open(os.path.join(ROOT, "ppt/노선별_버스대수_추정.md"), "w").write("\n".join(out))
with open(os.path.join(ROOT, "ppt/노선별_버스대수_추정.csv"), "w", newline="", encoding="utf-8-sig") as f:  # 엑셀·미리캔버스 표용
    w = csv.writer(f)
    w.writerow(["구분", "노선", "노선ID", "기점~반환점", "편도운행_분", "평일배차_분", "추정대수", "시간표만_대수", "배차+1분_대수", "배차+2분_대수", "트램300m안_정류장_%"])
    for x in sorted(rows, key=lambda x: (list(GROUP.values()).index(x["g"]), -x["n"])):
        r = x["r"]
        w.writerow([x["g"], r["routeNo"], r["routeId"], ends(r), r["runTimeMin"], r["intervalMin"], x["n"], x["base"], x["p1"], x["p2"], ov.get(r["routeNo"], "")])
print("L", L, "대전", ct, "남는 버스", low, "~", spare); print("\n".join(out[8:21]))
