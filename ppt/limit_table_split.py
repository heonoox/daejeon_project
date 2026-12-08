# 26장 한계와 개선안: 동적 분석(SUMO) 한계 4가지를 한 줄씩 나눠 각각 개선안을 붙임 (5행 → 8행)
import copy
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Pt
PPT = 'ppt/10_팀PPT_수정본.pptx'; p = Presentation(PPT); s = p.slides[25]
def set_tf(tf, txt, sz):
    ps = tf.paragraphs
    for q in ps[1:]: q._p.getparent().remove(q._p)
    r = ps[0].runs; r[0]._r.find(qn('a:t')).text = txt; r[0].font.size = sz
    for x in r[1:]: x._r.getparent().remove(x._r)
gf = next(x for x in s.shapes if x.has_table); tbl = gf.table
assert len(tbl.rows) == 5 and tbl.cell(4, 0).text.startswith('SUMO 모델 한계')
for _ in range(3): tbl._tbl.append(copy.deepcopy(tbl._tbl.tr_lst[4]))
rows = [('한계', '개선안'),
 ('[운영] 106번 퇴근 16~20시 기다리다 다른 길 찾은 사람 280 → 400명', '① 106번 퇴근(16~19시) 배차 13 → 11분 · 1~2대는 퇴근 시간 지선 배차 8 → 10분으로 확보 (새 버스 0대)'),
 ('[운영] 산성 지선 출근 편도 08시 68분 · 09시 56분 (도심 정체)', '② 산성 지선 출근(08~09시) 예비 1대 투입'),
 ('[운영] 노약자는 환승을 꺼림 · 정적 분석은 환승 시간이 맞는다고 가정', '③ 지선 시간표를 트램 8분 배차에 맞춤 · 환승 안내 · 할인 (일반 승객 허용 시 낮 지선 이용 665 → 1,344회)'),
 ('[동적] 승용차만 넣어 실제보다 덜 막힘 (차 속도가 실측 VDS의 1.4~1.6배)', '④ 화물차 · 택시 통행을 넣고 재실행 → 출퇴근 정체를 실제에 맞춤'),
 ('[동적] 일부 교차로 교착 → 113·115·123번 지연이 노선 끝까지 쌓임', '⑤ 교착 교차로 신호 · 차로 연결 수정 후 재실행 · 그 전까지 지연은 경향으로만 판단'),
 ('[동적] 막힌 승객은 같은 정류장 갈아타기만 다시 찾음 (걸어서 옮기는 길 제외)', '⑥ 걸어서 옮겨 타는 경로를 넣어 재실행 → 기다리다 다른 길 찾은 사람 다시 계산'),
 ('[동적] 집에서 걸어 나오는 노약자는 일부 동만 · 경사 없음', '⑦ 전 동 노약자를 집에서 출발시켜 재실행 · 석교 · 산성 경사는 현장 확인')]
H = int((s.shapes[s.shapes.index(next(x for x in s.shapes if x.name == 'Picture 6'))].top - gf.top) * 0.97)
for i, (r, vals) in enumerate(zip(tbl.rows, rows)):
    r.height = H // len(rows)
    for j, (c, v) in enumerate(zip(r.cells, vals)):
        set_tf(c.text_frame, v, Pt(20) if i == 0 else Pt(17))
        c.text_frame.paragraphs[0].alignment = 2 if i == 0 else 1  # 머리 가운데, 본문 왼쪽
        c.margin_left = c.margin_right = 76200
p.save(PPT)
