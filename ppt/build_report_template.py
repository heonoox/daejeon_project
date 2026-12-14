# 받은 보고서 양식(ppt/보고서_img/보고서_양식_원본.docx)에 같은 보고서 본문을 채움 → ppt/링앤스포크_대전_분석보고서_양식.docx
# 양식의 표지 · 목차(TOC 필드) · 머리말/꼬리말 · 제목 자동 번호(1. / 1.1 / 1.1.1.)를 그대로 쓰고, 양식의 예시 본문만 지운다.
# 본문: ppt/보고서_본문.md를 pandoc으로 docx로 바꾼 뒤 문단 · 표 · 그림을 양식에 옮기고 스타일을 양식 것으로 바꾼다.
import re, subprocess, copy, io, os, tempfile
from docx import Document
from docx.shared import Pt, Cm
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
TPL, OUT = 'ppt/보고서_img/보고서_양식_원본.docx', 'ppt/링앤스포크_대전_분석보고서_양식.docx'
TITLE, SUB = '링앤스포크 대전 분석 보고서', '트램 2호선 개통에 맞춘 버스 감차와 노인 지선 개편안'
INFO = {'제출일': '2026. 12. 14', '전공': '', '과목': '스마트시티 문제해결', '학번': '', '담당교수': '', '이름': '8조 팔팔한도시 (김지환 · 도현종 · 임서윤 · 정헌욱)'}
HEADER = ('스마트시티 문제해결', TITLE, '8조 팔팔한도시')

# 1. 본문 마크다운: 표지 · 목차 부분 빼고, 양식이 번호를 붙이므로 손으로 쓴 번호를 지움, 목록은 글머리 문자로(양식에 목록 번호 정의가 없음)
md = open('ppt/보고서_본문.md').read()
md = md[md.index('# 들어가며'):]
demote = lambda t: re.sub(r'^(#{1,5}) ', r'#\1 ', t, flags=re.M)
md += ('\n\n# 부록 A. 예상 질문과 답변\n\n' + demote(open('ppt/예상질문_답변.md').read().split('\n', 1)[1]) +
       '\n\n# 부록 B. 분석 질문 · 답변 기록\n\n분석 과정에서 나온 질문과 답을 번호 순서대로 그대로 실었다(`ppt/정적분석_질문답변_1204.md`). 앞쪽 기록에는 이후에 고친 숫자가 있으므로, 최종 값은 본문을 기준으로 한다.\n\n'
       + demote(open('ppt/정적분석_질문답변_1204.md').read().split('\n', 1)[1]))
md = re.sub(r'^(#{1,4}) (?:\d+\. |\d+\) |\(\d+\) )', r'\1 ', md, flags=re.M)      # 1. / 1) / (1) 번호 제거
md = re.sub(r'^(#{1,4}) 부록 ([AB])\. ', r'\1 부록 \2 · ', md, flags=re.M)
md = re.sub(r'^(\s*)[-*] ', lambda m: m.group(1) + '• ', md, flags=re.M)               # 글머리 목록 → 문단
md = re.sub(r'^(\s*)(\d+)\. ', r'\1\2\\) ', md, flags=re.M)                            # 번호 목록 → 문단
md = re.sub(r'\n(\s*(?:• |\d+\\\) ))', r'\n\n\1', md)                                    # 줄마다 따로 문단
md = re.sub(r'^#{5,} ', '#### ', md, flags=re.M)                                        # 양식 제목은 4단계까지
tmp = tempfile.mkdtemp(); src_md, src_docx = os.path.join(tmp, 'b.md'), os.path.join(tmp, 'b.docx')
open(src_md, 'w').write(md)
subprocess.run(['pandoc', src_md, '-o', src_docx, '--resource-path', '.', '-f', 'markdown+pipe_tables'], check=True)
src = Document(src_docx)

# 2. 양식 열기 · 표지 · 머리말 채우기 · 예시 본문 지우기
d = Document(TPL)
def set_cell(cell, txt):
    p = cell.paragraphs[0]
    if p.runs:
        p.runs[0].text = txt
        for r in p.runs[1:]: r.text = ''
    else: p.add_run(txt)
    for q in cell.paragraphs[1:]: q._p.getparent().remove(q._p)
t0, t1 = d.tables
set_cell(t0.rows[0].cells[0], TITLE); set_cell(t0.rows[1].cells[0], SUB)
# 다크 모드: 제목 글자색이 '자동'이라 흰색으로 바뀌는데 뒤의 빗금 그림은 밝은 채로 남아 글자가 묻힌다.
# 제목 칸에 옅은 회색 음영을 깔면 다크 모드에서는 음영이 어두워져 글자가 보이고, 밝은 화면에서는 회색 띠로 보인다.
for row in t0.rows:
    tcPr = row.cells[0]._tc.get_or_add_tcPr()
    for x in tcPr.findall(qn('w:shd')): tcPr.remove(x)
    sh = OxmlElement('w:shd'); sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), 'F2F2F2'); tcPr.append(sh)
# 오른쪽 위 흰 사각형(선 끊김 장식)은 흰색 고정이라 다크 모드에서 흰 상자로 보임 → 페이지 배경색(테마 bg1)으로
from docx.oxml.ns import nsdecls
for dp in d.element.body.iter(qn('wp:docPr')):
    if dp.get('name') == 'Rectangle 36':
        anchor = dp.getparent()
        for sf in anchor.iter(qn('a:solidFill')):
            c = sf.find(qn('a:srgbClr'))
            if c is not None and c.get('val') == 'FFFFFF':
                sf.remove(c); sc = OxmlElement('a:schemeClr'); sc.set('val', 'bg1'); sf.append(sc)
for row in t1.rows:
    cs = row.cells
    for k in (0, 3):
        key = cs[k].text.strip()
        assert key in INFO, key
        set_cell(cs[k + 1], INFO[key])
for sec in d.sections:
    for p in sec.header.paragraphs:
        ts = [r for r in p.runs if r.text.strip()]
        if len(ts) == 3:
            for r, v in zip(ts, HEADER): r.text = v
body = d.element.body
heads = [p for p in d.paragraphs if p.style.name == 'Heading 1']
assert heads and heads[0].text == '제목1'
start = heads[0]._p
for el in list(body)[list(body).index(start):]:
    if el.tag != qn('w:sectPr'): body.remove(el)
sectPr = body[-1]

# 3. 본문 옮기기 (스타일 · 그림 · 표 테두리)
STY = {'Heading1': '1', 'Heading2': '2', 'Heading3': '3', 'Heading4': '4', 'BodyText': 'ad', 'FirstParagraph': 'ad',
       'BlockText': 'ad', 'Compact': 'a', 'ImageCaption': 'a8', 'CaptionedFigure': 'a', 'TableCaption': 'a8', 'Figure': 'a'}
img_map = {}
for el in list(src.element.body):
    if el.tag == qn('w:sectPr'): continue
    el = copy.deepcopy(el)
    for ps in el.iter(qn('w:pStyle')):
        v = ps.get(qn('w:val')); ps.set(qn('w:val'), STY.get(v, 'a'))
    for rs in list(el.iter(qn('w:rStyle'))): rs.getparent().remove(rs)          # pandoc 글자 스타일(양식에 없음)
    for blip in el.iter(qn('a:blip')):
        rid = blip.get(qn('r:embed'))
        if rid not in img_map:
            img_map[rid], _ = d.part.get_or_add_image(io.BytesIO(src.part.related_parts[rid].blob))
        blip.set(qn('r:embed'), img_map[rid])
    if el.tag == qn('w:tbl'):
        pr = el.find(qn('w:tblPr'))
        for x in pr.findall(qn('w:tblStyle')): pr.remove(x)
        b = OxmlElement('w:tblBorders')
        for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            e = OxmlElement(f'w:{side}'); e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '4'); e.set(qn('w:color'), '999999'); b.append(e)
        pr.append(b)
    sectPr.addprevious(el)
# 식(인용) 문단은 들여쓰기, 1단계 제목은 새 쪽에서
for p in d.paragraphs:
    if p.text.startswith('식  '):
        p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(0)
    if p.style.name == 'Heading 1' and p.text != '목차':
        p.paragraph_format.page_break_before = True
# 4. 목차: 양식의 TOC 필드(예시 항목)를 지우고 1 · 2단계 제목과 쪽번호를 적은 목차로 바꾼다(한글 · LibreOffice에서도 보이게)
sdt = next(x for x in d.element.body.iter(qn('w:sdtContent')) if '목차' in ''.join(x.itertext()))
tps = sdt.findall(qn('w:p'))
pPr1, pPr2 = copy.deepcopy(tps[1].find(qn('w:pPr'))), copy.deepcopy(tps[2].find(qn('w:pPr')))  # 예시 1 · 2단계 줄의 모양(탭 · 점선)
for p in tps[1:]: sdt.remove(p)
paras = d.paragraphs
entries, n1, n2 = [], 0, 0
for p in paras:
    if p.style.name == 'Heading 1': n1 += 1; n2 = 0; entries.append((1, f'{n1}.', p.text))
    elif p.style.name == 'Heading 2': n2 += 1; entries.append((2, f'{n1}.{n2}', p.text))
def fill_toc(pages):
    for p in sdt.findall(qn('w:p'))[1:]: sdt.remove(p)
    for (lv, no, t), pg in zip(entries, pages):
        p = OxmlElement('w:p'); p.append(copy.deepcopy(pPr1 if lv == 1 else pPr2))
        for part in (no, None, t, None, str(pg)):
            r = OxmlElement('w:r')
            if part is None: r.append(OxmlElement('w:tab'))
            else:
                tt = OxmlElement('w:t'); tt.text = part; tt.set(qn('xml:space'), 'preserve'); r.append(tt)
            p.append(r)
        sdt.append(p)
fill_toc(['00'] * len(entries)); d.save(OUT)
def find_pages():
    tmp2 = tempfile.mkdtemp()
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', OUT, '--outdir', tmp2], check=True, capture_output=True)
    pdf = os.path.join(tmp2, os.path.basename(OUT)[:-4] + 'pdf')
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
    txt = [subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), pdf, '-'], capture_output=True, text=True).stdout for i in range(1, n + 1)]
    norm = lambda x: re.sub(r'\s+', '', x)
    out, start = [], 3
    for lv, no, t in entries:
        key = norm(t)[:14]
        pg = next((i + 1 for i in range(start - 1, n) if any(norm(l).endswith(key) or norm(l).startswith(key) or key in norm(l)[:len(key) + 6] for l in txt[i].splitlines())), None)
        assert pg, t; out.append(pg); start = pg
    return out
pages = find_pages(); fill_toc(pages); d.save(OUT)
assert find_pages() == pages
r = Document(OUT); print(OUT, '그림', len(r.inline_shapes), '표', len(r.tables), '제목1', sum(p.style.name == 'Heading 1' for p in r.paragraphs))
assert len(r.inline_shapes) == len(src.inline_shapes)
