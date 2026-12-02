# 경로 반복계산 회차별 결과를 모아 3단계 보고서(HTML)로 만듦. 끝난 회차는 stats.json에 캐시하고 tripinfo는 지움(디스크 절약)
import re, os, json, glob, math, statistics, collections, html
import xml.etree.ElementTree as ET
D = os.path.dirname(os.path.abspath(__file__))
SB = os.path.dirname(os.path.dirname(D))
OUT = '/home/user/daejeon_project/sim_reports/step3_report.html'
TRAF = '/home/user/daejeon_project/public/data/traffic/'
ST = os.path.join(D, 'stats.json')
stats = json.load(open(ST)) if os.path.exists(ST) else {}

# 교차로: 각 교차로에 속한 접점들로 "들어오는" 도로만 셈(같은 교차로 안 내부 도로는 제외) -> 교차로 통과대수, 교차로끼리 합산 안 함
j2no = json.load(open(os.path.join(D, '..', 'intersection_edges.json')))['junction_to_no']
NOJ = collections.defaultdict(set)
for j, nos in j2no.items():
    for n in nos: NOJ[n].add(j)
net = open(os.path.join(SB, 'osm_lean_v39.net.xml')).read()
INC = collections.defaultdict(set)
for m in re.finditer(r'<edge id="([^":][^"]*)" from="([^"]+)" to="([^"]+)"', net):
    e, f, t = m.groups()
    for n in j2no.get(t, []):
        if f not in NOJ[n]: INC[n].add(e)
del net
F = json.load(open(TRAF + 'intersection_traffic_volume.geojson'))['features']
OBS = {}  # (no, 시) -> 실측 승용차 추정 = 그 시간 전체대수 × 첨두 승용차 비율
NAME = {}
for f in F:
    p = f['properties']; NAME[p['no']] = p['name']
    pk = p.get('amPeak') or {}
    tot = pk.get('total')  # amPeak에는 차종별 + total + heavyRatioPct가 같이 있음
    share = pk.get('car', 0) / tot if tot else None
    for h in ('07', '08'):
        v = (p.get('hourlyVolume') or {}).get(h)
        if v and share: OBS[(p['no'], int(h))] = v * share
# VDS 평일 시간대별 평균속도(133구간 단순평균)
V = json.load(open(TRAF + 'vds_hourly_volume.geojson'))['features']
VDS = {h: statistics.mean(f['properties']['weekday'][f'{h:02d}']['spd'] for f in V if f['properties']['weekday'].get(f'{h:02d}', {}).get('spd')) for h in (6, 7, 8)}

VE = json.load(open(os.path.join(D, '..', 'vds_edges.json')))
CARSH = statistics.mean(f['properties']['amPeak']['car'] / f['properties']['amPeak']['total'] for f in F if (f['properties'].get('amPeak') or {}).get('total'))
VOL = {f['properties']['sectionId']: {int(h): d['vol'] * CARSH for h, d in f['properties']['weekday'].items() if d.get('vol')} for f in V}

def geh(m, c): return math.sqrt(2 * (m - c) ** 2 / (m + c)) if m + c else 0

def items(files):
    # 구간 파일 여러 개를 이어 읽음. 강제종료로 끝이 잘린 파일은 읽을 수 있는 데까지만
    for f in files.split(','):
        try:
            yield from ET.iterparse(f)
        except ET.ParseError:
            pass

def parse(logf, tp, sumf, dump):
    # 각 인자는 쉼표로 여러 구간 파일을 받음(상태저장 후 이어 돌린 경우)
    log = '\n'.join(open(f, errors='ignore').read() for f in logf.split(','))
    s = {}
    s['teleports'] = len(set(re.findall(r"Teleporting vehicle '([^']+)'.*?time=([\d.]+)", log))); s['teleport_detail'] = ''
    # 승용차 출발시각대별 평균 통행속도 = 거리합/시간합
    agg = collections.defaultdict(lambda: [0.0, 0.0, 0]); arrived = 0
    seen = set()  # 구간이 겹치면 같은 차가 두 번 나옴 -> 처음 것만
    for _, el in items(tp):
        if el.tag == 'tripinfo':
            if el.get('vType') == 'car' and el.get('id') not in seen:
                seen.add(el.get('id'))
                h = int(float(el.get('depart')) // 3600)
                a = agg[h]; a[0] += float(el.get('routeLength')); a[1] += float(el.get('duration')); a[2] += 1
                arrived += 1
            el.clear()
    s['speed'] = {h: round(a[0] / a[1] * 3.6, 1) for h, a in agg.items() if a[1]}
    s['trips'] = {h: a[2] for h, a in agg.items()}
    s['arrived'] = arrived
    # 도로 위 최대 차량 수
    mx = (0, 0)
    for _, el in items(sumf):
        if el.tag == 'step':
            r = int(el.get('running')); mx = max(mx, (r, float(el.get('time')))); el.clear()
    s['max_running'] = mx
    # 교차로 시간대별 통과대수
    cnt = collections.Counter(); ecnt = collections.Counter()
    E2N = collections.defaultdict(list)
    for n, es in INC.items():
        for e in es: E2N[e].append(n)
    for _, el in items(dump):
        if el.tag == 'interval':
            h = int(float(el.get('begin')) // 3600)
            for ed in el:
                v = float(ed.get('entered', 0)); ecnt[(ed.get('id'), h)] += v
                for n in E2N.get(ed.get('id'), ()): cnt[(n, h)] += v
            el.clear()
    hrs = {h for (n, h), v in cnt.items() if v > 0}  # 시뮬이 돈 시간대만 비교
    rows = [(n, h, round(cnt[(n, h)]), round(o)) for (n, h), o in OBS.items() if h in hrs]
    s['int'] = rows
    g = [geh(r[2], r[3]) for r in rows]
    s['geh5'] = round(sum(x < 5 for x in g) / len(g) * 100, 1) if g else None
    s['geh10'] = round(sum(x < 10 for x in g) / len(g) * 100, 1) if g else None
    s['iratio'] = round(sum(r[2] for r in rows) / sum(r[3] for r in rows), 2) if rows else None
    vr = [(ecnt[(m['edge'], h)], VOL[sid][h]) for sid, m in VE.items() for h in (6, 7, 8) if h in hrs and (m['edge'], h) in ecnt and VOL[sid].get(h)]
    if vr:
        g = [geh(a, b) for a, b in vr]
        s['vgeh5'] = round(sum(x < 5 for x in g) / len(g) * 100, 1); s['vratio'] = round(sum(a for a, b in vr) / sum(b for a, b in vr), 2)
    return s

# 사용법: report.py [이름 로그 tripinfo summary edgedata 설명]  (인자 없으면 HTML만 다시 만듦)
import sys
if len(sys.argv) >= 6:
    name, logf, tp, sumf, dump = sys.argv[1:6]
    s = parse(logf, tp, sumf, dump); s['note'] = sys.argv[6] if len(sys.argv) > 6 else ''
    s['order'] = len(stats); stats[name] = s
    json.dump(stats, open(ST, 'w'), ensure_ascii=False)

# ---- HTML ----
steps = sorted(stats, key=lambda k: stats[k].get('order', 0))
def tr(cells, th=False):
    t = 'th' if th else 'td'
    return '<tr>' + ''.join(f'<{t}>{c}</{t}>' for c in cells) + '</tr>'
rows = [tr(['실행', '방법', '막혀서 건너뛴 차(teleport)', '도로 위 최대 차량', '06시 속도', '07시 속도', '08시 속도', '교차로 GEH&lt;5', '교차로 시뮬/실측', 'VDS GEH&lt;5', 'VDS 시뮬/실측'], True)]
for k in steps:
    s = stats[k]; sp = {int(h): v for h, v in s['speed'].items()}
    mr = s['max_running']
    rows.append(tr([html.escape(k), html.escape(s.get('note', '')), f"{s['teleports']:,}", f"{mr[0]:,} ({int(mr[1]//3600):02d}:{int(mr[1]%3600//60):02d})",
                    *(f"{sp.get(h, '-')} km/h" for h in (6, 7, 8)), f"{s['geh5']}%", s.get('iratio', '-'), f"{s['vgeh5']}%" if s.get('vgeh5') is not None else '-', s.get('vratio', '-')]))
rows.append(tr(['실측', 'VDS 평균', '-', '-', *(f"{VDS[h]:.1f} km/h" for h in (6, 7, 8)), '목표 85% 이상', '1.0', '목표 85% 이상', '1.0']))
last = stats[steps[-1]] if steps else None
irows = []
if last:
    irows.append(tr(['교차로', '시', '시뮬 승용차', '실측 승용차(추정)', '비율', 'GEH'], True))
    for n, h, m, o in sorted(last['int'], key=lambda r: -geh(r[2], r[3]))[:30]:
        irows.append(tr([html.escape(NAME.get(n, str(n))), f'{h:02d}', f'{m:,}', f'{o:,}', f'{m/o:.2f}' if o else '-', f'{geh(m, o):.1f}']))
running = os.popen("pgrep -f 'bin/sumo'").read().strip()
tail = open(os.path.join(D, 'run.log'), errors='ignore').read().strip().splitlines()[-1:] if os.path.exists(os.path.join(D, 'run.log')) else ['']
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w').write(f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>3단계 승용차 결과</title><style>
:root{{--bg:#fff;--fg:#1a1a1a;--mut:#666;--line:#ddd;--head:#f3f4f6}}
@media (prefers-color-scheme:dark){{:root{{--bg:#16181c;--fg:#e8e8e8;--mut:#9aa;--line:#333;--head:#22252b}}}}
body{{background:var(--bg);color:var(--fg);font-family:system-ui,'Malgun Gothic',sans-serif;margin:0;padding:16px;line-height:1.5}}
.wrap{{max-width:960px;margin:auto}} table{{border-collapse:collapse;width:100%;font-size:14px;margin:8px 0 20px}}
th,td{{border:1px solid var(--line);padding:6px 8px;text-align:right}} th{{background:var(--head)}} td:first-child,th:first-child{{text-align:left}}
.scroll{{overflow-x:auto}} p.m{{color:var(--mut);font-size:13px}}</style></head><body><div class="wrap">
<h1>3단계 승용차 시뮬레이션 결과</h1>
<p>상태: <b>{'계산 중' if running else '정지'}</b> · 끝난 실행 {len(steps)} · 최근 로그: </p>
<p class="m">대상 05~09시(승용차 06~09시 출발 {sum(stats[steps[-1]]['trips'].values()) if steps else 0:,}대 도착). 메조 시뮬레이션이라 경로를 정하는 용도이며, 혼잡도 최종값은 마지막에 마이크로로 다시 뽑습니다.</p>
<h2>회차별 요약</h2><div class="scroll"><table>{''.join(rows)}</table></div>
<p class="m">속도 = 그 시간에 출발한 승용차의 총거리÷총시간. 실측은 VDS 133구간 평일 평균(간선도로 위주라 시뮬 전체평균과 정확히 같은 대상은 아님).
교차로 실측 승용차 = 그 시간 전체 통과대수 × 첨두시 승용차 비율. 교차로마다 시간대별로 따로 비교하며 서로 합치지 않습니다. GEH&lt;5 비율이 85% 넘으면 보통 "잘 맞는다"고 봅니다.</p>
<h2>최근 회차에서 가장 안 맞는 교차로 30곳</h2><div class="scroll"><table>{''.join(irows)}</table></div>
</div></body></html>''')
print('report:', OUT, 'steps:', steps)
