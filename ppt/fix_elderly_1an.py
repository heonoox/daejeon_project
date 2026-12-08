# 노약자 시간대 장을 1안(s1 pt.csv) 값으로 바꾸고 1안 구간(16장)으로 옮김
import sys, re, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from pptx import Presentation
from pptx.oxml.ns import qn
PT, PPT, PNG = sys.argv[1], 'ppt/10_팀PPT_수정본.pptx', sys.argv[2]
d = pd.read_csv(PT); d['h'] = (d.depart // 3600).astype(int); e = d[d.elderly == 1]
HR = range(8, 23); c = e.groupby('h').size(); sh = d.groupby('h').elderly.mean() * 100
ew = e.groupby('h').wait.apply(lambda w: (w > 1200).mean() * 100)
day = e.h.between(9, 16).mean() * 100
assert 69 < day < 71 and c[15] == c.max()
print(f'09~16 {day:.1f}% / 10~15 {sh.loc[10:15].min():.1f}~{sh.loc[10:15].max():.1f} / 08 {sh[8]:.1f} 18 {sh[18]:.1f} / 20분+ 10~15 {ew.loc[10:15].min():.1f}~{ew.loc[10:15].max():.1f} 17~18 {ew[17]:.1f},{ew[18]:.1f}')

fm.fontManager.addfont('/root/.fonts/Pretendard-Regular.otf'); plt.rcParams['font.family'] = 'Pretendard'
f, a = plt.subplots(figsize=(10.21, 5.78), dpi=200)
v = [int(c.get(h, 0)) for h in HR]; b = a.bar([f'{h:02d}시' for h in HR], v, color='#1F6F8B', width=0.45)
a.bar_label(b, labels=[f'{x:,}' for x in v], fontsize=9, padding=3)
a.set_title('노약자 통행 (시간당, 1안)', color='#1F6F8B', fontsize=13)
a.set_ylim(0, 12000); a.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter('{x:,.0f}'))
a.grid(axis='y', color='#DDE3E8', lw=0.5); a.set_axisbelow(True)
for s in ('top', 'right'): a.spines[s].set_visible(False)
a.tick_params(labelsize=10); f.tight_layout(); f.savefig(PNG)

p = Presentation(PPT); sl = p.slides[20]
assert '노약자가 집에서' in ''.join(x.text_frame.text for x in sl.shapes if x.has_text_frame)
def put(name, txt):
    tf = next(x for x in sl.shapes if x.name == name).text_frame
    lines = txt.split('\n') if len(tf.paragraphs) > 1 else [txt]  # 한 문단 안 줄바꿈은 a:t에 그대로 둠
    for para, t in zip(tf.paragraphs, lines):
        para.runs[0]._r.find(qn('a:t')).text = t
        for r in para.runs[1:]: r.text = ''
put('TextBox 5', '1안(현행): 노약자가 집에서 나서는 시각 (시간대별 이동 수)')
put('TextBox 8', '노약자 이동이 낮 09~16시에 몰린 비율')
put('TextBox 10', f'{sh.loc[10:15].min():.0f}~{sh.loc[10:15].max():.0f}%')
put('TextBox 11', f'10~15시 승객 중 노약자 비중\n(출근 08시 {sh[8]:.0f}% · 퇴근 18시 {sh[18]:.0f}%)')
put('TextBox 13', f'20분 넘게 기다린 노약자 낮 10~15시 {ew.loc[10:15].min():.0f}~{ew.loc[10:15].max():.0f}% → 퇴근 17~18시 {ew[17]:.0f}~{ew[18]:.0f}%')
put('TextBox 15', '출처: 팀 SUMO 시뮬레이션(1안, 현행 노선) · 노약자 판정 기준: 대전교통포털 연령별 승차 · 통계청 SGIS(2024) 65세 이상 인구')
old = next(x for x in sl.shapes if x.name == 'Picture 16')
new = sl.shapes.add_picture(PNG, old.left, old.top, old.width, old.height)
old._element.addprevious(new._element); old._element.getparent().remove(old._element)

ids = p.slides._sldIdLst; el = ids[20]; ids.remove(el); ids.insert(15, el)  # 21장 → 16장
for i, s in enumerate(p.slides, 1):
    for x in s.shapes:
        if x.has_text_frame and re.fullmatch(r'\d+ / 28', x.text_frame.text.strip()):
            r = x.text_frame.paragraphs[0].runs; r[0].text = f'{i} / 28'
            for q in r[1:]: q.text = ''
p.save(PPT)
