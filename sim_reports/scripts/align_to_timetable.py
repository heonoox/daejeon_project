# 승객 출발시각을 시간표에 맞춤: 교통카드는 "몇 시대에 탔다"만 있어 출발을 그 시간 안에서 무작위로 뽑았는데,
# 그 정류장에 그 노선 차가 30분 넘게 안 오는 시각(첫차 전·막차 후·배차 긴 노선)에 뽑힌 승객은
# 가장 가까운 차 도착 0~10분 전으로 옮김(사람 수·경로는 그대로). 사용: align_to_timetable.py in.rou.xml stop_times.json out.rou.xml
import re, json, bisect, random, sys
src, tj, dst = sys.argv[1:4]
T = json.load(open(tj)); rng = random.Random(20261204)
txt = open(src, encoding='utf-8').read()
head = txt[:txt.index('<person')]; tail = txt[txt.rindex('</person>') + len('</person>'):]
P = []; moved = 0
def board(body):  # 첫 탑승 정류장, 노선 (탑승 전에 걷기가 있으면 None: 걷는 시간 몰라 판정 제외)
    pre, _, rest = body.partition('<ride')
    if '<walk' in pre or not rest: return None, None
    bs = re.findall(r'busStop="([^"]+)"', pre)
    return (bs[-1] if bs else None), re.search(r'lines="([^"]+)"', rest).group(1).split()
for m in re.finditer(r'[ \t]*<person [^>]*>.*?</person>', txt, re.S):
    s = m.group(0); d = float(re.search(r'depart="([\d.]+)"', s).group(1))
    bs, lines = board(s)
    arr = sorted(t for L in (lines or []) for t in T.get(f'{bs}|{L}', [])) if bs else []
    if arr:
        i = bisect.bisect_left(arr, d)
        if i == len(arr) or arr[i] - d > 1800:
            a = min(arr, key=lambda x: abs(x - d)); d = max(0, a - rng.uniform(0, 600)); moved += 1
            s = re.sub(r'depart="[\d.]+"', f'depart="{d:.0f}"', s, count=1)
            j = bisect.bisect_left(arr, d); assert j < len(arr) and arr[j] - d <= 1800
    P.append((d, s))
P.sort(key=lambda z: z[0])
open(dst, 'w', encoding='utf-8').write(head + '\n'.join(s.strip('\n') if not s.startswith(' ') else s for _, s in P) + tail)
print('승객', len(P), '시간표에 맞춰 옮김', moved)
