# 그림 번호("그림 N.")를 붙이고, 세로로 긴 그림은 작게 줄여 글 옆에 띄움(글 감싸기 틀, 표 안 씀)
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
_ID = [9000]
def side_by_side(text_els, img_p, cap, img_cm=7.0):
    # 그림+설명을 테두리 없는 글상자 하나에 넣어 첫 문단 안에 띄움(오른쪽, 네모 감싸기) → 글이 그림 옆으로 흐름. 표 안 씀.
    from lxml import etree
    scale(img_p, img_cm)
    ext = img_p.find('.//' + WP + 'extent'); w, h = int(ext.get('cx')), int(ext.get('cy'))
    H = h + int(Cm(1.7))  # 설명 두 줄까지
    _ID[0] += 1
    NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
          'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
          'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
          'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"')
    xml = f'''<w:r {NS}><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing>
<wp:anchor distT="0" distB="72000" distL="180000" distR="0" simplePos="0" relativeHeight="{_ID[0]}" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="0">
<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="margin"><wp:align>right</wp:align></wp:positionH>
<wp:positionV relativeFrom="paragraph"><wp:posOffset>0</wp:posOffset></wp:positionV>
<wp:extent cx="{w}" cy="{H}"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapSquare wrapText="bothSides"/>
<wp:docPr id="{_ID[0]}" name="그림 상자 {_ID[0]}"/><wp:cNvGraphicFramePr/>
<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"><wps:wsp><wps:cNvSpPr txBox="1"/>
<wps:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{w}" cy="{H}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></wps:spPr>
<wps:txbx><w:txbxContent/></wps:txbx><wps:bodyPr rot="0" wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t"><a:noAutofit/></wps:bodyPr>
</wps:wsp></a:graphicData></a:graphic></wp:anchor></w:drawing></mc:Choice></mc:AlternateContent></w:r>'''
    run = etree.fromstring(xml)
    box = run.find('.//' + qn('w:txbxContent'))
    for p in (img_p, cap):
        p.getparent().remove(p); box.append(p)
        pPr = p.find(qn('w:pPr'))
        if pPr is not None:
            for x in pPr.findall(qn('w:ind')) + pPr.findall(qn('w:framePr')): pPr.remove(x)
    Paragraph(img_p, d).alignment = WD_ALIGN_PARAGRAPH.CENTER
    first = text_els[0]
    prev = first.getprevious()
    if prev is not None and prev.tag == qn('w:tbl'):  # 표 바로 뒤 문단이면 빈 문단 하나(1pt) 끼움: LibreOffice가 앞 표를 그림 옆으로 좁히는 것 방지
        first.addprevious(etree.fromstring('<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr></w:p>'))
    pPr = first.find(qn('w:pPr'))
    (pPr.addnext(run) if pPr is not None else first.insert(0, run))
    for e in text_els[1:]:  # 같이 둘 다음 문단이 떨어져 있으면 첫 문단 바로 뒤로
        if first.getnext() is not e: first.addnext(e); first = e
        else: first = e
    # 그림 설명 글이 끝나면 그림 아래로 내려감(줄 바꿈 clear=all) → 다음 문단·표는 그림 옆으로 번지지 않음
    first.append(etree.fromstring('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:br w:type="textWrapping" w:clear="all"/></w:r>'))
# 글 옆에 놓을 그림: 설명 글 앞부분 → (함께 둘 본문 문단 시작 글들)
# 설명 글이 그림 높이만큼 되는 것만 옆에 둠(짧은 글 옆 그림은 원래대로 가운데)
SIDE = {'지선 2개 (대전 전체)': ['효과는 집계구에서 정류장까지', '편도 시간 = 도로 길이'],
        '트램을 탄 석교동 · 산성동 노약자': ['석교동 노약자의 트램 이용은', '늘어난 인원의 대부분은'],
        '버스를 기다리다 다른 길을 다시 찾은': ['노선별로는 106번']}
SIZE = {'지선 2개 (대전 전체)': 6.0}  # 설명 글 높이에 맞춤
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
    side_by_side(els, img, cap, SIZE.get(k, 7.0))
d.save(OUT); print('그림', len(figs))
