# 주요 교차로별 시뮬레이션 도로 그림(한 방향 차로 수, 표준과 다르면 괄호) + 확인 목록 md
import re, pickle, math, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from pyproj import Transformer
fs = [f for f in fm.findSystemFonts() if 'Nanum' in f or 'CJK' in f]; fm.fontManager.addfont(fs[0]); plt.rcParams['font.family'] = fm.FontProperties(fname=fs[0]).get_name()
fw = Transformer.from_crs("EPSG:4326", "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True)
OFF = (336545.23, 3996649.38); R = 230
sel = pickle.load(open('lanecheck/major_sel.pkl', 'rb'))
cmp = {r['e']: r for r in pickle.load(open('lanecheck/compare.pkl', 'rb'))}
C = [(r,) + tuple(a - o for a, o in zip(fw.transform(r['lo'], r['la']), OFF)) for r in sel]
net = open('osm_lean_v42.net.xml').read(); E = []
for m in re.finditer(r'<edge id="([^":][^"]*)" from="[^"]+" to="[^"]+"[^>]*?type="highway\.([^"]+)"[^>]*>(.*?)</edge>', net, re.S):
    e, ty, body = m.groups()
    if ty in ('footway', 'path', 'steps', 'pedestrian', 'cycleway', 'track', 'service', 'busway'): continue
    lanes = re.findall(r'<lane [^>]*shape="([^"]+)"', body)
    P = [tuple(map(float, p.split(','))) for p in lanes[len(lanes) // 2].split()]
    if any(abs(P[0][0] - x) < R + 300 and abs(P[0][1] - y) < R + 300 for _, x, y in C): E.append((e, ty, len(lanes), P))
del net
OUT = '/home/user/daejeon_project/sim_reports/교차로확인_그림/'
for i, (r, cx, cy) in enumerate(C, 1):
    fig, ax = plt.subplots(figsize=(10, 10))
    for e, ty, n, P in E:
        if not any(abs(x - cx) < R and abs(y - cy) < R for x, y in P): continue
        mo = cmp.get(e, {}).get('moct')
        col = '#d6336c' if ty.endswith('_link') else ('#1c7ed6' if mo and mo != n else '#495057')
        xs, ys = zip(*P); ax.plot(xs, ys, color=col, lw=0.8 + n * 1.1, alpha=.75, solid_capstyle='butt')
        if len(P) >= 2: ax.annotate('', xy=P[-1], xytext=P[-2], arrowprops=dict(arrowstyle='->', color=col, lw=1.3))
        if sum(math.dist(a, b) for a, b in zip(P, P[1:])) > 12:
            mx, my = P[len(P) // 2] if len(P) > 2 else ((P[0][0] + P[-1][0]) / 2, (P[0][1] + P[-1][1]) / 2)
            if abs(mx - cx) < R and abs(my - cy) < R: ax.text(mx, my, f"{n}" + (f"({mo})" if mo and mo != n else ''), fontsize=9, weight='bold', color=col, bbox=dict(boxstyle='round,pad=0.1', fc='white', ec='none', alpha=.7))
    ax.scatter([cx], [cy], marker='+', s=300, color='red', zorder=9)
    ax.set_xlim(cx - R, cx + R); ax.set_ylim(cy - R, cy + R); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"{i}. {r['name']}  ({r['la']:.5f}, {r['lo']:.5f})  위쪽 = 북, 빨간 + = 공식 교차로 위치\n숫자 = 시뮬레이션 한 방향 차로 수, (괄호) = 국가표준 값이 다를 때 · 파랑 = 표준과 다름 · 분홍 = 연결로", fontsize=11)
    plt.tight_layout(); plt.savefig(f"{OUT}{i:02d}_{r['name']}.png", dpi=90); plt.close()
o = [f'# 주요 교차로 차로 수 직접 확인 — 연구 지역 {len(sel)}곳', '',
     '교차로 이름과 위치는 대전시 도로 노드 마스터(2019-12-04)의 공식 교차로 노드를 따랐습니다. 차로 수는 작업 중인 시뮬레이션 네트워크 v42 값입니다.',
     '그림은 `교차로확인_그림` 폴더에 번호순으로 있습니다.', '',
     '## 부탁드리는 것',
     '- 건양대병원네거리 때처럼 지도에 **들어오는 방향마다 실제 한 방향 차로 수**(회전차로 포함)를 적어 주세요. 우회전 전용 연결로도 적어 주세요.',
     '- 그림의 **파랑**은 시뮬레이션과 국가표준이 다른 길입니다(괄호가 표준 값). 먼저 봐 주세요.',
     '- 그림에서 1차로로 나오는 길이 실제 큰길이면 꼭 알려 주세요(관저동로 같은 경우).', '',
     '| # | 교차로 | 좌표 | 지도 | 시뮬레이션 방향별 차로 수 (표준 값이 다르면 괄호) | 실제 |', '|---|---|---|---|---|---|']
for i, r in enumerate(sel, 1):
    parts = []
    for d in ('북', '북동', '동', '남동', '남', '남서', '서', '북서'):
        for name, n, mo, ty in r['app'].get(d, []):
            parts.append(f"{d} {name}{'(연결로)' if ty.endswith('_link') else ''} {n}" + (f"({mo})" if mo and mo != n else ''))
    o.append(f"| {i} | {r['name']} | {r['la']:.5f}, {r['lo']:.5f} | [카카오맵](https://map.kakao.com/link/map/{r['name']},{r['la']:.5f},{r['lo']:.5f}) | {'<br>'.join(parts)} |  |")
open('/home/user/daejeon_project/sim_reports/주요교차로_차로수_확인.md', 'w', encoding='utf-8').write('\n'.join(o) + '\n')
print(len(sel))
