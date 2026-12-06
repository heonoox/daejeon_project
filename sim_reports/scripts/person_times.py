# 승객별 통행 기록(tripinfo personinfo)을 표로: 이어 돌린 조각은 도착 시각으로 나눠 겹침 없앰(merge_runs.py와 같은 규칙)
#  열: id, 노약자, 출발, 걸린 시간(초), 기다린 시간(초), 탄 횟수, 탄 노선(| 구분), 끝남(1)/못 끝남(0)
# 사용: python3 person_times.py 출력.csv.gz tripinfo조각:시작:끝 [...]   (마지막 조각은 못 끝난 승객도 포함)
import sys, re, gzip, csv
OUT = sys.argv[1]; parts = [(p.rsplit(':', 2)[0], float(p.rsplit(':', 2)[1]), float(p.rsplit(':', 2)[2])) for p in sys.argv[2:]]
fo = gzip.open(OUT, 'wt', encoding='utf-8'); w = csv.writer(fo); w.writerow(['id', 'elderly', 'depart', 'duration', 'wait', 'rides', 'lines', 'done'])
n = 0
for k, (f, a, b) in enumerate(parts):
    last = k == len(parts) - 1; cur = None
    try:
        for line in (gzip.open if f.endswith('.gz') else open)(f, 'rt', encoding='utf-8'):
            if '<personinfo ' in line:
                g = dict(re.findall(r'(\w+)="([^"]*)"', line)); cur = [g, [], 0.0]
            elif cur and '<ride ' in line:
                r = dict(re.findall(r'(\w+)="([^"]*)"', line)); cur[1].append(r.get('vehicle', '').rsplit('.', 1)[0]); cur[2] = float(r.get('arrival', -1))
            elif cur and '</personinfo>' in line:
                g, lines, _ = cur; cur = None
                dep, dur = float(g['depart']), float(g['duration']); arr = dep + dur
                done = 0 if dur < 0 or g.get('arrival') == '-1' else 1
                if not ((a <= arr < b) or (last and arr >= a) or (last and not done)): continue
                w.writerow([g['id'], int(g.get('type') == 'elderly'), dep, dur, g.get('waitingTime', 0), len(lines), '|'.join(lines), done]); n += 1
    except EOFError:
        print('조각 끝이 잘림(멈춘 실행):', f)
fo.close(); print('승객', n)
