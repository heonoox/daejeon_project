# 최종 PPT(11_최종_팀PPT.pptx) 수정: 7장 부제(대전 가상맵), 14장 9만 명 비교 · 불확실성, 24장 경사(지형 고도) 한계 줄 추가
import copy
from pptx import Presentation
from pptx.oxml.ns import qn
PPT = 'ppt/11_최종_팀PPT.pptx'; p = Presentation(PPT)
def set_tf(tf, txt):
    ps = tf.paragraphs
    for q in ps[1:]: q._p.getparent().remove(q._p)
    r = ps[0].runs; r[0]._r.find(qn('a:t')).text = txt
    for x in r[1:]: x._r.getparent().remove(x._r)
def shape(s, name): return next(x for x in s.shapes if x.name == name)
s7, s8, s14, s24 = (p.slides[i - 1] for i in (7, 8, 14, 24))
# 7장: 8장 부제 글상자를 복사해 부제로, 지도 그림은 부제 아래로 내리고 비율 유지
assert len([x for x in s7.shapes if x.has_text_frame]) == 2
sub = copy.deepcopy(shape(s8, 'TextBox 13')._element); s7.shapes._spTree.append(sub)
t = s7.shapes[-1]; t.left = 393700; t.width = 16000000
t.text_frame.paragraphs[0].alignment = 1
set_tf(t.text_frame, '정적 분석 데이터(노선 · 정류장 · 도로 · 노인 인구 · 시설 · 실측 속도)로 만든 대전 가상맵')
pic = shape(s7, 'Picture 5'); bottom = pic.top + pic.height; nt = 2050000
nh = bottom - nt; nw = int(pic.width * nh / pic.height); pic.left += (pic.width - nw) // 2; pic.top, pic.width, pic.height = nt, nw, nh
# 14장: 9만 명 → SUMO와 비교, 현실화 계수 추정이라 불확실
b = shape(s14, 'TextBox 14'); assert b.text_frame.text.startswith('→ 공식 예측 15.8만')
b.width = 8200000
set_tf(b.text_frame, '→ SUMO 1안 87,320명과 3% 차이 · 0.58이 추정값이라 확정 아님')
# 24장: 경사(지형 고도) 한계 줄 추가
tbl = shape(s24, 'Table 5').table; assert len(tbl.rows) == 5
tbl._tbl.append(copy.deepcopy(tbl._tbl.tr_lst[4]))
set_tf(tbl.cell(5, 0).text_frame, '경사(지형 고도) 반영 못함')
set_tf(tbl.cell(5, 1).text_frame, '노인 걷는 속도를 평지 0.7 m/s로 계산 (경사 · 계단 없음) → 석교 · 산성 같은 언덕 동네는 실제로 더 걸림, 수치표고모델(DEM) 반영 · 현장 확인 필요')
for r in tbl.rows: r.height = 5016500 // 6
p.save(PPT)
