# 그림 번호("그림 N.")를 붙이고, 세로로 긴 그림은 작게 줄여 글 옆에 놓음(테두리 없는 2칸 표: 왼쪽 글 · 오른쪽 그림+설명)
# 실행: python3 ppt/figures_layout.py <입력.docx> <출력.docx>
import sys
from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
IN, OUT = sys.argv[1:3]
d = Document(IN)
WP = '{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
def is_img(e): return e is not None and e.tag == qn('w:p') and e.find('.//' + WP + 'inline') is not None
def text(e): return ''.join(x.text or '' for x in e.iter(qn('w:t')))
def is_cap(e): return e is not None and e.tag == qn('w:p') and Paragraph(e, d).style.name == 'Caption' and not text(e).startswith('표 ')
def scale(img_p, width_cm):
    for inl in img_p.iter(WP + 'inline'):
        ext = inl.find(WP + 'extent'); cx, cy = int(ext.get('cx')), int(ext.get('cy'))
        ncx = int(Cm(width_cm)); ncy = int(cy * ncx / cx)
        ext.set('cx', str(ncx)); ext.set('cy', str(ncy))
        for e in inl.iter(A + 'ext'): e.set('cx', str(ncx)); e.set('cy', str(ncy))
def set_cap(cap, n, new=None):
    t = new or text(cap).replace('\t', ' ').strip()
    rs = cap.findall(qn('w:r'))
    for r in rs[1:]: cap.remove(r)
    for c in list(rs[0]):
        if c.tag != qn('w:rPr'): rs[0].remove(c)
    x = OxmlElement('w:t'); x.text = f'그림 {n}. {t}'; x.set(qn('xml:space'), 'preserve'); rs[0].append(x)
    p = Paragraph(cap, d); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs: r.font.size = Pt(9); r.font.bold = True
def side_by_side(text_els, img_p, cap, img_cm=7.0, total_cm=16.0):
    t = d.add_table(rows=1, cols=2)._tbl
    pr = t.tblPr
    b = OxmlElement('w:tblBorders')
    for s in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement('w:' + s); e.set(qn('w:val'), 'nil'); b.append(e)
    pr.append(b)
    lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); pr.append(lay)
    tw = [int((total_cm - img_cm - 0.4) * 567), int((img_cm + 0.4) * 567)]
    for g, w in zip(t.find(qn('w:tblGrid')).findall(qn('w:gridCol')), tw): g.set(qn('w:w'), str(w))
    cells = t.findall('.//' + qn('w:tc'))
    for tc, w in zip(cells, tw):
        tp = tc.get_or_add_tcPr(); W = OxmlElement('w:tcW'); W.set(qn('w:w'), str(w)); W.set(qn('w:type'), 'dxa'); tp.append(W)
        va = OxmlElement('w:vAlign'); va.set(qn('w:val'), 'center'); tp.append(va)
    anchor = text_els[0]
    anchor.addprevious(t)
    left, right = cells
    for p in left.findall(qn('w:p')) + right.findall(qn('w:p')): p.getparent().remove(p)
    for e in text_els: left.append(e)
    scale(img_p, img_cm); right.append(img_p); right.append(cap)
    Paragraph(img_p, d).alignment = WD_ALIGN_PARAGRAPH.CENTER
# 글 옆에 놓을 그림: 설명 글 앞부분 → (함께 둘 본문 문단 시작 글들)
SIDE = {'동별 · 버스를 타도 트램역까지': ['30분 넘는 노인 66,518명은'],
        '배차를 늘린 노선에 오전 승객을': ['감차 후에도 승객이 탈 수 있는지'],
        '지선 2개 (대전 전체)': ['효과는 집계구에서 정류장까지'],
        '트램을 탄 석교동 · 산성동 노약자': ['석교동 노약자의 트램 이용은', '늘어난 인원의 대부분은'],
        '버스를 기다리다 다른 길을 다시 찾은': ['배차를 늘린 노선에서 기다리다', '노선별로는 106번']}
body = d.element.body
figs = []
for e in list(body):
    if is_img(e) and is_cap(e.getnext()): figs.append((e, e.getnext()))
for n, (img, cap) in enumerate(figs, 1):
    c = text(cap)
    set_cap(cap, n, '석교동 지선(왼쪽)과 산성동 지선(오른쪽)' if c.startswith('석교동 지선') else None)
    k = next((k for k in SIDE if c.startswith(k)), None)
    if not k: continue
    els = [p._p for s in SIDE[k] for p in d.paragraphs if p.text.startswith(s)][:len(SIDE[k])]
    assert len(els) == len(SIDE[k]), (k, SIDE[k])
    side_by_side(els, img, cap)
d.save(OUT); print('그림', len(figs))
