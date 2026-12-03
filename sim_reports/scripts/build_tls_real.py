# SUMO 신호를 실제 대전 신호(UTIC 평일 계획)처럼 고정식으로 바꿈: 교차로별 시간대(TOD) 주기·옵셋 + WAUT로 시간대 전환
#  - 녹색 순서·상태는 지금 SUMO 신호안 그대로, 녹색 길이만 실제 주기에 맞게 비례 조정 (노랑·전적색은 그대로)
#  - 한 방향만 신호가 있는 횡단보도형(현시 3개 이하)은 차량 빨간불을 실제 보행 현시 길이로 늘림
#  - 실제 교차로와 40 m 안에서 짝지어지지 않은 신호는 대전 전체 시간대별 중앙값 주기 사용
# 사용: python3 build_tls_real.py <SUMO tls add 파일들(나중 파일이 우선)...> <net.xml> <signal_phase_timing.json> <출력.add.xml>
import sys, re, json, math, statistics as st, subprocess, collections, pyproj
*tls_files, net, real_json, out = sys.argv[1:]
prog = {}
for f in tls_files:
    for m in re.finditer(r'<tlLogic id="([^"]+)"[^>]*>(.*?)</tlLogic>', open(f).read(), re.S):
        prog[m.group(1)] = re.findall(r'<phase ([^>]*)/>', m.group(2))
loc = re.search(r'netOffset="([-\d.]+),([-\d.]+)".*?projParameter="([^"]+)"', subprocess.run(['grep', '-m1', '<location', net], capture_output=True, text=True).stdout)
off = (float(loc.group(1)), float(loc.group(2))); tr = pyproj.Transformer.from_crs('EPSG:4326', loc.group(3), always_xy=True)
jx = {m.group(1): (float(m.group(2)), float(m.group(3))) for m in re.finditer(r'id="([^"]+)" type="traffic_light" x="([-\d.]+)" y="([-\d.]+)"',
      subprocess.run(['grep', '-oE', '<junction id="[^"]+" type="traffic_light" x="[-0-9.]+" y="[-0-9.]+"', net], capture_output=True, text=True).stdout)}
real = []
for f in json.load(open(real_json))['features']:
    p = f['plans'].get(str(f['weekdayPlan'].get('3')))   # 평일(수요일) 계획
    if not p: continue
    x, y = tr.transform(f['lng'], f['lat']); real.append((x + off[0], y + off[1], sorted(p, key=lambda e: e['startMin']), f['name']))
# 대전 전체 시간대별 중앙값 (짝 없는 신호용): 매시 정각 기준
def at(plan, minute):
    cur = plan[-1]
    for e in plan:
        if e['startMin'] <= minute: cur = e
    return cur
default = [{'startMin': h * 60, 'cycleSec': int(st.median(at(r[2], h * 60)['cycleSec'] for r in real)), 'offsetSec': 0, 'ringA': []} for h in range(24)]
def tod(plan):   # 같은 주기·옵셋이 이어지면 합침
    res = []
    for e in plan:
        if not res or (e['cycleSec'], e['offsetSec']) != (res[-1]['cycleSec'], res[-1]['offsetSec']): res.append(e)
    return res
g = lambda a, k: re.search(k + r'="([^"]*)"', a).group(1) if re.search(k + r'="', a) else None
stats = collections.Counter(); lines = ['<additional>']; wauts = []; matched = []
for tid, ph in prog.items():
    ids = [tid] if tid in jx else [j for j in jx if j in tid]
    plan, name = default, None
    if ids:
        x = sum(jx[j][0] for j in ids) / len(ids); y = sum(jx[j][1] for j in ids) / len(ids)
        best = min(real, key=lambda r: (r[0] - x) ** 2 + (r[1] - y) ** 2)
        if math.hypot(best[0] - x, best[1] - y) <= 40: plan, name = best[2], best[3]
    stats['실제 교차로와 짝지음' if name else '대전 중앙값 주기'] += 1
    if name: matched.append((tid, name))
    plan = tod(plan)
    green = [i for i, a in enumerate(ph) if g(a, 'minDur') is not None]
    trans = sum(float(g(a, 'duration')) for i, a in enumerate(ph) if i not in green)
    cross = len(ph) <= 3 and len(green) == 1
    if cross: stats['횡단보도형'] += 1
    for e in plan:
        C = e['cycleSec']; d = [float(g(a, 'duration')) for a in ph]
        if cross:   # 차량 빨간불 = 실제 보행 현시 (실제 2현시면 짧은 쪽, 아니면 25초)
            slots = [s for s in e['ringA'] if s]
            ped = min(slots) if len(slots) == 2 else 25
            red = [i for i, a in enumerate(ph) if set(g(a, 'state')) <= {'r'}]
            for i in red: d[i] = ped / len(red)
            d[green[0]] = max(5, C - sum(d[i] for i in range(len(d)) if i != green[0]))
        else:
            G = sum(d[i] for i in green); avail = max(5 * len(green), C - trans)
            for i in green: d[i] = max(5, d[i] * avail / G)
        lines.append(f'    <tlLogic id="{tid}" type="static" programID="r{e["startMin"]}" offset="{e["offsetSec"]}">')
        lines += [f'        <phase duration="{round(d[i])}" state="{g(a, "state")}"/>' for i, a in enumerate(ph)]
        lines.append('    </tlLogic>')
    start = at(plan, 0)['startMin']
    w = [f'    <WAUT id="w_{tid}" refTime="0" period="86400" startProg="r{start}">']
    w += [f'        <wautSwitch time="{e["startMin"] * 60}" to="r{e["startMin"]}"/>' for e in plan]
    w += ['    </WAUT>', f'    <wautJunction wautID="w_{tid}" junctionID="{tid}"/>']
    wauts += w
lines += wauts + ['</additional>']
open(out, 'w').write('\n'.join(lines) + '\n')
assert len(prog) == sum(v for k, v in stats.items() if k != '횡단보도형')
print(len(prog), '개 신호', dict(stats))
json.dump(matched, open(out + '.matched.json', 'w'), ensure_ascii=False)
