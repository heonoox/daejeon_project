# 통합본(8조_최종보고서_통합본.pdf)에만 있던 내용을 사용자 docx에 직접 끼워 넣음 (표지 · 기존 문장 · 그림은 그대로)
# 실행: python3 ppt/add_integrated.py <입력.docx> <출력.docx>  → 그 뒤 ppt/fix_toc.py 로 목차 쪽번호
import sys, copy
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from docx.table import Table
IN, OUT = sys.argv[1:3]
d = Document(IN)
P = d.paragraphs
def find(s, style=None):
    m = [p for p in d.paragraphs if s in p.text and (style is None or p.style.name == style)]
    assert len(m) >= 1, s; return m[0]
BODY, H = find('대전도시철도 2호선은 도심을 순환'), {1: find('서론', 'Heading 1'), 2: find('연구 배경', 'Heading 2'), 3: find('대전 가상맵', 'Heading 3')}
CAP = next(p for p in d.paragraphs if p.style.name == 'Caption')
TBL = d.tables[2]  # 본문 표 모양(테두리 · 셀 문단)을 빌려 씀
def para(after_el, text, proto=BODY, bold=False):
    e = copy.deepcopy(proto._p)
    for r in e.findall(qn('w:r')) + e.findall(qn('w:hyperlink')): e.remove(r)
    for br in e.findall('.//' + qn('w:br')): br.getparent().remove(br)
    r = copy.deepcopy(proto.runs[0]._r) if proto.runs else OxmlElement('w:r')
    for c in list(r):
        if c.tag != qn('w:rPr'): r.remove(c)
    t = OxmlElement('w:t'); t.text = text; t.set(qn('xml:space'), 'preserve'); r.append(t)
    if bold:
        rp = r.find(qn('w:rPr'))
        if rp is None: rp = OxmlElement('w:rPr'); r.insert(0, rp)
        rp.append(OxmlElement('w:b'))
    e.append(r); after_el.addnext(e); return e
def head(after_el, text, lv): return para(after_el, text, H[lv])
def table(after_el, rows):
    t = copy.deepcopy(TBL._tbl)
    proto_tr = t.findall(qn('w:tr'))[0]; proto_tc = proto_tr.findall(qn('w:tc'))[0]
    for tr in t.findall(qn('w:tr')): t.remove(tr)
    grid = t.find(qn('w:tblGrid'))
    for g in list(grid): grid.remove(g)
    n = len(rows[0]); W = 9000 // n
    for _ in range(n):
        g = OxmlElement('w:gridCol'); g.set(qn('w:w'), str(W)); grid.append(g)
    for i, row in enumerate(rows):
        tr = copy.deepcopy(proto_tr)
        for tc in tr.findall(qn('w:tc')): tr.remove(tc)
        for v in row:
            tc = copy.deepcopy(proto_tc); tc.find(qn('w:tcPr')).find(qn('w:tcW')).set(qn('w:w'), str(W))
            ps = tc.findall(qn('w:p'))
            for p in ps[1:]: tc.remove(p)
            cp = Paragraph(ps[0], None)
            for r in list(ps[0].findall(qn('w:r'))): ps[0].remove(r)
            run = cp.add_run(v)
            if i == 0: run.bold = True
            tr.append(tc)
        t.append(tr)
    after_el.addnext(t); return t
def caption(after_el, text): return para(after_el, text, CAP)
def append_text(p, text): p.add_run(text)
def add_row(tbl, vals, at=None):
    tr = copy.deepcopy(tbl.rows[-1]._tr)
    if at is None: tbl._tbl.append(tr)
    else: tbl.rows[at]._tr.addprevious(tr)
    for tc, v in zip(tr.findall(qn('w:tc')), vals):
        ps = tc.findall(qn('w:p'))
        for p in ps[1:]: tc.remove(p)
        rs = ps[0].findall(qn('w:r'))
        for r in rs[1:]: ps[0].remove(r)
        if rs:
            for c in list(rs[0]):
                if c.tag != qn('w:rPr'): rs[0].remove(c)
            x = OxmlElement('w:t'); x.text = v; x.set(qn('xml:space'), 'preserve'); rs[0].append(x)
        else: Paragraph(ps[0], None).add_run(v)
def set_cell(cell, text):
    p = cell.paragraphs[0]
    for q in cell.paragraphs[1:]: q._p.getparent().remove(q._p)
    rs = p.runs
    if rs:
        rs[0].text = text
        for r in rs[1:]: r._r.getparent().remove(r._r)
    else: p.add_run(text)
T = {i: t for i, t in enumerate(d.tables)}
def tbl_with(s): return next(t for t in d.tables if s in t.rows[0].cells[0].text or s in ' '.join(c.text for c in t.rows[0].cells))

# 요약 (서론 앞, 목차에는 넣지 않음)
x = H[1]._p.getprevious()
x = para(x, '요약', BODY, bold=True)
for s in ['대전 도시철도 2호선(트램)이 개통해도 트램역까지 30분 넘게 걸리는 노인은 66,518명으로 대전 노인 4명 중 1명이다. 그러나 대전 시내버스는 준공영제여서 버스를 늘리면 그 적자를 시가 떠안는다. 본 연구는 트램과 겹치는 버스를 줄여 그 차량으로 노인 동네와 트램역을 잇는 지선을 만들면, 새 버스 없이 노인의 이동이 나아지는지를 확인했다.',
          '먼저 시간표 기준의 정적 분석으로 개편안을 설계했다. 201 · 106 · 605 · 706번의 배차를 1~2분 늘려 버스 14대를 확보하고, 석교동에 6대, 산성동에 7대를 배치해 트램과 같은 8분 간격의 지선 2개를 만들었으며, 남은 1대는 예비차다. 이어서 교통 시뮬레이터 SUMO로 대전의 하루를 재현해 버스를 그대로 둔 1안과 개편안인 2안을 같은 조건에서 비교했다.',
          '지선은 정체를 반영해도 네 방향 모두 8분 간격(중앙값)을 지켰고 하루 1,754명을 만차 없이 태웠다. 대전 전체의 버스 승객(−0.04%), 트램 승객(+1.0%), 도로 속도(±2 km/h)는 거의 변하지 않았다. 반면 감차 노선에서는 기다리다 다른 길을 찾은 승객이 862명에서 1,280명으로 48% 늘었고 106번의 퇴근 시간에 몰렸다.',
          '따라서 새 버스 없이 지선을 운영할 수 있으나, 106번의 퇴근 시간 배차를 되돌리고 산성 지선의 출근 시간에 예비차를 넣는 보완이 필요하다. 이용이 적은 지역과 시간대는 수요응답형 교통(DRT)으로 보완하는 방안을 함께 제안한다.']:
    x = para(x, s)
pb = OxmlElement('w:p'); r = OxmlElement('w:r'); b = OxmlElement('w:br'); b.set(qn('w:type'), 'page'); r.append(b); pb.append(r); x.addnext(pb)

# 1.1 연구 배경
para(BODY._p, '2호선은 총연장 38.8 km에 정거장 45곳이 계획되어 있다(대전광역시, 2024).')
para(find('트램과 같은 축을 달리는 버스 노선은')._p, '준공영제를 운영하는 대전시의 시내버스 재정지원금은 2023년 1,150억 원으로 2019년 577억 원의 두 배에 가깝다(대전일보, 2024a).')
para(find('“링앤스포크 대전”으로 명명')._p, '노인에게는 트램을 타는 것 자체가 아니라 병원 · 복지관 · 시장에 닿는 것이 목적이므로, 지선의 효과는 트램역과 생활시설까지 걸리는 시간으로 함께 측정했다.')
# 1.3 연구 흐름 표
x = para(find('정적 분석에서는 버스와 트램이 시간표대로')._p, '두 분석에는 같은 데이터, 같은 정원, 같은 걷는 속도를 넣었다. 그래서 결과가 다르면 그 차이를 방법의 차이로 읽을 수 있고, 같은 방향이면 결론이 한 방법의 가정 때문에 나온 것이 아니라는 근거가 된다.')
t = table(x, [['단계', '내용'], ['정적 분석', '시간표대로 움직인다고 보고 감차 노선 · 대상 동 · 지선 설계, 정적 예측값'],
              ['SUMO 1안', '트램 개통, 버스는 현행대로. 실측 속도와 비교해 재현 확인'], ['SUMO 2안', '감차 14대 + 지선 2개. 1안과 같은 승객 · 도로 조건'],
              ['교차 검증', '정적 예측과 SUMO 결과(1안과 2안의 차이)를 대조해 맞은 것과 놓친 것 구분'], ['결론 · 개선안', '새 버스 없이 운영 가능한가, 보완할 시간대와 노선']])
caption(t, '연구 흐름')
# 2.1 데이터 표 '사용' 열, 0.7 m/s 근거
td = d.tables[2]; use = {'인구': '정적 · 동적', '버스 노선': '정적 · 동적', '버스 이용': '정적 · 동적', '버스 속도': '정적 · 동적', '버스 대수': '정적 · 동적', '버스 운행': '동적', '지하철': '정적 · 동적', '트램': '정적 · 동적', '도로': '정적 · 동적', '신호': '동적', '승용차': '동적', '검증': '비교만', '생활시설': '정적 · 동적', '분야': '사용'}
for tr in td._tbl.findall(qn('w:tr')):
    tc = copy.deepcopy(tr.findall(qn('w:tc'))[-1]); tr.append(tc)
td._tbl.find(qn('w:tblGrid')).append(copy.deepcopy(td._tbl.find(qn('w:tblGrid')).findall(qn('w:gridCol'))[-1]))
for row in td.rows: set_cell(row.cells[-1], use.get(row.cells[0].text.strip(), ''))
para(find('노인의 걷는 속도는 보행 신호 기준')._p, '0.7 m/s는 지팡이나 휠체어 같은 보행보조장치를 쓰는 보행자의 하위 15% 속도(0.70 m/s)에 해당하는 보수적 기준이며(한음 외, 2020), 15분 동안 걷는 거리는 실제 길로 630 m, 직선으로 약 485 m다.')
# 2.3.2 트램
para(find('45개 역 합은 하루 89,813명')._p, '보정 전 추정은 약 15만 5천 명이고, 89,813명은 기본계획의 2028년 예측(158,074명)보다 보수적이다. 이 추정값은 감차 계산에 쓰지 않았으므로 트램 예측이 빗나가도 감차 결론은 바뀌지 않는다.')
# 2.3.3 감차 합계 · 102번
tg = tbl_with('줄이는 버스'); add_row(tg, ['합계', '', '86 → 72대', '14', '', ''])
para(find('트램과 가장 길게 겹치는 102번')._p, '102번은 가장 붐비는 순간에 이미 1대 56.8명이 타고 있어 1분만 늘려도 정원을 넘는다.')
# 2.3.5 대상 동: 표 값은 20분 밖 노인
p89 = find('대상 동은 82개 행정동을'); p90 = find('산성동은 노인 7,205명 중')
for p in (p89, p90):
    for r in p.runs: r.text = r.text.replace('30분', '20분')
tdong = tbl_with('노인 인구'); c = tdong.rows[0].cells[2]; set_cell(c, c.text.replace('30분', '20분'))
para(p89._p, '이 20분 기준은 문제 정의의 30분보다 낮은 기준이어서 후보가 더 넓게 잡힌다.')
# 2.3.6 지선
para(find('트램 본선과 시간표를 맞추기 위해 두 지선')._p, '지선은 하루 18시간(05:30~23:30) 운행한다. 트램역 안에는 버스가 설 수 없으므로 역에서 가장 가까운 기존 정류장을 종점으로 삼고 새 정류장은 만들지 않았으며, 경로는 표준노드링크의 실제 진행 방향에 따라 갈 때와 올 때를 따로 그렸다.')
tj = tbl_with('석교 지선'); add_row(tj, ['연결하는 트램역', '보문산공원역', '버드내네거리역, 유천역'], at=2)
para(find('두 지선으로 트램역까지 빨라지는 노인은')._p, '효과는 집계구에서 정류장까지 걷고 4분을 기다려 지선을 타고 목적지까지 가는 시간을 지금 방법(걷기 또는 버스 한 번)과 비교해 구했고, 트램역 · 병원 · 복지관 · 전통시장 가운데 한 곳이라도 2분 넘게 빨라지면 "빨라지는 노인"으로 셌다. 석교동은 지금 트램역으로 바로 가는 버스가 없어 효과가 크고, 산성동은 북쪽이 이미 버스로 트램에 닿아 비율이 낮다. 새로 트램에 닿는 노인은 직선 485 m 도보권으로 센 값이어서 대상 동 표의 "못 감" 비율과는 기준이 다르다.')
# 2.4.1 1안 · 2안 차이 표
x = para(find('1안 결과는 현행 노선으로 돌린')._p, '1안과 2안은 아래 항목만 다르다. 교통카드 자료에는 아직 없는 지선 승객이 있을 수 없으므로, 정적 분석이 예측한 노인 이동을 2안에만 추가했다.')
t = table(x, [['항목', '1안 (트램 개통, 버스 현행)', '2안 (개편안)'], ['배차', '201번 8분, 106번 11분, 605번 11분, 706번 15분', '9분, 13분, 13분, 17분 + 지선 2개 8분'],
              ['하루 버스 운행', '6,528회', '7,025회 (감차 −47회, 지선 +544회)'], ['추가로 넣은 이동', '없음', '예측한 노인 이동 1,922회 (석교 1,226, 산성 696)'], ['지선을 탈 수 있는 승객', '–', '노약자는 종일, 일반 승객은 09~18시']])
caption(t, '1안과 2안의 차이')
# 2.4.3 기다림 행
tv = tbl_with('정적 분석 가정'); add_row(tv, ['기다림은 배차의 절반이다', '노약자가 기다린 시간의 중앙값 6.8분', '작게 봄'], at=len(tv.rows) - 1)
# 2.4.5
para(find('석교동 노약자의 트램 이용은 하루 8명에서')._p, '늘어난 인원의 대부분은 2안에 추가로 넣은 예측 이동이고, 교통카드에 있던 승객만 보면 증가는 20여 명에 그친다. 따라서 이 결과는 수요가 이만큼 생긴다는 뜻이 아니라, 지선이 이 정도의 이동을 트램까지 이어 줄 수 있다는 운영 가능성의 확인으로 읽어야 한다.')
tf = tbl_with('석교로 올 때'); add_row(tf, ['1대 최대 인원 / 만차', '14명 / 0회', '24명 / 0회', '12명 / 0회', '9명 / 0회'])
para(find('편도는 정차 · 신호 · 정체로 정적 분석보다')._p, '정적 분석에서 필요한 대수보다 여유를 두고 6대와 7대를 배정한 덕분이며, 중앙값이므로 정체가 심한 시간에는 간격이 더 벌어질 수 있다. 낮 09~16시에 일반 승객도 지선을 고를 수 있게 하자 이 시간의 지선 이용은 665명에서 1,344명으로 두 배가 되었다.')
para(find('버스 14대를 옮겨도 버스 승객은 0.04%')._p, '같은 승객의 이동 시간은 중앙값 +0.0분으로 같았고, 정원이 꽉 찬 버스 운행은 1,491회에서 1,519회로 28회 늘었다. 40분 넘게 기다리다 포기한 승객은 하루 958명 늘었는데, 이는 배차를 늘린 노선의 문제와 이어진다.')
para(find('배차를 늘린 노선에서 기다리다 다른 길을 찾은 사람이 48%')._p, '노선별로는 106번 +243명, 605번 +119명, 201번 +72명, 706번 −16명이었고, 네 노선을 탄 사람은 41,058명에서 38,249명으로 6.8% 줄었다. 감차 노선 승객이 트램으로 옮겨 타는 효과는 넣지 않았으므로 가장 나쁜 경우에 가까운 값이다.')
# 2.4.6 비교 표 범위 · 정의
tc_ = tbl_with('정적 분석 예측')
for row in tc_.rows:
    for cell in row.cells:
        tx = cell.text
        if '36 → 619명' in tx: set_cell(cell, tx.replace('(같은 범위)', '(추가로 넣은 이동 563명 포함)'))
        elif tx.strip() == '못 타는 사람 0.8%': set_cell(cell, '못 타는 사람 0.8% (오전)')
        elif tx.strip() == '못 타는 사람 2.0%': set_cell(cell, '못 타는 사람 2.0% (하루)')
para(find('정적 예측은 방향은 대부분 맞았으나')._p, 'SUMO의 "못 타는 사람"은 감차 노선에서 40분 넘게 기다리다 포기한 승객의 증가분을 1안의 감차 노선 탑승 인원으로 나눈 값이다. 정적 분석은 오전 승객만 계산해 106번의 퇴근 시간 몰림을 보지 못했으며, 정적 분석만 했다면 발견하지 못했을 이 문제를 찾은 것이 두 방법을 함께 쓴 의미다.')
# 3.1 목적별 답
x = para(find('셋째, 감차 노선에서는 기다리다 다른 길을')._p, '1.2절에서 세운 세 가지 목적에 대한 답은 다음과 같다.')
t = table(x, [['확인하려던 것', '결과', '답'],
              ['1. 새 버스 없이 지선을 운영할 수 있는가', '감차한 14대로 지선 2개 운영. 네 방향 간격 중앙값 8분, 하루 1,754명, 만차 0회. 대전 전체 버스 승객 −0.04%, 트램 +1.0%', '가능하다'],
              ['2. 지선이 트램에서 먼 노인을 트램까지 잇는가', '정적 분석에서 트램역까지 빨라지는 노인 8,418명, 처음 닿는 노인 878명. SUMO에서도 추가로 넣은 노인 이동이 지선을 거쳐 트램까지 이어짐', '이어 준다. 실제 수요의 크기는 시범 운행으로 확인'],
              ['3. 감차 노선의 불편은 받아들일 만한가', '오전만 보면 못 타는 사람 0.8%, 하루 전체로는 다른 길을 찾은 승객이 48% 늘고 106번 퇴근 시간에 몰림', '퇴근 시간 보완이 필요하다']])
caption(t, '세 가지 연구 목적에 대한 답')
# 3.2 개선안 ① 보충, 한계 행 · 영향 열, 향후 과제
tl = tbl_with('개선 방안')
c = tl.rows[1].cells[1]; append_text(c.paragraphs[-1], ' 원래 배차로 돌아가려면 이 시간에 버스가 최대 4대 더 필요하므로, 예비차와 노약자 이동이 줄어드는 저녁 시간의 지선 차량을 돌려쓰는 운영 계획을 함께 세운다.')
for vals in [['노인만의 이동 자료가 없어 2안에 넣은 1,922회도 예측값', '노인 통행 조사, 시범 운행'], ['생활시설에 병원급 · 복지관 · 전통시장만 포함 (의원 · 경로당 빠짐)', '의원 · 경로당 위치 추가'],
             ['2안에서 일반 승객은 09~18시에만 지선 선택', '하루 전체로 넓혀 재실행'], ['실행이 08시에 한 번 멈춰 이어 돌렸고 이른 아침 승객 기록 일부가 빠짐', '끊김 없이 재실행']]:
    add_row(tl, vals)
imp = {'승용차만': '차 속도가 실측보다 1.4~1.6배 빨라 실제 도로는 더 막힐 수 있음', '교차로 교착': '지연의 절대값은 경향으로만 볼 수 있음', '걸어서 옮겨 타는': '승객의 대응과 걷는 시간이 실제보다 좁게 반영됨',
       '경사': '언덕이 많은 석교 · 산성의 접근 시간이 실제보다 짧게 나옴', '현실화 계수': '트램 이용객은 범위로만 볼 수 있음', '1,922회': '트램 이용 증가는 수요의 크기가 아니라 운영 가능성을 뜻함',
       '의원': '노인이 자주 가는 곳이 빠짐', '09~18시에만': '그 밖의 시간은 지선 이용이 적게 나옴', '08시에 한 번': '이른 아침의 결과는 해석에서 제외', '한계': '결과에 주는 영향'}
for tr in tl._tbl.findall(qn('w:tr')): tr.findall(qn('w:tc'))[-1].addnext(copy.deepcopy(tr.findall(qn('w:tc'))[-1]))
tl._tbl.find(qn('w:tblGrid')).append(copy.deepcopy(tl._tbl.find(qn('w:tblGrid')).findall(qn('w:gridCol'))[-1]))
for row in tl.rows:
    k = next((v for key, v in imp.items() if key in row.cells[0].text), '')
    set_cell(row.cells[2], k)
x = para(tl._tbl, '향후 과제의 순서는 다음과 같다. 첫째, 개선안을 넣어 SUMO를 다시 실행하고 효과를 확인한다. 둘째, 지선을 시범 운행해 실제 이용 인원을 재고, 결과에 따라 배차 조정이나 DRT 전환을 판단한다. 이때 지선 시간표를 트램에 맞추고 환승 안내와 할인을 함께 적용해 노약자의 환승 부담을 줄인다. 셋째, 노인 절반 이상이 30분 밖에 있는 나머지 동으로 같은 방법을 넓힌다.')
# 3.3 정성적 성과
x = head(x, '정성적 성과', 2)
for s in ['설계 도구. 철도, 버스, 노인 인구, 생활시설을 한 화면에 겹쳐 보는 대전 가상맵을 만들어 대상 동과 감차 노선을 같은 기준으로 비교할 수 있게 했다.',
          '검증 절차. 같은 데이터를 두 방법에 넣고 항목별로 대조해, 정적 분석이 놓친 퇴근 시간의 몰림을 찾아 개선안으로 연결했다.',
          '정책 대안. 재정 부담이 큰 증차 대신, 트램 개통으로 줄일 여지가 생기는 버스를 재배치하는 방식이 운영 가능함을 보였다.',
          '운영 기준. 노인을 위한 지선은 출퇴근이 아니라 낮 시간을 중심으로 운영해야 한다는 근거를 얻었다.']:
    x = para(x, s)
# 3.4 지선과 DRT 비교
x = head(x, '지선과 DRT 비교', 2)
x = para(x, '최종 발표에서, 노인이 많은 대전에서는 버스를 노선으로 돌리는 것보다 수요응답형 교통(DRT)이 더 경제적일 수 있다는 지적을 받았다. DRT는 이동 수요가 적고 흩어져 노선버스의 효율이 떨어지는 지역을 보완하는 수단이므로(머니투데이, 2025), 답은 수요가 얼마나 모여 있는지에 달려 있다. 해외 연구의 두 기준에 2안 결과를 대입했다.')
t = table(x, [['기준', '문헌의 값', '본 연구의 지선', '해석'],
              ['차량 1대가 1시간에 태우는 승객', 'DRT 3명 미만, 교외 고정 노선 약 10명 (Volinski, 2019)', '7.5명 (1,754명 / 13대 / 18시간)', '같은 승객을 DRT로 태우려면 33대 이상 필요'],
              ['1시간에 1 km²에서 생기는 승객', '3.9명 미만이면 DRT가 유리 (Gonzales 외, 2021)', '석교 13.5명, 산성 6.5명', '고정 노선이 유리한 구간']])
x = caption(t, '두 기준으로 본 고정 지선과 DRT (면적은 지선에서 직선 485 m 안을 석교 4.7 km², 산성 5.2 km²로 어림, 두 문헌 모두 미국 사례)')
for s in ['본 지선은 줄인 버스와 기사를 옮겨 쓰므로 새 차량이 들지 않지만, DRT는 차량이 작더라도 더 많은 차량과 기사, 호출 플랫폼이 새로 필요하다. 따라서 수요가 모이는 석교 · 산성 축에서는 고정 지선이 유리할 가능성이 크다.',
          '다만 이 결론은 이용 인원에 달려 있다. 두 기준을 거꾸로 적용하면 두 지선의 이용이 합쳐서 하루 약 700명(3명 × 13대 × 18시간 = 702명, 밀도 기준 역산 689명)보다 적을 때 DRT가 유리해진다. 2안의 1,754명에는 예측 이동이 섞여 있으므로, 시범 운행에서 실제 이용이 이 수준에 못 미치면 DRT로 바꾸는 것이 맞다.',
          'DRT가 처음부터 더 알맞은 곳도 있다. 산성 지선으로도 트램에 닿지 못하는 산성동 외곽 마을의 노인 346명, 트램역에서 10 km 넘게 떨어져 있고 노인의 71%가 걷기나 버스 한 번으로 트램에 가지 못하는 기성동, 노약자의 이동이 크게 줄어드는 저녁과 심야 시간대다.',
          '정리하면 수요가 모이는 축은 고정 지선, 수요가 적고 흩어진 지역과 시간대는 DRT로 나누어 맡기는 혼합 운영이 타당하다. 위 계산은 어림이며, 대전시가 2025년 10월 국제회의복합지구에서 운행을 시작한 DRT "꿈씨버스"(헤럴드경제, 2025)의 운영 자료로 실제 비용을 비교하는 일은 후속 과제로 남긴다.']:
    x = para(x, s)
# 팀원별 역할 (참고 문헌 앞)
ref = find('참고 문헌', 'Heading 1')
x = head(ref._p.getprevious(), '팀원별 역할', 1)
x = para(x, '설계안은 팀 회의에서 함께 결정했고, 담당 업무는 다음과 같이 나누었다.')
t = table(x, [['팀원', '담당 업무'],
              ['김지환', '버스 노선 · 정류장 데이터 검증, 감차 노선과 지선 초안 설계, 지선과 트램의 시간표 · 전환 수요(OD) 계산, 대전 하루 승용차 통행량 산출, SUMO 운행 시간 검증, 중간 회의록 작성, 최종 발표'],
              ['도현종', '사업체 종사자와 교통카드 OD 데이터 정리, 2호선 기본계획 자료 확보, 정적 분석 정리(감차 대수와 지선 노선안), SUMO 노선 · 정류장 검수, 발표 자료 제작과 수치 대조'],
              ['임서윤', '생활시설 데이터 구축, 새로 트램에 닿는 노인과 감차로 불편해지는 인구 산정, 대상 동 대체안 분석, SUMO 정류장 검수(노선 88개)와 실행 경고 점검, 발표 자료 제작(동적 분석)'],
              ['정헌욱', '데이터 통합과 대전 가상맵 구축, 트램 이용 추정, 감차 노선 계산, 지선 노선 설계와 검수, SUMO 시뮬레이션 구축과 실행(1안 · 2안), 발표 자료 제작']])
# 참고 문헌 추가
p_r = find('역세권 범위 설정 연구 (2012)')
for r in p_r.runs[1:]: r._r.getparent().remove(r._r)
p_r.runs[0].text = '전상민, 정성봉, 김시곤, 조항웅 (2012). 역세권 세분화를 통한 도시철도 수요예측 개선에 관한 연구. 대한토목학회논문집, 32(6D), 673–678.'
x = para(p_r._p, '한음, 조혜림, 문성철, 윤성범, 박순용 (2020). 노인보호구역 보행자녹색시간 산정을 위한 보행속도 기준 개선. 한국ITS학회논문지, 19(4), 45–54. doi:10.12815/kits.2020.19.4.45')
x = find('데이터: 통계청 SGIS')._p.getprevious()
for s in ['Gonzales, E. J., Christofa, E., & Sipetas, C. (2021). Flexible Transit Services (Report No. 21-020). Massachusetts Department of Transportation.',
          'Lopez, P. A., et al. (2018). Microscopic Traffic Simulation using SUMO. IEEE International Conference on Intelligent Transportation Systems (ITSC), 2575–2582.',
          'Volinski, J. (2019). Microtransit or General Public Demand–Response Transit Services: State of the Practice (TCRP Synthesis 141). National Academies Press. doi:10.17226/25414',
          '대전일보 (2024a). 노인 버스 무료화 이어 어린이 무료화까지…대전 대중교통 재정 악화 우려. 2024. 9. 4.',
          '대전일보 (2024b). 대전 시내버스 회사 매각하는 사모펀드…공공성 우려 목소리. 2024. 10. 24.',
          '더팩트 (2024). 우이신설선 기재부 민투심 통과…서울시, 새 사업자와 돌파구. 2024. 12. 17.',
          '머니투데이 (2025). "버스도 택시처럼 부른다"…국토부, 수요응답형교통 가이드라인 배포. 2025. 12. 30.',
          '헤럴드경제 (2025). 대전에 콜버스 등장..국제회의복합지구에 DRT 본격 운행. 2025. 10. 10.']:
    x = para(x, s, BODY)
d.save(OUT); print('ok')
