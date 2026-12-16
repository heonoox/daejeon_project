# 25장(동적 분석 한계)을 27장(한계와 개선안) ④줄과 띠에 합치고 25장 삭제, 쪽번호 n / 27
import re
from pptx import Presentation
from pptx.oxml.ns import qn
import importlib.util
PPT = 'ppt/10_팀PPT_수정본.pptx'; p = Presentation(PPT)
def set_tf(tf, txt):
    ps = tf.paragraphs
    for q in ps[1:]: q._p.getparent().remove(q._p)
    r = ps[0].runs; r[0]._r.find(qn('a:t')).text = txt
    for x in r[1:]: x._r.getparent().remove(x._r)
s25, s27 = p.slides[24], p.slides[26]
assert any(sh.has_text_frame and sh.text_frame.text.strip() == '05 동적 분석 한계' for sh in s25.shapes)
T = next(sh for sh in s27.shapes if sh.has_table).table
assert T.cell(4, 0).text.startswith('모델 한계')
set_tf(T.cell(4, 0).text_frame, 'SUMO 모델 한계: 승용차만 넣어 실제보다 덜 막힘 · 일부 교차로 교착(113·115·123번 지연) · 걸어서 갈아타는 길 없음 · 집 출발은 일부 동 노약자만 · 경사 없음')
set_tf(T.cell(4, 1).text_frame, '④ 화물차·택시 넣고 개선안까지 SUMO 재실행 · 시범 운행 이용률 확인 · 석교 · 산성 경사 현장 확인')
for sh in s27.shapes:
    if sh.has_text_frame and sh.text_frame.text.strip() == '개선안은 2안 결과에서 나온 제안 · 다시 돌린 결과 아님':
        set_tf(sh.text_frame, '모델 한계로 결과는 절대값보다 1안 · 2안 차이로 판단 · 개선안은 다시 돌린 결과 아님')
    if sh.has_text_frame and sh.text_frame.text.startswith('출처: 팀 SUMO 시뮬레이션 2안 결과(05)'):
        set_tf(sh.text_frame, '출처: 팀 SUMO 시뮬레이션 2안 결과(05) · 팀 정적 분석 한계(04) · 대전시 VDS(2022) 구간 교통량·속도')
ids = p.slides._sldIdLst; el = ids[24]; p.part.drop_rel(el.get(qn('r:id'))); ids.remove(el)
n = len(p.slides)
for i, s in enumerate(p.slides, 1):
    for x in s.shapes:
        if x.has_text_frame and re.fullmatch(r'\d+ / \d+', x.text_frame.text.strip()): set_tf(x.text_frame, f'{i} / {n}')
p.save(PPT); print(n)
# 띠 글상자를 띠 도형 폭에 맞추고, 표 머리를 '한계'로
p = Presentation(PPT); s = p.slides[25]
tb = next(x for x in s.shapes if x.has_text_frame and x.text_frame.text.startswith('모델 한계로'))
band = max((x for x in s.shapes if x is not tb and abs((x.top + x.height / 2) - (tb.top + tb.height / 2)) < tb.height and x.width > tb.width), key=lambda x: x.width)
tb.left, tb.width = band.left, band.width
T = next(x for x in s.shapes if x.has_table).table; set_tf(T.cell(0, 0).text_frame, '한계')
p.save(PPT)
