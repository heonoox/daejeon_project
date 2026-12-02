# 24시간 보정(④ 방식): 시간대마다 목표대수의 40%는 시내 통행(KTDB) 무작위 고정, 나머지는 시내+긴 통과 후보에서 남은 실측에 맞춰 최적화
# 입력: calib/cand24.rou.xml.gz(K=시내, L=긴 통과), calib/counts24_hHH.xml, calib/targets_24h.json  출력: calib/c24_hHH.rou.xml, calib/c24_summary.json
import re, sys, gzip, json, math, random, subprocess, os, collections
C24 = os.path.dirname(os.path.abspath(__file__)) + '/calib'
RS = '/usr/local/lib/python3.13/dist-packages/sumo/tools/routeSampler.py'
T = {int(k): v for k, v in json.load(open(C24 + '/targets_24h.json')).items()}
hours = [int(x) for x in sys.argv[1:]] or list(range(24))
# 시간대별 후보 파일로 나누기(한 번만)
if not os.path.exists(f'{C24}/cand_h23.rou.xml'):
    out = {h: open(f'{C24}/cand_h{h:02d}.rou.xml', 'w') for h in range(24)}
    for f in out.values(): f.write('<routes>\n    <vType id="car" vClass="passenger"/>\n')
    buf = []
    for line in gzip.open(C24 + '/cand24.rou.xml.gz', 'rt'):
        if '<vehicle ' in line: buf = [line]; h = int(float(re.search(r'depart="([\d.]+)"', line).group(1)) // 3600)
        elif buf: buf.append(line)
        if '</vehicle>' in line and buf: out[min(h, 23)].write(''.join(buf)); buf = []
    for f in out.values(): f.write('</routes>\n'); f.close()
summ = json.load(open(C24 + '/c24_summary.json')) if os.path.exists(C24 + '/c24_summary.json') else {}
for h in hours:
    rng = random.Random(100 + h); b = h * 3600; tgt = T[h]
    txt = open(f'{C24}/cand_h{h:02d}.rou.xml').read()
    veh = re.findall(r'(<vehicle id="([KL])[^"]*".*?</vehicle>)', txt, re.S)
    loc = [v for v, k in veh if k == 'K']
    LR = {re.search(r'edges="([^"]+)"', v).group(1) for v, k in veh if k == 'L'}
    fix = rng.sample(loc, min(len(loc), int(tgt * 0.4)))
    C = {e: float(c) for e, c in re.findall(r'<edge id="([^"]+)" count="([\d.]+)"', open(f'{C24}/counts24_h{h:02d}.xml').read())}
    used = collections.Counter(e for v in fix for e in re.search(r'edges="([^"]+)"', v).group(1).split() if e in C)
    with open(f'{C24}/res24_h{h:02d}.xml', 'w') as f:
        f.write(f'<data>\n    <interval id="h{h:02d}" begin="{b}" end="{b+3600}">\n')
        for e, c in C.items(): f.write(f'        <edge id="{e}" count="{max(0, c - used[e]):.0f}"/>\n')
        f.write('    </interval>\n</data>\n')
    subprocess.run(['python3', RS, '-r', f'{C24}/cand_h{h:02d}.rou.xml', '-d', f'{C24}/res24_h{h:02d}.xml', '--edgedata-attribute', 'count',
                    '--prefix', f'h{h:02d}_', '-b', str(b), '-e', str(b + 3600), '--total-count', str(tgt - len(fix)), '--optimize', 'full',
                    '--attributes', 'type="car" departLane="best" departSpeed="max"', '-o', f'{C24}/opt24_h{h:02d}.rou.xml', '-v'],
                   stdout=open(f'{C24}/c24_h{h:02d}.log', 'w'), stderr=subprocess.STDOUT)
    opt = re.findall(r'<vehicle .*?</vehicle>', open(f'{C24}/opt24_h{h:02d}.rou.xml').read(), re.S)
    fixv = [re.sub(r'<vehicle id="[^"]+"', f'<vehicle id="h{h:02d}f_{i}"', v).replace('type="car"', 'type="car" departLane="best" departSpeed="max"', 1) for i, v in enumerate(fix)]
    allv = sorted(fixv + opt, key=lambda v: float(re.search(r'depart="([\d.]+)"', v).group(1)))
    open(f'{C24}/c24_h{h:02d}.rou.xml', 'w').write('<routes>\n    <vType id="car" vClass="passenger"/>\n    ' + '\n    '.join(allv) + '\n</routes>\n')
    R = [re.search(r'edges="([^"]+)"', v).group(1).split() for v in allv]
    sim = collections.Counter(e for r in R for e in r if e in C)
    g = [math.sqrt(2 * (sim[e] - c) ** 2 / (sim[e] + c)) if sim[e] + c else 0 for e, c in C.items()]
    o = collections.Counter(r[0] for r in R)
    summ[str(h)] = dict(n=len(allv), target=tgt, geh5=round(sum(x < 5 for x in g) / len(g) * 100, 1), filled=round(sum(sim.values()) / sum(C.values()) * 100, 1),
                        long=round(sum(1 for r in R if ' '.join(r) in LR) / len(R) * 100, 1), maxorig=o.most_common(1)[0][1], n_counts=len(C))
    json.dump(summ, open(C24 + '/c24_summary.json', 'w'), ensure_ascii=False)
    for p in (f'res24_h{h:02d}.xml', f'opt24_h{h:02d}.rou.xml'): os.remove(f'{C24}/{p}')
    print(h, summ[str(h)], flush=True)
