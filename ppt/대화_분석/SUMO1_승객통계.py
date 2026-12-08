# SUMO ① 승객별 기다림 · 통행 시간 요약 (sim_reports/sumo1_pc9_1206/person_times.csv.gz)
# 실행: python3 ppt/대화_분석/SUMO1_승객통계.py
import csv, gzip, statistics as st, collections
R = list(csv.DictReader(gzip.open('sim_reports/sumo1_pc9_1206/person_times.csv.gz', 'rt')))
for lab, f in [("전체", lambda r: True), ("노약자", lambda r: r['elderly'] == '1'), ("일반", lambda r: r['elderly'] == '0')]:
    x = [r for r in R if f(r) and r['done'] == '1']
    w = [float(r['wait']) / 60 for r in x]; d = [float(r['duration']) / 60 for r in x]; rides = [int(r['rides']) for r in x]
    print(lab, len([r for r in R if f(r)]), '끝까지', len(x), '기다림 중앙', round(st.median(w), 1), '평균', round(st.mean(w), 1), '20분+%', round(100 * sum(v > 20 for v in w) / len(w), 1),
          '통행 중앙', round(st.median(d), 1), '평균', round(st.mean(d), 1), '환승%', round(100 * sum(v >= 2 for v in rides) / len(rides), 1))
H = collections.defaultdict(list)
for r in R:
    if r['elderly'] == '1' and r['done'] == '1': H[int(float(r['depart']) // 3600)].append(float(r['wait']) / 60)
print('노약자 기다림 중앙값(출발 시각별)', {h: round(st.median(v), 1) for h, v in sorted(H.items()) if 6 <= h <= 23})
