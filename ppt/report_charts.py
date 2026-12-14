# 보고서용 분석 그래프 (PPT 그림 대신 결과 값으로 직접 그림) → ppt/보고서_img/fig_*.png
# 값은 계산 결과 파일과 결과 문서(ppt/동적분석_1안_결과.md, ppt/동적분석_2안_합본.md 등)에서 옮김.
import json, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
fm.fontManager.addfont('/root/.fonts/Pretendard-Regular.otf'); plt.rcParams['font.family'] = 'Pretendard'
C1, C2, G = '#1F6F8B', '#E8422E', '#9AA5B1'
O = 'ppt/보고서_img/'
def save(f, n): f.tight_layout(); f.savefig(O + n, dpi=180); plt.close(f)
def clean(a):
    for s in ('top', 'right'): a.spines[s].set_visible(False)
    a.grid(axis='y', color='#E5E9EE', lw=0.6); a.set_axisbelow(True)

# 1. 기준별 먼 노인 수
f, a = plt.subplots(figsize=(8, 3.6)); clean(a)
L = ['트램역 30분', '트램+1호선 30분', '트램역 20분', '트램+1호선 20분', '버스 한 번으로\n역에 못 닿음']
V = [66518, 48662, 150559, 118489, 16756]
b = a.bar(L, V, color=[C1, C1, G, G, C2], width=0.55); a.bar_label(b, [f'{v:,}명\n({v/260828*100:.1f}%)' for v in V], fontsize=9)
a.set_ylim(0, 175000); a.set_title('기준별 역까지 먼 노인 (대전 노인 260,828명)', fontsize=12); a.tick_params(labelsize=9)
save(f, 'fig_기준별_먼노인.png')

# 2. 후보 동 같은 규칙 지선 효과
R = json.load(open('ppt/대화_분석/지선_후보동_30분_철도.json'))
R = [r for r in R if r['밖30'] >= 1000]
R.sort(key=lambda r: -r['대당20'])
f, ax = plt.subplots(1, 2, figsize=(10, 4))
for a, k, t in ((ax[0], '대당20', '지선 1대당 20분 안으로 들어오는 노인'), (ax[1], '안으로30', '지선으로 30분 안에 들어오는 노인')):
    clean(a); n = [r['동'] for r in R]; v = [r[k] for r in R]
    b = a.barh(n[::-1], v[::-1], color=[C2 if x in ('석교동', '산성동') else C1 for x in n[::-1]]); a.bar_label(b, fontsize=8)
    a.set_title(t, fontsize=11); a.tick_params(labelsize=9); a.grid(axis='x', color='#E5E9EE'); a.grid(axis='y', visible=False)
f.suptitle('30분 넘는 노인 1,000명 이상인 동, 같은 규칙으로 지선을 넣었을 때 (트램+1호선 기준)', fontsize=11)
save(f, 'fig_후보동_지선효과.png')

# 3. 감차 노선 선정 단계
f, a = plt.subplots(figsize=(8, 3.4)); clean(a)
S = ['대전 시내버스', '+2분 이내·정원 57명 이하', '트램 겹침 30% 이상', '최종 4개 노선']
b = a.bar(S, [1030, 63, 24, 14], color=[G, C1, C1, C2], width=0.55)
a.bar_label(b, ['113개 노선\n1,030대', '29개 노선\n63대', '10개 노선\n24대', '201·106·605·706\n14대'], fontsize=9)
a.set_yscale('log'); a.set_ylim(5, 4000); a.set_ylabel('버스 대수 (로그)'); a.set_title('감차 노선을 좁혀 간 단계', fontsize=12); a.tick_params(labelsize=9)
save(f, 'fig_감차단계.png')

# 4. 넘침
f, a = plt.subplots(figsize=(8, 3.4)); clean(a)
rt = ['201', '106', '605', '706']; import numpy as np; x = np.arange(4); w = 0.26
for i, (lab, v, c) in enumerate((('지금', [0, 0, 1, 36], G), ('줄인 뒤 · 다음 버스만', [0, 0, 433, 205], C2), ('줄인 뒤 · 근처 노선까지', [0, 0, 103, 35], C1))):
    b = a.bar(x + (i - 1) * w, v, w, label=lab, color=c); a.bar_label(b, fontsize=8)
a.set_xticks(x, [r + '번' for r in rt]); a.legend(fontsize=9, frameon=False); a.set_title('오전(05~12시) 정원 57명을 넘어 못 탄 사람', fontsize=12)
save(f, 'fig_넘침.png')

# 5. SUMO 속도 비율
H = list(range(6, 24)); md = [1.04, 1.08, 1.17, 1.13, 1.10, 1.10, 1.11, 1.11, 1.12, 1.16, 1.16, 1.17, 1.20, 1.12, 1.07, 1.05, 0.99, 1.01]
lo = [0.69, 0.72, 0.76, 0.74, 0.73, 0.73, 0.73, 0.72, 0.74, 0.76, 0.76, 0.75, 0.77, 0.72, 0.69, 0.69, 0.64, 0.66]
hi = [1.59, 1.69, 1.82, 1.73, 1.69, 1.67, 1.69, 1.70, 1.72, 1.77, 1.82, 1.86, 1.91, 1.74, 1.67, 1.60, 1.50, 1.50]
f, a = plt.subplots(figsize=(8, 3.4)); clean(a)
a.fill_between(H, lo, hi, color=C1, alpha=0.15, label='구간 가운데 50%'); a.plot(H, md, 'o-', color=C1, label='중앙값')
a.axhline(1, color=C2, lw=1, ls='--'); a.set_xticks(H, [f'{h}시' for h in H], fontsize=8)
a.set_title('1안 결과 버스 속도 ÷ 교통포털 실측 속도 (같은 정류장 구간, 1 = 같음)', fontsize=11); a.legend(fontsize=9, frameon=False)
save(f, 'fig_속도검증.png')

# 6. 노약자 시간대 1안: 이동 수 + 노약자 비중 + 20분+ 기다림
hr = list(range(8, 23))
trips = [6197, 7878, 8093, 9143, 8717, 8790, 8790, 10164, 7813, 5940, 3527, 2256, 1735, 1148, 523]
share = [11.8, 25.6, 31.6, 33.4, 28.6, 29.3, 28.6, 27.5, 18.8, 13.4, 7.3, 9.8, 9.0, 6.3, 4.0]
w20 = [9.8, 10.0, 8.7, 7.5, 9.3, 9.4, 9.7, 11.2, 12.9, 15.9, 16.6, 11.3, 6.6, 6.6, 6.5]
f, a = plt.subplots(figsize=(8, 3.8)); clean(a)
a.bar(hr, trips, color=C1, width=0.6, label='노약자 이동 (회)'); a.set_ylabel('노약자 이동 (회)')
b = a.twinx(); b.plot(hr, share, 'o-', color='#F28C28', label='승객 중 노약자 %'); b.plot(hr, w20, 's--', color=C2, label='20분+ 기다린 노약자 %'); b.set_ylim(0, 40)
for s in ('top',): b.spines[s].set_visible(False)
a.set_xticks(hr, [f'{h}시' for h in hr], fontsize=8); h1, l1 = a.get_legend_handles_labels(); h2, l2 = b.get_legend_handles_labels()
a.legend(h1 + h2, l1 + l2, fontsize=8, frameon=False, loc='upper right'); a.set_title('1안 결과: 노약자 시간대별 이동 · 비중 · 20분 넘게 기다림', fontsize=11)
save(f, 'fig_노약자시간대_1안.png')

# 7. 지선 편도 SUMO vs 정적
D = ['석교로 올 때', '석교로 갈 때', '산성으로 갈 때', '산성으로 올 때']
st = [11.4, 11.7, 12.1, 10.6]; smin = [16, 15, 18, 19]; smax = [19, 21, 31, 34]
f, a = plt.subplots(figsize=(8, 3.4)); clean(a); x = np.arange(4)
a.bar(x - 0.18, st, 0.36, color=G, label='정적 분석 (도로 길이 ÷ 실측 속도)')
a.bar(x + 0.18, smax, 0.36, color=C2, alpha=0.35, label='2안 결과 시간대별 중앙값 최대'); a.bar(x + 0.18, smin, 0.36, color=C1, label='2안 결과 시간대별 중앙값 최소')
for i in range(4): a.text(x[i] + 0.18, smax[i] + 0.5, f'{smin[i]}~{smax[i]}분', ha='center', fontsize=8); a.text(x[i] - 0.18, st[i] + 0.5, f'{st[i]}분', ha='center', fontsize=8)
a.set_xticks(x, D); a.set_ylabel('편도 (분)'); a.legend(fontsize=8, frameon=False, loc='upper left'); a.set_title('지선 편도 시간: 정적 분석 vs 2안 결과 (도착 간격 중앙값은 4방향 모두 8분)', fontsize=11)
save(f, 'fig_지선편도.png')

# 8. 1안 vs 2안 핵심
f, ax = plt.subplots(1, 3, figsize=(11, 3.6))
def pair(a, t, l, v1, v2):
    clean(a); x = np.arange(len(l)); b1 = a.bar(x - 0.2, v1, 0.4, color=G, label='1안 결과'); b2 = a.bar(x + 0.2, v2, 0.4, color=C1, label='2안 결과')
    a.bar_label(b1, [f'{v:,}' for v in v1], fontsize=8); a.bar_label(b2, [f'{v:,}' for v in v2], fontsize=8); a.set_xticks(x, l, fontsize=9); a.set_title(t, fontsize=10)
pair(ax[0], '트램 탄 노약자 (하루)', ['석교동', '산성동'], [8, 28], [421, 198])
pair(ax[1], '감차 노선 정류장 포기', ['201', '106', '605', '706'], [565, 746, 875, 780], [678, 1115, 1142, 955])
pair(ax[2], '기다리다 다른 길 찾은 사람', ['감차 노선 전체', '106번 퇴근 16~20시'], [862, 280], [1280, 400])
ax[0].legend(fontsize=8, frameon=False); f.suptitle('1안 결과 vs 2안 결과', fontsize=12)
save(f, 'fig_1안2안.png')

# 9. 정적 예측 vs SUMO
f, a = plt.subplots(figsize=(8, 3.2)); clean(a)
L = ['지선 이용 (정적: 잠재 수요 회/일, 동적: 실제 탑승 명/일)', '보문산공원역 승차 증가 (명/일)']; x = np.arange(2)
b1 = a.bar(x - 0.2, [6276, 3379], 0.4, color=G, label='정적 분석 예측(최대)'); b2 = a.bar(x + 0.2, [1754, 280], 0.4, color=C1, label='2안 결과')
a.bar_label(b1, fontsize=9); a.bar_label(b2, fontsize=9); a.set_xticks(x, L); a.legend(fontsize=9, frameon=False); a.set_title('정적 예측과 2안 결과 (방향은 같고 크기는 작음)', fontsize=11)
save(f, 'fig_정적vsSUMO.png')
print('ok')
