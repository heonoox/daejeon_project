# 팀 PPT(27장)를 점검 결과(질문답변 123~126, ppt/팀PPT_점검_2차.md)대로 고친다: 3 · 8장 트램역 30분(실측 속도), 11 · 13장 8.7 km,
# 17장 출처(2안) · 위치, 21장 30분 안 근거, 24장 같은 범위 표 + 문제 기준 줄, 26장 숫자, 개선안 장 추가, 발표 순서로 재배치.
# 실행: python3 ppt/edit_team_deck.py <입력.pptx> <3장 지도.png> <출력.pptx>
import sys, re, copy
from pptx import Presentation
src, mappng, out = sys.argv[1:4]
P = Presentation(src); S = list(P.slides)

def put(tf, lines):
    """문단 서식을 살리고 글만 바꾼다. 줄 수가 늘면 마지막 문단을 복사."""
    ps = tf.paragraphs
    while len(ps) < len(lines):
        ps[-1]._p.addnext(copy.deepcopy(ps[-1]._p)); ps = tf.paragraphs
    for p in ps[len(lines):]: p._p.getparent().remove(p._p)
    for p, t in zip(tf.paragraphs, lines):
        rs = p.runs
        if not rs: p.text = t; continue
        rs[0].text = t
        for r in rs[1:]: r._r.getparent().remove(r._r)
def box(slide, name, *lines):
    sh = next(s for s in slide.shapes if s.name == name); put(sh.text_frame, list(lines))
def table(slide): return next(s for s in slide.shapes if s.has_table).table
def fill(tb, rows):
    for r, vals in zip(tb.rows, rows):
        for c, v in zip(r.cells, vals): put(c.text_frame, v.split("\n"))
def sub(slide, a, b):
    n = 0
    for sh in slide.shapes:
        if sh.has_text_frame:
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    if a in r.text: r.text = r.text.replace(a, b); n += 1
    assert n, (a, b)

# 3장 문제제기: 트램역 30분 · 실측 속도
s = S[2]
box(s, "TextBox 5", "버스를 한 번 타도 트램역까지 30분 넘게 걸리는 노인")
box(s, "TextBox 8", "동별 · 트램역까지 30분 넘는 노인")
box(s, "TextBox 9", "66,518명")
box(s, "TextBox 10", "대전 노인 4명 중 1명 · 노인 절반 이상이 30분 밖인 동 17개")
sub(s, "대전교통공사 역 시각표", "대전교통포털 노선별 실측 속도 · 국가 표준노드링크")
pic = next(x for x in s.shapes if x.name == "Picture 6")
s.part.related_part(pic._element.blipFill.blip.rEmbed)._blob = open(mappng, "rb").read()

# 4장 진행방향: 1안 vs 2안, 문제가 줄었는지
box(S[3], "TextBox 13", "SUMO로 지금(1안)과 개편안(2안)을", "같은 하루에 돌려 비교")
box(S[3], "TextBox 17", "정적 예측이 맞았는지, 노인 문제가", "실제로 줄었는지 확인하고 결론")

# 8장 동 선정: 트램역 30분
s = S[7]
box(s, "TextBox 6", "실제 도로 · 실측 버스 속도로 트램역까지", "30분 넘게 걸리는 노인 수")
box(s, "TextBox 9", "트램역까지 평균 도로 거리")
fill(table(s), [["동", "노인 인구(65세 이상)", "30분 넘는 노인 (비율)", "버스 한 번으로 못 감", "역(km)"],
                ["산성동", "7,205", "2,351 (33%)", "10%", "2.3"], ["노은1동", "2,529", "2,529 (100%)", "29%", "3.4"],
                ["석교동", "4,535", "2,033 (45%)", "22%", "2.7"], ["산내동", "4,638", "3,526 (76%)", "9%", "6.4"],
                ["노은3동", "4,502", "4,502 (100%)", "0%", "5.5"], ["진잠동", "4,681", "1,198 (26%)", "15%", "2.2"]])

# 11 · 12 · 13장 지선
box(S[10], "TextBox 10", "트램역까지 빨라지는 노인 8,418명", "지금은 트램에 못 가다가 새로 닿게 되는 노인 878명", "트램역 30분 밖 노인 4,384 → 3,824명")
sub(S[10], "8.8km", "8.7km"); sub(S[12], "8.8km", "8.7km")

# 17장 출처
sub(S[16], "시뮬레이션(1안)", "시뮬레이션(2안)")

# 21장: 문제 기준(30분)으로
box(S[20], "TextBox 15", "추가한 노인 이동: 트램역까지 낮 중앙 7~29분 (30분 안)", "원래 있던 노약자: 같은 사람 비교 0~+1분 (그대로)")

# 24장: 같은 범위 + 문제 기준 줄
tb = table(S[23]); tr = tb._tbl.tr_lst
tr[0].addnext(copy.deepcopy(tr[1]))
fill(tb, [["", "정적 분석 예측", "SUMO 1안 → 2안", "판정"],
          ["트램역 30분 안으로 (문제 기준)", "석교 · 산성 30분 밖 노인 4,384 → 3,824명", "추가 노인 이동 트램역까지 낮 중앙 7~29분", "줄어듦, 크기는 작음"],
          ["노인이 트램에 닿음", "새로 닿는 노인 878명", "석교 · 산성 노약자 트램 이용 36 → 619명\n(원래 승객만 36 → 56)", "넣은 노인 이동이 트램까지 이어짐"],
          ["지선 이용 (하루)", "6,276회", "1,754회", "방향 맞음, 크기는 작음"],
          ["트램역 이용 (하루)", "보문산공원 +3,379\n버드내네거리 · 유천 +3,378", "보문산공원 +280\n버드내네거리 · 유천 +94", "방향 맞음, 크기는 작음"],
          ["대전 전체", "영향 없음", "버스 승객 −0.04% · 만차 1,491 → 1,519회 · 차 속도 ±2 km/h", "그대로"],
          ["감차 노선 (05~12시 승객 대비)", "못 타는 사람 0.8% (감차로 늘어난 몫)", "기다리다 다른 길 찾은 사람 1.1 → 2.0% (+0.9%p)\n퇴근 16~19시 5.1 → 8.2%", "오전은 같음, 퇴근은 정적이 못 봄"]])

# 26장 결론
s = S[25]
box(s, "TextBox 17", "트램 탄 석교 노약자 8 → 421명 (추가 노인 이동 포함) · 추가 노인 트램역까지 낮 7~29분")
box(s, "TextBox 20", "기다리다 다른 길 찾은 사람 +48%, 106번 16~20시에 집중 → 개선안 (다음 장)")
box(s, "TextBox 22", "새 버스 없이 노인을 트램에 이을 수 있으나, 감차 노선 퇴근 시간 보완이 필요하다")
box(s, "TextBox 23", "출처: 팀 정적 분석(04) · 팀 SUMO 시뮬레이션 1안 · 2안 결과(05)")

# 개선안 장: 25장(표 장) 복사
def dup(src):
    new = P.slides.add_slide(src.slide_layout)
    for sh in list(new.shapes): sh._element.getparent().remove(sh._element)
    rmap = {}
    for rid, rel in src.part.rels.items():
        if "image" in rel.reltype: rmap[rid] = new.part.relate_to(rel._target, rel.reltype)
    tree = new.shapes._spTree
    for el in src.shapes._spTree:
        if el.tag.split("}")[1] in ("sp", "pic", "graphicFrame", "grpSp", "cxnSp"): tree.append(copy.deepcopy(el))
    bg = src._element.cSld.bg
    if bg is not None: new._element.cSld.insert(0, copy.deepcopy(bg))
    for e in new._element.iter():
        for k, v in e.attrib.items():
            if k.endswith("}embed") and v in rmap: e.set(k, rmap[v])
    return new
N = dup(S[24])
box(N, "TextBox 4", "06 개선안")
fill(table(N), [["개선안", "근거 · 남은 확인"],
                ["① 106번 퇴근(16~19시) 배차 13 → 11분", "106번 16~20시 기다리다 다른 길 찾은 사람 280 → 400명 · 1~2대는 퇴근 시간 지선 배차 8 → 10분으로 확보 (새 버스 0대)"],
                ["② 산성 지선 출근(08~09시) 예비 1대", "산성 올 때 출근 편도 08시 68분 · 09시 56분 (도심 정체)"],
                ["③ 지선 · 트램 환승 안내와 할인", "일반 승객도 지선을 고르게 하자 낮(09~16시) 지선 이용 665 → 1,344회 (2배)"],
                ["④ 지선 시간표를 트램 8분 배차에 맞춤", "정적 분석은 환승 시간이 맞는다고 가정, SUMO 노약자는 환승을 꺼림 (갈아탈 때 10분 더 걸리는 것으로 설정)"]])
box(N, "TextBox 7", "남은 확인: 개선안 SUMO 재실행 · 시범 운행 이용률 · 경사 현장 확인")
box(N, "TextBox 9", "출처: 팀 SUMO 시뮬레이션 2안 결과(05) · 팀 정적 분석 한계(04)")

# 발표 순서로 재배치: 17장을 22장 뒤, 21 · 22장을 20장 앞, 개선안을 26장 뒤
ORDER = [*range(1, 17), 18, 19, 21, 22, 17, 20, 23, 24, 25, 26, 28, 27]
lst = P.slides._sldIdLst; ids = list(lst)
for e in ids: lst.remove(e)
for n in ORDER: lst.append(ids[n - 1])
for i, sl in enumerate(P.slides, 1):
    for sh in sl.shapes:
        if sh.has_text_frame and re.fullmatch(r"\d+ / 27", sh.text_frame.text.strip()): put(sh.text_frame, [f"{i} / {len(ORDER)}"])
assert len(P.slides) == 28
P.save(out); print("wrote", out)
