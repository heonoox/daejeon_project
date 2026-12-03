# 정적 분석 2 C(82개 동 노약자 60분 안 일자리) 개선안 비교: 102·605 감차 폭과 지선 배차를 바꿔 다시 계산
#  버스 대수 = ceil(한 바퀴 시간 / 배차). 102·605 한 바퀴 = 편도 운행시간(runTimeMin) x 2(회차 대기 제외).
#  지선 한 바퀴 = 팀 시간표 편도 x 2 + 트램역 회차 6분(도착 3분 뒤 트램, 그 3분 뒤 돌아감).
# 사용: python3 static_alt.py -> sim_reports/static_alt.json
import math, json, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static_access.py')
code = open(SRC, encoding='utf-8').read()
exec(code[:code.index('# ---- A, B')])  # shortcut: static_access의 망·일자리·경로 정의만 재사용(본 계산 전까지)
import statistics
H = {}  # 시나리오 ②③에서 쓸 102·605 배차(분)
def bus_routes(case, hh):  # static_analysis.bus_routes와 같고, 감차 배차만 H에서 읽음
    out = []
    for rid, seq in seqs.items():
        r = RL.get(rid)
        if not r or not r.get('intervalMin'): continue
        hw = r['intervalMin']
        if case in (2, 3) and rid in H: hw = H[rid]
        ids = [s['stopId'] for s in seq if s['stopId'] in stops]
        tt = []
        for a, b in zip(ids, ids[1:]):
            w = SPD.get(rid, {}).get('segments', {}).get(f'{a}>{b}', {}).get('평일', {})
            v = statistics.mean([w[k] for k in w if k.startswith(hh) and w[k]] or [18.0])
            tt.append(dist(stops[a], stops[b]) * 1.2 / (max(v, 5) / 3.6))
        out.append((f'bus{rid}', [('B', s) for s in ids], tt, hw))
    return out
CYC = {HW102: 2 * RL[HW102]['runTimeMin'], HW605: 2 * RL[HW605]['runTimeMin']}   # 178, 156분
FCYC = {'내동': 2 * 22 + 6, '산성동': 2 * 43 + 6, '진잠동': 2 * 39 + 6}               # 팀 시간표 편도 22·43·39분
fleet = lambda c, h: math.ceil(c / h)
assert fleet(CYC[HW102], 8) == 23 and sum(fleet(FCYC[d], h) for d, h in (('내동', 16), ('산성동', 24), ('진잠동', 24))) == 12
ALTS = [  # 이름, 102 배차, 605 배차, 지선 배차(내동, 산성동, 진잠동)
    ('현재안', 12, 16, (16, 24, 24)),
    ('605 덜 감차(16→15분)', 12, 15, (16, 24, 24)),
    ('102 덜 감차(10분) + 지선 배차 조정', 10, 16, (24, 24, 32)),
    ('102 덜 감차(10분), 지선 그대로(버스 부족)', 10, 16, (16, 24, 24)),
]
base = json.load(open(R + '/sim_reports/static_access.json', encoding='utf-8'))['C_동별']
dongs = sorted(base)
EL = {d: base[d]['노인'] for d in dongs}; TE = sum(EL.values())
w1 = sum(base[d]['1|노약자'] * EL[d] for d in dongs if base[d]['1|노약자']) / TE
TERM = {d: FEED[d][0] for d in FEED}
out = {'meta': {'102 한바퀴(분)': CYC[HW102], '605 한바퀴(분)': CYC[HW605], '지선 한바퀴(분)': FCYC, '① 노인가중 평균': round(w1)}, '안': {}}
for name, h102, h605, fh in ALTS:
    H.clear(); H.update({HW102: h102, HW605: h605})
    for d, h in zip(('내동', '산성동', '진잠동'), fh): FEED[d] = (TERM[d], h)
    free = fleet(CYC[HW102], 8) - fleet(CYC[HW102], h102) + fleet(CYC[HW605], 11) - fleet(CYC[HW605], h605)
    need = sum(fleet(FCYC[d], h) for d, h in zip(('내동', '산성동', '진잠동'), fh))
    L3x = build2(3, '08', None); r3 = {}
    for od in dongs:
        O = cells2(od, 800); L3 = build2(3, '08', od) if od in FEED else L3x
        s = ws = 0
        for p, pop, el in O:
            if el <= 0: continue
            bs = dijkstra(L3, [(k, d * DET / WALK['노약자']) for k, d in near(p, ACCESS)], WALK['노약자'], 3, od, True)
            tt = reach(bs, WALK['노약자'], JOBN); s += el * sum(n for t, (_, n) in zip(tt, JOBC) if t <= 3600); ws += el
        r3[od] = round(s / ws) if ws else None
    ch = {d: r3[d] - base[d]['1|노약자'] for d in dongs if r3[d] is not None and base[d]['1|노약자']}
    w3 = sum(r3[d] * EL[d] for d in ch) / TE + sum(base[d]['1|노약자'] * EL[d] for d in dongs if d not in ch and base[d]['1|노약자']) / TE
    neg = sorted((v, d) for d, v in ch.items() if v < 0)
    out['안'][name] = {'102 배차': h102, '605 배차': h605, '지선 배차': dict(zip(('내동', '산성동', '진잠동'), fh)),
                      '확보 버스': free, '지선 필요 버스': need, '③ 노인가중 평균': round(w3), '변화율 %': round((w3 / w1 - 1) * 100, 3),
                      '늘어난 동': sum(v > 0 for v in ch.values()), '줄어든 동': len(neg),
                      '줄어든 폭 중앙값 %': round(statistics.median([v / base[d]['1|노약자'] * 100 for v, d in neg]), 2) if neg else 0,
                      '대상 3개 동 변화': {d: ch.get(d) for d in ('내동', '산성동', '진잠동')}, '가장 많이 준 5개 동': [(d, v) for v, d in neg[:5]], '동별 ③': r3}
    print(name, json.dumps({k: v for k, v in out['안'][name].items() if k != '동별 ③'}, ensure_ascii=False), flush=True)
json.dump(out, open(R + '/sim_reports/static_alt.json', 'w'), ensure_ascii=False, indent=1)
print('done')
