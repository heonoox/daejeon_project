# 정적 분석 2 C-3: 82개 동 형평성을 병원급 이상·복지관·전통시장 기준으로 (① 현재 vs ③ 지선+트램 시간 맞춤, 출근 08시 시간표)
#  동마다 800 m 칸에서 노약자(0.9 m/s)가 가장 가까운 시설까지 가는 시간(대중교통+걷기, 분), 칸의 노인 인구로 가중
# 사용: python3 static_equity_fac.py -> sim_reports/static_equity_fac.json
import json, os, statistics
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static_access.py')
code = open(SRC, encoding='utf-8').read()
exec(code[:code.index('# ---- A, B')])  # shortcut: static_access의 망·시설·경로 정의만 재사용(본 계산 전까지)
wv = WALK['노약자']
dongs = sorted({d for d, *_ in oa if d})
L1 = build2(1, '08', None); L3x = build2(3, '08', None)
C = {}
for od in dongs:
    O = cells2(od, 800); L3 = build2(3, '08', od) if od in FEED else L3x
    r = {}
    for case, L in ((1, L1), (3, L3)):
        acc = {k: 0.0 for k in FAC}; ws = 0
        for p, pop, el in O:
            if el <= 0: continue
            bs = dijkstra(L, [(k, d * DET / wv) for k, d in near(p, ACCESS)], wv, case, od, True)
            for k in FAC: acc[k] += el * min(min(reach(bs, wv, FACN[k])), 9e3) / 60
            ws += el
        for k in FAC: r[f'{case}|{k}'] = round(acc[k] / ws, 2) if ws else None
    el = sum(e for d, _, p, e, _ in oa if d == od); pop = sum(p for d, _, p, e, _ in oa if d == od)
    C[od] = dict(r, 노인=el, 노인비율=round(el / pop * 100, 1) if pop else None)
    print(od, {k: (r[f'1|{k}'], r[f'3|{k}']) for k in FAC}, flush=True)
TE = sum(C[d]['노인'] for d in dongs if C[d]['1|병원급 이상'] is not None)
summ = {}
for k in FAC:
    ok = [d for d in dongs if C[d][f'1|{k}'] is not None]
    ch = {d: C[d][f'3|{k}'] - C[d][f'1|{k}'] for d in ok}
    w1 = sum(C[d][f'1|{k}'] * C[d]['노인'] for d in ok) / TE; w3 = sum(C[d][f'3|{k}'] * C[d]['노인'] for d in ok) / TE
    q = sorted(ok, key=lambda d: C[d]['노인비율'] or 0); n4 = len(q) // 4
    summ[k] = {'① 노인가중 평균(분)': round(w1, 2), '③ 노인가중 평균(분)': round(w3, 2), '변화(분)': round(w3 - w1, 2),
               '빨라진 동': sum(v < -0.05 for v in ch.values()), '느려진 동': sum(v > 0.05 for v in ch.values()), '그대로(±3초)': sum(abs(v) <= 0.05 for v in ch.values()),
               '가장 빨라진 5개 동': sorted(((d, round(v, 2)) for d, v in ch.items()), key=lambda x: x[1])[:5],
               '가장 느려진 5개 동': sorted(((d, round(v, 2)) for d, v in ch.items()), key=lambda x: -x[1])[:5],
               '노인비율 상위 25% 동 ①(분)': round(statistics.mean(C[d][f'1|{k}'] for d in q[-n4:]), 1), '노인비율 하위 25% 동 ①(분)': round(statistics.mean(C[d][f'1|{k}'] for d in q[:n4]), 1),
               '노인비율 상위 25% 동 변화(분)': round(statistics.mean(ch[d] for d in q[-n4:]), 2), '노인비율 하위 25% 동 변화(분)': round(statistics.mean(ch[d] for d in q[:n4]), 2)}
    print(k, json.dumps(summ[k], ensure_ascii=False), flush=True)
json.dump({'요약': summ, '동별': C}, open(R + '/sim_reports/static_equity_fac.json', 'w'), ensure_ascii=False, indent=1)
print('done')
