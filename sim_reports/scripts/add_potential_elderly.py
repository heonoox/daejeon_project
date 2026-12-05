# ② 가상 대전: 지선으로 새로 다닐 수 있게 되는 노약자 왕복 통행을 승객 파일(노약자 경로 선택 전)에 추가
#  인원 = 팀 정적 모형(지선_방향별_효과.json)의 노인 하루 승차 − ②에서 이미 지선을 타는 노약자 승차(교통카드 승객)
#   노인 트램 승차 = 2 × 트램역에 빨라지는 노인 × 0.1209(트램 이용 원단위, feeder_fixed.py RAIL)
#   노인 생활 승차 = 팀 생활_하루승차(생활노인 × 낮 버스 승차 원단위)
#  출발: 집(석교동·산성동 집계구, 팀 '정류장별 빨라지는 노인'이 많은 정류장 가까이, elderly.py pick_home과 같은 방식)
#  목적지: 트램 = ①에서 노약자가 트램에서 내린 역 분포, 생활 = 지선의 시장·복지관 정류장(팀 경유시설)
#  시각: ① 노약자 출발 시각 분포(06~16시), 돌아오는 길 = 트램 3시간·생활 1시간 30분 뒤(가정)
#  경로는 이 파일을 elderly_route_choice.py에 넣어 ② 시간표로 고름(집 출발은 1,000 m 안 정류장, 돌아올 때는 집 쪽 정류장까지)
# 사용: python3 add_potential_elderly.py <persons_weekday_day_v5.rou.xml> <②에서 지선 탄 노약자 승차 json> <① 승객 v5t> <출력>
import re, sys, json, math, random, collections
IN, USED, P1, OUT = sys.argv[1:5]
src = open(__file__.replace('add_potential_elderly.py', 'elderly.py'), encoding='utf-8').read()
src = src.replace("TARGET = ('내동', '산성동', '진잠동')", "TARGET = ('석교동', '산성동')")
G = {'__name__': 'elderly_lib'}
exec(src[:src.index('# 승객 파일 고치기')], G)   # 정류장 좌표, 동 경계, 보행 성분, 집 뽑기
XY, pick_home, near_edge, comp, stopedge, OX, OY = (G[k] for k in ('XY', 'pick_home', 'near_edge', 'comp', 'stopedge', 'OX', 'OY'))
rng = random.Random(2026)
RAIL = 0.2089622308768986 * 0.5785
TEAM = {  # 팀 최종(12/5, 방향별): 트램역에 빨라지는 노인, 생활 하루 승차, 정류장별 빨라지는 노인
    '석교': dict(dong='석교동', tram=4266, life=454, w={'석교동행정복지센터': 1151, '옥계교': 643, '호동': 634, '석교치안센터': 564, '옥계동': 552, '동명중학교': 451, '은혜아파트': 381},
               life_dst=['stop_8001792', 'stop_8001248']),   # 부사오거리(시장·복지관), 동명중학교(복지관)
    '산성': dict(dong='산성동', tram=3032, life=91, w={'산성동행정복지센터': 750, '산성네거리': 610, '산성시장': 513, '산성초등학교': 442, '머티네거리': 277, '보문산교통광장': 248, '사정동': 179, '산성어린이도서관': 104},
               life_dst=['stop_8001852', 'stop_8002434'])}   # 산성시장, 유천시장
used = json.load(open(USED, encoding='utf-8'))   # {'석교': 승차, '산성': 승차}
FJ = json.load(open('/home/user/daejeon_project/sim_reports/sumo_2/지선_SUMO_정류장.json', encoding='utf-8'))
name2stop = {}
for key, v in FJ.items():
    for d in v.values():
        for s in d: name2stop.setdefault((key[:2], s['이름']), s['SUMO_busStop'])
# ① 노약자: 트램에서 내린 역, 출발 시각(06~16시)
p1 = open(P1, encoding='utf-8').read()
tram_dst, hours = collections.Counter(), collections.Counter()
for a, b in re.findall(r'<person ([^>]*type="elderly"[^>]*)>(.*?)</person>', p1, re.S):
    h = int(float(re.search(r'depart="([\d.]+)"', a).group(1)) // 3600)
    if 6 <= h <= 16: hours[h] += 1
    for st, ln in re.findall(r'<ride busStop="([^"]+)" lines="([^"]+)"', b):
        if ln.startswith('rail_tram2'): tram_dst[st] += 1
del p1
def pick(c):
    r = rng.random() * sum(c.values())
    for k, w in c.items():
        r -= w
        if r <= 0: return k
    return k
rep, out = {}, []
for f, t in TEAM.items():
    tram_b, life_b = 2 * t['tram'] * RAIL, t['life']
    add = max(0, tram_b + life_b - used.get(f, 0))
    n_tram = round(add * tram_b / (tram_b + life_b) / 2); n_life = round(add * life_b / (tram_b + life_b) / 2)   # 왕복 = 사람 1명당 승차 2회
    W = {name2stop[(f, n)]: w for n, w in t['w'].items() if (f, n) in name2stop and name2stop[(f, n)] in XY}
    made = collections.Counter()
    for kind, n in (('tram', n_tram), ('life', n_life)):
        for i in range(n):
            s0 = pick(W); sx, sy = XY[s0]
            hx, hy = pick_home(t['dong'], sx, sy); hx -= OX; hy -= OY
            e = near_edge(hx, hy, comp(stopedge[s0])) if s0 in stopedge else None
            if not e: made['집 도로 못 찾음'] += 1; continue
            dst = pick(tram_dst) if kind == 'tram' else rng.choice(t['life_dst'])
            dep = pick(hours) * 3600 + rng.randrange(3600)
            back = dep + (3 * 3600 if kind == 'tram' else 5400) + rng.randrange(1800)
            pid = 'pv_%s_%s_%d' % ({'석교': 'sg', '산성': 'ss'}[f], kind, i)
            out.append((dep, f'    <person type="elderly" id="{pid}" depart="{dep}">\n        <walk from="{e}" busStop="{dst}"/>\n    </person>'))
            out.append((back, f'    <person type="elderly" id="{pid}r" depart="{back}">\n        <stop busStop="{dst}" duration="0"/>\n        <walk busStop="{s0}"/>\n    </person>'))
            made[kind] += 1
    rep[f] = dict(팀_노인_트램승차=round(tram_b), 팀_노인_생활승차=life_b, 이미_지선_탄_노약자승차=used.get(f, 0), 추가_승차=round(add),
                  추가_사람_트램왕복=made['tram'], 추가_사람_생활왕복=made['life'], 못만듦=made['집 도로 못 찾음'])
txt = open(IN, encoding='utf-8').read()
i = txt.rindex('</routes>')
open(OUT, 'w', encoding='utf-8').write(txt[:i] + '\n'.join(s for _, s in sorted(out)) + '\n' + txt[i:])
json.dump(rep, open(OUT + '.report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(rep, ensure_ascii=False, indent=1), '| 추가 통행', len(out))
