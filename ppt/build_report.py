# 보고서 빌드: ppt/보고서_본문.md + 부록(예상 질문, 질문 · 답변 기록) → ppt/링앤스포크_대전_분석보고서.docx
# 그림: python3 ppt/report_charts.py 로 ppt/보고서_img/fig_*.png 를 먼저 만든다 (PPT 화면 그림은 쓰지 않음).
# 목차 쪽번호: 한 번 만들어 PDF로 바꾼 뒤 제목이 나오는 쪽을 찾아 다시 만든다(2회).
import re, subprocess, os, tempfile
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
OUT, REF, MD = 'ppt/링앤스포크_대전_분석보고서.docx', 'ppt/보고서_img/reference.docx', 'ppt/보고서_img/_report_full.md'
FONT = 'Malgun Gothic'
demote = lambda t: re.sub(r'^(#{1,5}) ', r'#\1 ', t, flags=re.M)
body = open('ppt/보고서_본문.md').read()
appx = ('\n\n# 부록 A. 예상 질문과 답변\n\n' + demote(open('ppt/예상질문_답변.md').read().split('\n', 1)[1]) +
        '\n\n# 부록 B. 분석 질문 · 답변 기록\n\n분석 과정에서 나온 질문과 답을 번호 순서대로 그대로 실었다(`ppt/정적분석_질문답변_1204.md`). '
        '앞쪽 기록에는 이후에 고친 숫자가 있으므로, 최종 값은 본문을 기준으로 한다.\n\n' + demote(open('ppt/정적분석_질문답변_1204.md').read().split('\n', 1)[1]))
# 목차 대상: 본문 1단계(#) · 2단계(##) 제목 + 부록 1단계
heads = [(len(m.group(1)), m.group(2).strip()) for m in re.finditer(r'^(#{1,2}) (.+)$', body, re.M)] + [(1, '부록 A. 예상 질문과 답변'), (1, '부록 B. 분석 질문 · 답변 기록')]

def toc(pages):
    out = ['**목차**', '']
    for (lv, t), p in zip(heads, pages):
        if lv == 1: out += ['', f'**{t}** \\| {p}', '']
        else: out.append(f'| - {t}')  # 줄 블록: 목록으로 해석되지 않게
    return '\n'.join(out) + '\n\n'

def ref_doc():
    subprocess.run(['pandoc', '-o', REF, '--print-default-data-file', 'reference.docx'], check=True)
    d = Document(REF)
    for s in d.styles:
        try:
            s.font.name = FONT; s.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
        except Exception: pass
    for name, size in (('Title', 22), ('Subtitle', 13), ('Heading 1', 16), ('Heading 2', 13), ('Heading 3', 11.5), ('Heading 4', 11)):
        st = next((x for x in d.styles if x.name and x.name.lower() == name.lower()), None)
        if st is None: continue
        st.font.size = Pt(size); st.font.bold = True; st.paragraph_format.page_break_before = name == 'Heading 1'; st.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
    for name in ('Normal', 'Body Text', 'First Paragraph', 'Compact'):
        st = next((x for x in d.styles if x.name and x.name.lower() == name.lower()), None)
        if st is not None: st.font.size = Pt(10.5)
    f = d.sections[0].footer.paragraphs[0]; f.alignment = WD_ALIGN_PARAGRAPH.CENTER  # 쪽번호 "- n -"
    f.add_run('- ')
    for kind, txt in (('begin', None), (None, 'PAGE'), ('end', None)):
        r = f.add_run()
        if kind: e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), kind)
        else: e = OxmlElement('w:instrText'); e.text = txt
        r._r.append(e)
    f.add_run(' -'); d.save(REF)

def build(pages):
    full = body.replace('<!--TOC-->', toc(pages)) + appx  # 장마다 새 쪽: Heading 1 스타일의 '앞에서 쪽 나눔'
    open(MD, 'w').write(full)
    subprocess.run(['pandoc', MD, '-o', OUT, '--reference-doc', REF, '--resource-path', '.', '-f', 'markdown+pipe_tables+tex_math_dollars'], check=True)
    d = Document(OUT)
    for t in d.tables:  # 표 테두리
        b = OxmlElement('w:tblBorders')
        for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            e = OxmlElement(f'w:{side}'); e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '4'); e.set(qn('w:color'), '999999'); b.append(e)
        t._tbl.tblPr.append(b)
    d.save(OUT); return d

def find_pages():
    tmp = tempfile.mkdtemp()
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', OUT, '--outdir', tmp], check=True, capture_output=True)
    pdf = os.path.join(tmp, os.path.basename(OUT)[:-4] + 'pdf')
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
    txt = [subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), '-layout', pdf, '-'], capture_output=True, text=True).stdout for i in range(1, n + 1)]
    norm = lambda s: re.sub(r'\s+', '', s)
    pages, start = [], 3  # 표지 · 목차 다음부터 찾음
    for lv, t in heads:
        key = norm(t)[:14]; p = next((i + 1 for i in range(start - 1, n) if any(norm(l).startswith(key) for l in txt[i].splitlines())), None)
        assert p, f'쪽을 못 찾음: {t}'
        pages.append(p); start = p
    return pages, n

ref_doc()
build(['00'] * len(heads)); pages, _ = find_pages()
build(pages); pages2, n = find_pages()
assert pages == pages2, (pages, pages2)  # 목차 길이가 같아 쪽이 안 바뀌어야 함
os.remove(MD)
d = Document(OUT); print(OUT, '쪽', n, '그림', len(d.inline_shapes), '표', len(d.tables)); print(list(zip([h[1] for h in heads], pages))[:12])
