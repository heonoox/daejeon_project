# 이어 돌릴 시각(T0)에 실행 안에 있던(출발했고 아직 도착·제외 안 된) 승객 명단과, 재주입 계산용 표(① 걸린 시간·경로 같음 여부)
# 사용: python3 lost_at.py T0 시작시각 <승객 파일들(쉼표)> <그 실행 tripinfo.xml.gz> <그 실행 person_removed.csv> <① person_times.csv.gz> <출력 명단 json> <출력 표 csv.gz>
import sys, re, gzip, csv, json
T0, BEG = float(sys.argv[1]), float(sys.argv[2]); PERS, TRIP, REM, P1, OUTL, OUTI = sys.argv[3:9]
base = lambda i: i.split('~')[0]
plan = {}
for f in PERS.split(','):
    for m in re.finditer(r'<person ([^>]*)>(.*?)</person>', (gzip.open if f.endswith('.gz') else open)(f, 'rt', encoding='utf-8').read(), re.S):
        a = m.group(1); i = re.search(r'id="([^"]+)"', a).group(1); d = float(re.search(r'depart="([\d.]+)"', a).group(1))
        if BEG <= d < T0: plan[i] = [x.split()[0] for x in re.findall(r'lines="([^"]+)"', m.group(2))]
arr = set()
try:
    for l in gzip.open(TRIP, 'rt', encoding='utf-8'):
        if '<personinfo ' in l:
            g = dict(re.findall(r'(\w+)="([^"]*)"', l)); du = float(g['duration'])
            if du >= 0 and float(g['depart']) + du < T0: arr.add(g['id'])
except EOFError: pass
rem = {r[1] for r in list(csv.reader(open(REM)))[1:] if r and float(r[0]) < T0}
lost = sorted(i for i in plan if i not in arr and i not in rem)
one = {r['id']: r for r in csv.DictReader(gzip.open(P1, 'rt'))}
fo = gzip.open(OUTI, 'wt', encoding='utf-8'); w = csv.writer(fo); w.writerow(['id', 'duration', 'ln_same'])
for i in lost:
    r = one.get(base(i)); ln = plan[i]
    if not r or r['done'] != '1': w.writerow([i, -1, 0]); continue
    l1 = [x for x in r['lines'].split('|') if x]
    same = int(l1[-len(ln):] == ln if ln and '~' in i else l1 == ln)
    dur = float(r['duration']) if '~' not in i else float(r['depart']) + float(r['duration']) - BEG
    w.writerow([i, max(dur, 300), same])
fo.close(); json.dump(lost, open(OUTL, 'w'))
print('실행 안 승객(출발 %d~%d)' % (BEG, T0), len(plan), '도착', len(arr & set(plan)), '제외', len(rem & set(plan)), '→ 남은 승객', len(lost))
