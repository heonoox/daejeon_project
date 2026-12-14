# 사용자가 보낸 보고서(표지 · 목차 · 머리말 등은 손대지 않음)의 본문(서론부터 끝)만 새 본문으로 바꿈
# 실행: python3 ppt/apply_body.py <사용자.docx> <새본문.docx> <출력.docx>  → 그 뒤 ppt/fix_toc.py로 목차 쪽번호
import sys, copy, io
from docx import Document
from docx.oxml.ns import qn
USER, NEW, OUT = sys.argv[1:4]
u, n = Document(USER), Document(NEW)
def body_from(doc):  # '서론' 제목 1부터 sectPr 전까지
    els = list(doc.element.body)
    p = next(p for p in doc.paragraphs if p.style.name == 'Heading 1' and p.text.strip() == '서론')
    return els, els.index(p._p)
uel, ui = body_from(u); nel, ni = body_from(n)
for e in uel[ui:]:
    if e.tag != qn('w:sectPr'): u.element.body.remove(e)
sect = u.element.body[-1]; assert sect.tag == qn('w:sectPr')
img = {}
for e in nel[ni:]:
    if e.tag == qn('w:sectPr'): continue
    e = copy.deepcopy(e)
    for b in e.iter(qn('a:blip')):
        rid = b.get(qn('r:embed'))
        if rid not in img: img[rid], _ = u.part.get_or_add_image(io.BytesIO(n.part.related_parts[rid].blob))
        b.set(qn('r:embed'), img[rid])
    sect.addprevious(e)
u.save(OUT)
# 표지 · 목차 부분이 그대로인지 확인
from lxml import etree
before = [etree.tostring(e) for e in list(Document(USER).element.body)[:ui]]
after = [etree.tostring(e) for e in list(Document(OUT).element.body)[:ui]]
assert before == after, '표지 바뀜'
print('본문 교체 완료, 표지 · 목차 그대로', len(Document(OUT).inline_shapes))
