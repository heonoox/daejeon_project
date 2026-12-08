# 26장 한계와 개선안: 운영 한계(2안 결과) + 동적 분석 한계, 한 줄씩 짧게 (5행 표 → 구분행 포함 10행)
import copy
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Pt
from pptx.dml.color import RGBColor
PPT = 'ppt/10_팀PPT_수정본.pptx'; p = Presentation(PPT); s = p.slides[25]
def set_tf(tf, txt, sz, bold=False):
    ps = tf.paragraphs
    for q in ps[1:]: q._p.getparent().remove(q._p)
    r = ps[0].runs; r[0]._r.find(qn('a:t')).text = txt; r[0].font.size = sz; r[0].font.bold = bold
    for x in r[1:]: x._r.getparent().remove(x._r)
gf = next(x for x in s.shapes if x.has_table); tbl = gf.table
assert len(tbl.rows) == 5 and tbl.cell(4, 0).text.startswith('SUMO 모델 한계')
rows = [('한계', '개선안'),
 ('운영 한계 (2안 결과)', None),
 ('106번 퇴근 대기 증가 (다른 길 찾은 사람 280 → 400명)', '퇴근 배차 13 → 11분 (새 버스 0대)'),
 ('산성 지선 출근 정체 (편도 최대 68분)', '출근 08~09시 예비 1대 투입'),
 ('노약자는 환승을 꺼림', '지선 시간표를 트램 8분 배차에 맞춤 · 환승 할인'),
 ('동적 분석 한계', None),
 ('승용차만 넣어 실제보다 덜 막힘', '화물차 · 택시를 넣고 재실행'),
 ('일부 교차로 교착으로 버스 지연 누적', '교착 교차로를 고치고 재실행'),
 ('걸어서 옮겨 타는 경로 없음', '도보 환승 경로를 넣고 재실행'),
 ('집에서 출발하는 노약자는 일부 동만 · 경사 없음', '전 동 집 출발로 재실행 · 경사는 현장 확인')]
for _ in range(len(rows) - 5): tbl._tbl.append(copy.deepcopy(tbl._tbl.tr_lst[4]))
H = int((next(x for x in s.shapes if x.name == 'Picture 6').top - gf.top) * 0.97)
for i, (r, (a, b)) in enumerate(zip(tbl.rows, rows)):
    r.height = H // len(rows)
    for c, v in zip(r.cells, (a, b or '')):
        set_tf(c.text_frame, v, Pt(20) if i == 0 else Pt(18), bold=(i == 0 or b is None))
        c.text_frame.paragraphs[0].alignment = 2 if i == 0 else 1
        c.margin_left = c.margin_right = 114300
    if b is None:  # 구분 행: 두 칸 합치고 옅은 회색
        r.cells[0].merge(r.cells[1]); r.cells[0].fill.solid(); r.cells[0].fill.fore_color.rgb = RGBColor(0xE6, 0xE6, 0xE6)
for x in s.shapes:
    if x.has_text_frame and x.text_frame.text.startswith('모델 한계로'):
        set_tf(x.text_frame, '결과는 절대값보다 1안 · 2안 차이로 판단 · 개선안은 다시 돌린 결과 아님', x.text_frame.paragraphs[0].runs[0].font.size)
p.save(PPT)
