# 표지 뒤 본문 · 표 · 그림 설명 · 머리말/꼬리말 글꼴을 본문 글꼴(KoPubWorld돋움체_Pro Light)로 통일. 표지와 제목 스타일은 그대로.
# 실행: python3 ppt/unify_fonts.py <입력.docx> <출력.docx>
import sys
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
F = 'KoPubWorld돋움체_Pro Light'
HEAD = {'1', '2', '3', '4', 'TOC'}  # 제목 스타일 글꼴(1단계 Bold 등)은 스타일 그대로
def setf(r):
    rPr = r.find(qn('w:rPr'))
    if rPr is None: rPr = OxmlElement('w:rPr'); r.insert(0, rPr)
    f = rPr.find(qn('w:rFonts'))
    if f is None: f = OxmlElement('w:rFonts'); rPr.insert(0, f)
    for k in list(f.attrib): del f.attrib[k]
    for a in ('ascii', 'eastAsia', 'hAnsi', 'cs'): f.set(qn('w:' + a), F)
d = Document(sys.argv[1]); body = d.element.body
sdt = body.find(qn('w:sdt')); after = False; n = 0
for e in body:
    if e is sdt: after = True; continue  # 목차는 목차 스타일(KoPub) 그대로
    if not after: continue
    for p in e.iter(qn('w:p')):
        st = p.find(qn('w:pPr') + '/' + qn('w:pStyle'))
        if st is not None and st.get(qn('w:val')) in HEAD: continue
        for r in p.findall(qn('w:r')) + p.findall(qn('w:hyperlink') + '/' + qn('w:r')): setf(r); n += 1
hf = d.sections[0]  # 표지 구역: 첫 쪽(표지) 머리말은 그대로, 기본 머리말/꼬리말(본문 쪽)만
for part in (hf.header, hf.footer):
    for r in part._element.iter(qn('w:r')): setf(r); n += 1
    for fo in part._element.iter(qn('w:rFonts')):  # 문단 기호 글꼴도
        for k in list(fo.attrib): del fo.attrib[k]
        for a in ('ascii', 'eastAsia', 'hAnsi', 'cs'): fo.set(qn('w:' + a), F)
d.save(sys.argv[2]); print('runs', n)
