# 보고서 빌드: ppt/보고서_본문.md + 부록(최종 PPT 27장 그림, 예상 질문, 발표 대본, 질문 · 답변 기록) → ppt/링앤스포크_대전_분석보고서.docx
# 실행: python3 ppt/build_report.py  (먼저 ppt/보고서_img/slide-XX.png 렌더: soffice → pdftoppm -r 90)
import re, subprocess, glob, os
from docx import Document
from docx.oxml.ns import qn
OUT, REF, MD = 'ppt/링앤스포크_대전_분석보고서.docx', 'ppt/보고서_img/reference.docx', 'ppt/보고서_img/_report_full.md'
demote = lambda t: re.sub(r'^(#{1,5}) ', r'#\1 ', t, flags=re.M)
slides = sorted(glob.glob('ppt/보고서_img/slide-*.png')); assert len(slides) == 27, len(slides)
parts = [open('ppt/보고서_본문.md').read(),
 '\n\n# 부록 A. 최종 발표 PPT 전체 (27장)\n\n' + '\n\n'.join(f'![{i}장]({p}){{width=15cm}}' for i, p in enumerate(slides, 1)),
 '\n\n# 부록 B. 그림 목록\n\n본문 각 절에 PPT에 들어간 그림과 들어가지 않은 그림(“PPT 미사용” 표시)을 모두 넣었다. 그림 원본은 `ppt/`, `ppt/img/`, `ppt/보고서_img/`에 있다.\n',
 '\n\n# 부록 C. 예상 질문과 답변\n\n' + demote(open('ppt/예상질문_답변.md').read().split('\n', 1)[1]),
 '\n\n# 부록 D. 발표 대본 (작성 당시 장 번호 기준)\n\n' + demote(open('ppt/발표대본_1-18장.md').read().split('\n', 1)[1]),
 '\n\n# 부록 E. 분석 질문 · 답변 기록 전문\n\n분석 대화에서 나온 질문과 답을 번호 순으로 기록한 것이다(`ppt/정적분석_질문답변_1204.md`).\n\n' + demote(open('ppt/정적분석_질문답변_1204.md').read().split('\n', 1)[1])]
open(MD, 'w').write(''.join(parts))
if not os.path.exists(REF):  # 한글 글꼴(맑은 고딕) 기본 스타일
    subprocess.run(['pandoc', '-o', REF, '--print-default-data-file', 'reference.docx'], check=True)
    d = Document(REF)
    for s in d.styles:
        try:
            s.font.name = 'Malgun Gothic'; s.element.rPr.rFonts.set(qn('w:eastAsia'), 'Malgun Gothic')
        except Exception: pass
    d.save(REF)
subprocess.run(['pandoc', MD, '-o', OUT, '--toc', '--toc-depth=2', '-M', 'toc-title=목차', '--reference-doc', REF, '--resource-path', '.', '-f', 'markdown+pipe_tables'], check=True)
d = Document(OUT)
from docx.oxml import OxmlElement
for t in d.tables:  # 표 테두리 (pandoc 기본 표는 선이 없음)
    pr = t._tbl.tblPr; b = OxmlElement('w:tblBorders')
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement(f'w:{side}'); e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '4'); e.set(qn('w:color'), '999999'); b.append(e)
    pr.append(b)
os.remove(MD)  # 중간 파일
d.save(OUT); print(OUT, '그림', len(d.inline_shapes), '표', len(d.tables), '문단', len(d.paragraphs))
assert len(d.inline_shapes) >= 27 + 30
