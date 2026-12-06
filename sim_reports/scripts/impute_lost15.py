# ② 15:00 재시작(제 실수로 SUMO가 메모리 부족으로 꺼짐)으로 빠진 승객을 채움
#  빠진 승객 = ②에서 15:00 전에 출발했는데 15:11(끊긴 실행이 끝난 시각)까지 도착 기록이 없고, 40분 대기로 뺀 승객도 아닌 사람(lost15.json)
#  채우는 값: ① 같은 사람의 기록(출발·걸린 시간·기다린 시간·탄 노선). 노약자 아닌 승객은 ①·② 경로가 같음.
#   노약자 중 ② 경로가 ①과 다른 사람(지선 등)은 ① 기록으로 채우고 표시(ln_same=0) → ② 효과를 작게 잡는 쪽(보수적)
#   추가 노약자(pv_)는 ①에 없으므로 ②에서 끝까지 간 같은 종류(석교/산성 × 트램/생활 × 가는/오는) 추가 노약자의 걸린 시간 중앙값
#   ①에서도 기록이 없거나 못 끝난 사람은 '못 끝남'으로 둠(①과 같은 처리)
# 사용: python3 impute_lost15.py <lost15.json> <① person_times.csv.gz> <② 승객 파일> <② person_times.csv.gz(합친 것)> <출력 csv.gz>
import sys, json, csv, gzip, re, statistics, collections
LOST, P1, PERS, P2, OUT = sys.argv[1:6]
lost = set(json.load(open(LOST)))
one = {r['id']: r for r in csv.DictReader(gzip.open(P1, 'rt'))}
plan = {}
for m in re.finditer(r'<person ([^>]*)>(.*?)</person>', open(PERS, encoding='utf-8').read(), re.S):
    i = re.search(r'id="([^"]+)"', m.group(1)).group(1)
    if i in lost: plan[i] = (float(re.search(r'depart="([\d.]+)"', m.group(1)).group(1)), 'elderly' in m.group(1), [x.split()[0] for x in re.findall(r'lines="([^"]+)"', m.group(2))])
two = [r for r in csv.DictReader(gzip.open(P2, 'rt')) if r['id'].startswith('pv_') and r['done'] == '1']
kind = lambda i: '_'.join(i.split('_')[1:3]) + ('_r' if i.endswith('r') else '')
pvmed = {k: statistics.median(float(r['duration']) for r in g) for k, g in
         ((k, [r for r in two if kind(r['id']) == k]) for k in {kind(r['id']) for r in two}) if g}
fo = gzip.open(OUT, 'wt', encoding='utf-8'); w = csv.writer(fo)
w.writerow(['id', 'elderly', 'depart', 'duration', 'wait', 'rides', 'lines', 'done', 'source', 'ln_same'])
st = collections.Counter()
for i in sorted(lost):
    dep, el, ln = plan[i]
    if i.startswith('pv_'):
        d = pvmed.get(kind(i))
        w.writerow([i, 1, dep, d if d else -1, '', len(ln), '|'.join(ln), int(bool(d)), '②추가노약자중앙값', '']); st['추가 노약자'] += 1; continue
    r = one.get(i)
    if not r or r['done'] != '1':
        w.writerow([i, int(el), dep, -1, -1, 0, '', 0, '①도못끝남', '']); st['①에서도 못 끝남·기록 없음'] += 1; continue
    same = int(r['lines'].split('|')[:len(ln)] == ln[:len(r['lines'].split('|'))] or r['lines'].replace('|', '') == '')
    w.writerow([i, int(el), dep, r['duration'], r['wait'], r['rides'], r['lines'], 1, '①같은사람', same]); st['① 같은 사람' + ('' if same else '(경로 다름)')] += 1
fo.close(); print(dict(st), '| 추가노약자 중앙값(분)', {k: round(v / 60, 1) for k, v in pvmed.items()})
