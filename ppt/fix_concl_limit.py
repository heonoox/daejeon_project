# 26장 = 결론만, 27장 = 한계와 개선안(한계 → 개선안 한 표)
from pptx import Presentation
from pptx.oxml.ns import qn
PPT = 'ppt/10_팀PPT_수정본.pptx'; p = Presentation(PPT)
def set_tf(tf, txt):  # 첫 문단 첫 run 서식 유지, 나머지 문단 삭제
    ps = tf.paragraphs
    for q in ps[1:]: q._p.getparent().remove(q._p)
    r = ps[0].runs; r[0]._r.find(qn('a:t')).text = txt
    for x in r[1:]: x._r.getparent().remove(x._r)
def rep(sl, old, new):
    for sh in sl.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() == old: return set_tf(sh.text_frame, new)
    raise SystemExit(f'없음: {old}')
s26, s27 = p.slides[25], p.slides[26]
rep(s26, '06 결론 및 한계', '06 결론')
rep(s26, '기다리다 다른 길 찾은 사람 +48%, 106번 16~20시에 집중 → 개선안 (다음 장)',
    '기다리다 다른 길 찾은 사람 +48%, 106번 16~20시에 집중 → 한계와 개선안 (다음 장)')
rep(s27, '06 개선안', '06 한계와 개선안')
rep(s27, '남은 확인: 개선안 SUMO 재실행 · 시범 운행 이용률 · 경사 현장 확인',
    '개선안은 SUMO 2안 결과에서 나온 제안 (개선안을 넣고 다시 돌린 결과는 아님)')
T = next(sh for sh in s27.shapes if sh.has_table).table
rows = [('한계 (SUMO 2안 결과)', '개선안'),
 ('106번 퇴근 16~20시 기다리다 다른 길 찾은 사람 280 → 400명', '① 106번 퇴근(16~19시) 배차 13 → 11분 · 1~2대는 퇴근 시간 지선 배차 8 → 10분으로 확보 (새 버스 0대)'),
 ('산성 지선 출근 편도 08시 68분 · 09시 56분 (도심 정체)', '② 산성 지선 출근(08~09시) 예비 1대 투입'),
 ('노약자는 환승을 꺼림 · 정적 분석은 지선-트램 환승 시간이 맞는다고 가정', '③ 지선 시간표를 트램 8분 배차에 맞추고 환승 안내 · 할인 (일반 승객 허용 시 낮 지선 이용 665 → 1,344회)'),
 ('모델 한계: 승용차만 · 일부 교차로 교착 · 경사 없음 · 노인 이동 자료 없음', '④ 개선안 넣고 SUMO 재실행 · 시범 운행 이용률 확인 · 석교 · 산성 경사 현장 확인')]
assert len(T.rows) == len(rows)
for r, vals in zip(T.rows, rows):
    for c, v in zip(r.cells, vals): set_tf(c.text_frame, v)
p.save(PPT)
p = Presentation(PPT); s27 = p.slides[26]
rep(s27, '개선안은 SUMO 2안 결과에서 나온 제안 (개선안을 넣고 다시 돌린 결과는 아님)', '개선안은 2안 결과에서 나온 제안 · 다시 돌린 결과 아님')
T = next(sh for sh in s27.shapes if sh.has_table).table
w = sum(c.width for c in T.columns); T.columns[0].width = int(w * 0.42); T.columns[1].width = w - int(w * 0.42)
for r in list(T.rows)[1:]:
    for q in r.cells[1].text_frame.paragraphs: q.alignment = 1  # 왼쪽 정렬
p.save(PPT)
