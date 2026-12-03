# 승용차 수요를 시간대별 목표 대수에 맞춤 (출발·도착 위치와 경로는 기존 46만 대 파일에서 같은 시간대 차를 복제·추출)
# 목표: 팀 공통 수치 '대전_시간대별_차량통행' 낮은 값(05~23시, 합계 69만 2,125대). 표에 없는 00~04시는 기존 대수 유지.
# 사용: python3 scale_cars_hourly.py <입력 cars.rou.xml.gz> <출력 cars.rou.xml.gz>
import sys, gzip, re, random, collections
random.seed(42)
TARGET = {5: 4153, 6: 20764, 7: 51909, 8: 57446, 9: 42220, 10: 35298, 11: 37375, 12: 42912, 13: 41528, 14: 42220,
          15: 51909, 16: 56754, 17: 55370, 18: 53986, 19: 30454, 20: 24917, 21: 23532, 22: 17303, 23: 2076}
assert sum(TARGET.values()) == 692126   # 표의 시간대별 합(합계 칸 692,125와 반올림 1대 차이)
src, out = sys.argv[1:3]
txt = gzip.open(src, 'rt', encoding='utf-8').read()
head = txt[:txt.find('<vehicle ')]
blocks = re.findall(r'<vehicle .*?</vehicle>', txt, re.S); del txt
byh = collections.defaultdict(list)
for b in blocks: byh[int(float(re.search(r'depart="([\d.]+)"', b).group(1)) // 3600)].append(b)
res, rep = [], {}
for h, bs in sorted(byh.items()):
    t = TARGET.get(h, len(bs))
    if t <= len(bs): pick = [(b, None) for b in random.sample(bs, t)]
    else: pick = [(b, None) for b in bs] + [(random.choice(bs), k) for k in range(t - len(bs))]
    for b, k in pick:
        d = float(re.search(r'depart="([\d.]+)"', b).group(1))
        if k is not None:   # 복제: 새 id, 같은 시간대 안에서 출발 시각을 새로 뽑음
            d = h * 3600 + random.uniform(0, 3600)
            b = re.sub(r'id="([^"]+)"', lambda m: f'id="{m.group(1)}_d{k}"', b, count=1)
            b = re.sub(r'depart="[\d.]+"', f'depart="{d:.2f}"', b, count=1)
        res.append((d, b))
    rep[h] = (len(bs), t)
res.sort(key=lambda x: x[0])
with gzip.open(out, 'wt', encoding='utf-8') as f:
    f.write(head); f.writelines('    ' + b + '\n' for _, b in res); f.write('</routes>\n')
ids = [re.search(r'id="([^"]+)"', b).group(1) for _, b in res]
assert len(ids) == len(set(ids))   # id 중복 없음
for h, (a, b) in rep.items(): print(f'{h:02d}시 {a} -> {b}')
print('합계', len(res))
