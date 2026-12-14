# 받은(직접 고친) 양식 보고서의 목차만 다시 씀: 제목 1~3단계와 실제 쪽번호(PDF로 찾음)
# 실행: python3 ppt/fix_toc.py <입력.docx> <출력.docx>
import sys, re, copy, os, subprocess, tempfile
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
SRC, OUT = sys.argv[1], sys.argv[2]
d = Document(SRC)
sdt = next(x for x in d.element.body.iter(qn('w:sdtContent')) if '목차' in ''.join(x.itertext()))
tps = sdt.findall(qn('w:p'))
def tab_pPr(left, ind):  # 목차 줄 모양: 번호 뒤 탭, 오른쪽 점선 탭, 들여쓰기
    pPr = OxmlElement('w:pPr'); st = OxmlElement('w:pStyle'); st.set(qn('w:val'), {0: '10', 400: '20', 800: '30'}[ind]); pPr.append(st)
    tabs = OxmlElement('w:tabs')
    for v, pos, lead in (('left', left, None), ('right', 9016, 'dot')):
        t = OxmlElement('w:tab'); t.set(qn('w:val'), v); t.set(qn('w:pos'), str(pos))
        if lead: t.set(qn('w:leader'), lead)
        tabs.append(t)
    pPr.append(tabs); i = OxmlElement('w:ind'); i.set(qn('w:left'), str(ind)); pPr.append(i); return pPr
PPR = {1: tab_pPr(400, 0), 2: tab_pPr(1000, 400), 3: tab_pPr(1600, 800)}
entries, n = [], [0, 0, 0]
for p in d.paragraphs:
    lv = {'Heading 1': 1, 'Heading 2': 2, 'Heading 3': 3}.get(p.style.name)
    if not lv: continue
    n[lv - 1] += 1; n[lv:] = [0] * (3 - lv)
    no = f'{n[0]}.' if lv == 1 else '.'.join(map(str, n[:lv])) + ('.' if lv == 3 else '')
    entries.append((lv, no, p.text))
def fill(pages):
    for p in sdt.findall(qn('w:p'))[1:]: sdt.remove(p)
    for (lv, no, t), pg in zip(entries, pages):
        p = OxmlElement('w:p'); p.append(copy.deepcopy(PPR[lv]))
        for part in (no, None, t, None, str(pg)):
            r = OxmlElement('w:r')
            if part is None: r.append(OxmlElement('w:tab'))
            else:
                x = OxmlElement('w:t'); x.text = part; x.set(qn('xml:space'), 'preserve'); r.append(x)
            p.append(r)
        sdt.append(p)
def pages_of():
    tmp = tempfile.mkdtemp()
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', OUT, '--outdir', tmp], check=True, capture_output=True)
    pdf = os.path.join(tmp, os.path.basename(OUT)[:-4] + 'pdf')
    np_ = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
    txt = [subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), pdf, '-'], capture_output=True, text=True).stdout for i in range(1, np_ + 1)]
    norm = lambda x: re.sub(r'\s+', '', x)
    toc_end = max(i for i in range(np_) if '....' in txt[i]) + 1  # 목차 점선이 있는 마지막 쪽 다음부터
    out, start = [], toc_end + 1
    for lv, no, t in entries:
        key = norm(t)
        pg = next((i + 1 for i in range(start - 1, np_) if any(norm(l).endswith(key) and len(norm(l)) <= len(key) + 8 for l in txt[i].splitlines())), None)
        assert pg, t; out.append(pg); start = pg
    return out
fill(['00'] * len(entries)); d.save(OUT)
pg = pages_of(); fill(pg); d.save(OUT)
assert pages_of() == pg
print(list(zip([e[1] + ' ' + e[2] for e in entries], pg)))
