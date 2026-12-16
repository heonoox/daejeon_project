# 문서 전체(표지 · 목차 · 본문 · 표 · 머리말/꼬리말 · 스타일) 글꼴을 맑은 고딕으로 통일
# 실행: python3 ppt/font_malgun.py <입력.docx> <출력.docx>
import sys, re, zipfile
F = '맑은 고딕'
zin = zipfile.ZipFile(sys.argv[1]); zout = zipfile.ZipFile(sys.argv[2], 'w', zipfile.ZIP_DEFLATED)
pat = re.compile(r'<w:rFonts\b[^>]*?/>')
for it in zin.infolist():
    data = zin.read(it.filename)
    if re.match(r'word/(document|styles|numbering|header\d+|footer\d+|footnotes|endnotes)\.xml$', it.filename):
        x = data.decode('utf-8')
        x, n = pat.subn(f'<w:rFonts w:ascii="{F}" w:eastAsia="{F}" w:hAnsi="{F}" w:cs="{F}"/>', x)
        print(it.filename, n); data = x.encode('utf-8')
    zout.writestr(it, data)
zout.close()
