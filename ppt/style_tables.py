# 본문 표를 통합본 모양으로: 위 · 아래 굵은 선, 행 사이 옅은 선, 세로선 없음, 머리 행 옅은 회청색 · 굵게,
# 표 위에 "표 N. 제목", 숫자 표는 가운데 정렬, 선정 행 강조. 표지 표 2개는 건드리지 않음.
# 실행: python3 ppt/style_tables.py <입력.docx> <출력.docx>
import sys, copy
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
IN, OUT = sys.argv[1:3]
d = Document(IN)
W = lambda tag, **a: (lambda e: ([e.set(qn('w:' + k), v) for k, v in a.items()], e)[1])(OxmlElement('w:' + tag))
TITLE = [  # (머리 행 첫 칸에 들어 있는 글, 표 제목)
 ('단계', '연구 흐름'), ('인구', '주요 사용 데이터'), ('기준|문헌의 값', '두 기준으로 본 고정 지선과 DRT'), ('기준', '기준별 역까지 먼 노인'), ('경전철', '경전철의 예측 대비 실적'),
 ('노선', '감차 노선과 확보한 버스'), ('05~12시', '오전(05~12시) 버스를 타지 못한 승객'), ('동', '대상 동 후보와 선정 결과'),
 ('구분|석교 지선', '지선 2개의 설계와 정적 분석 효과'), ('항목|1안 (트램', '1안과 2안의 차이'), ('정적 분석 가정', '정적 분석의 가정과 1안 결과'),
 ('구분|석교로', '지선 운영 결과(2안 결과)'), ('항목|1안 결과', '감차 노선의 불편'),
 ('항목|정적 분석 예측', '정적 분석의 예측과 2안 결과 비교'), ('확인하려던 것', '세 가지 연구 목적에 대한 답'),
 ('한계', '분석의 한계와 개선 방안'), ('팀원', '팀원별 담당 업무')]
OLD_CAP = {'연구 흐름', '1안과 2안의 차이', '세 가지 연구 목적에 대한 답'}
cap_proto = next(p for p in d.paragraphs if p.style.name == 'Caption')
def key(t): return '|'.join(c.text.strip() for c in t.rows[0].cells[:2])
def title_of(t):
    if len(t.rows) > 1 and len(t.columns) > 1 and t.rows[1].cells[1].text.strip() == '6,528회': return '대전 전체 교통 지표'
    k = key(t)
    for pat, name in TITLE:
        a, _, b = pat.partition('|')
        if k.startswith(a) and (not b or (k + '|').split('|')[1].startswith(b)): return name
def set_borders(t):
    pr = t._tbl.tblPr
    for x in pr.findall(qn('w:tblBorders')) + pr.findall(qn('w:tblStyle')): pr.remove(x)
    b = W('tblBorders')
    for side, sz, col in (('top', '12', '333333'), ('left', '0', 'auto'), ('bottom', '12', '333333'), ('right', '0', 'auto'), ('insideH', '4', 'D0D5DB'), ('insideV', '0', 'auto')):
        b.append(W(side, val='single' if sz != '0' else 'nil', sz=sz, space='0', color=col))
    pr.append(b)
    for tc in t._tbl.iter(qn('w:tc')):  # 셀 단위 테두리 · 음영 지움(표 전체 규칙만 쓰게)
        tp = tc.get_or_add_tcPr()
        for x in tp.findall(qn('w:tcBorders')) + tp.findall(qn('w:shd')): tp.remove(x)
def shade(cell, fill):
    tp = cell._tc.get_or_add_tcPr(); tp.append(W('shd', val='clear', color='auto', fill=fill))
def style_text(t, center):
    for i, row in enumerate(t.rows):
        for j, cell in enumerate(row.cells):
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (center and j > 0) or (i == 0 and center) else WD_ALIGN_PARAGRAPH.LEFT
                pf = p.paragraph_format; pf.space_before = Pt(2); pf.space_after = Pt(2); pf.first_line_indent = Pt(0); pf.left_indent = Pt(0)
                for r in p.runs:
                    r.font.size = Pt(9)
                    if i == 0: r.font.bold = True
        if i == 0:
            for c in row.cells: shade(c, 'E8EDF2')
            trp = row._tr.get_or_add_trPr(); trp.append(W('tblHeader'))
def add_title(t, n, name):
    e = copy.deepcopy(cap_proto._p)
    for r in e.findall(qn('w:r')): e.remove(r)
    for x in e.iter(qn('w:fldSimple')): x.getparent().remove(x)
    t._tbl.addprevious(e)
    from docx.text.paragraph import Paragraph
    p = Paragraph(e, cap_proto._parent); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.keep_with_next = True; r = p.add_run(f'표 {n}. {name}'); r.font.bold = True; r.font.size = Pt(9.5); r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
def fit_widths(t, total=9000):  # 열 너비를 글 길이에 맞춰 나눔(최소 · 최대 제한)
    n = len(t.columns)
    wt = [min(30, max(5, len(t.rows[0].cells[j].text), 1.3 * sum(len(r.cells[j].text) for r in t.rows[1:]) / max(1, len(t.rows) - 1))) for j in range(n)]
    ws = [int(total * w / sum(wt)) for w in wt]
    grid = t._tbl.find(qn('w:tblGrid'))
    for g, w in zip(grid.findall(qn('w:gridCol')), ws): g.set(qn('w:w'), str(w))
    pr = t._tbl.tblPr
    for x in pr.findall(qn('w:tblW')) + pr.findall(qn('w:tblLayout')): pr.remove(x)
    pr.append(W('tblW', w=str(total), type='dxa')); pr.append(W('tblLayout', type='fixed'))
    for row in t.rows:
        for tc, w in zip(row._tr.findall(qn('w:tc')), ws):
            tp = tc.get_or_add_tcPr()
            for x in tp.findall(qn('w:tcW')): tp.remove(x)
            tp.insert(0, W('tcW', w=str(w), type='dxa'))
body_tables = [t for t in d.tables if title_of(t)]
for n, t in enumerate(body_tables, 1):
    name = title_of(t)
    if name == '대전 전체 교통 지표' and not t.rows[1].cells[0].text.strip():  # 비어 있던 항목 열 채움
        labels = ['항목', '하루 버스 운행', '버스를 탄 사람', '트램을 탄 사람', '지하철을 탄 사람', '10분 넘게 늦은 도착 (08시 / 17시)', '감차 노선 · 지선 도로의 차 속도', '40분 넘게 기다려 포기한 승객']
        for row, v in zip(t.rows, labels):
            c = row.cells[0]; p = c.paragraphs[0]
            if p.runs: p.runs[0].text = v
            else: p.add_run(v)
    if name == '주요 사용 데이터' and t.rows[0].cells[0].text.strip() != '분야':  # 머리 행이 없으면 추가
        tr = copy.deepcopy(t.rows[0]._tr); t.rows[0]._tr.addprevious(tr)
        for c, v in zip(t.rows[0].cells, ['분야', '데이터', '출처', '사용']):
            for q in c.paragraphs[1:]: q._p.getparent().remove(q._p)
            rs = c.paragraphs[0].runs; rs[0].text = v
            for x in rs[1:]: x._r.getparent().remove(x._r)
    set_borders(t); fit_widths(t)
    avg = sum(len(c.text) for row in t.rows[1:] for c in row.cells[1:]) / max(1, sum(1 for row in t.rows[1:] for c in row.cells[1:]))
    style_text(t, center=avg < 16)
    add_title(t, n, name)
    nxt = t._tbl.getnext()  # 표 뒤에 붙어 있던 옛 캡션 정리
    if nxt is not None and nxt.tag == qn('w:p'):
        txt = ''.join(x.text or '' for x in nxt.iter(qn('w:t')))
        if txt.strip() in OLD_CAP: nxt.getparent().remove(nxt)
        elif txt.startswith('두 기준으로 본 고정 지선과 DRT ('):  # 표 아래 각주로
            for r in nxt.findall(qn('w:r'))[1:]: nxt.remove(r)
            first = nxt.findall(qn('w:r'))[0]; first.find(qn('w:t')).text = txt[txt.index('(') + 1:].rstrip(')') + '.'
    if name == '대상 동 후보와 선정 결과':
        for row in t.rows[1:]:
            if row.cells[-1].text.strip() == '선정':
                for c in row.cells:
                    shade(c, 'EEF3F8')
                    for r in c.paragraphs[0].runs: r.font.bold = True
    if name == '감차 노선과 확보한 버스':
        for c in t.rows[-1].cells:
            for r in c.paragraphs[0].runs: r.font.bold = True
d.save(OUT); print(len(body_tables), '개 표 정리')
