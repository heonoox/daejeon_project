# ② 04:00 저장본: ① 04:00 저장본(st_s1_0400)에서 감차 4개 노선(201·106·605·706) 차만 뺌(358대). 다른 차는 그대로
import gzip, re, sys
t = gzip.open(sys.argv[1], 'rt', encoding='utf-8').read()
p = re.compile(r'[ \t]*<vehicle id="bus_(30300051|30300041|30300072|30300090)\.\d+"[^>]*>.*?</vehicle>\n', re.S)
n = len(p.findall(t)); assert n == 358, n
gzip.open(sys.argv[2], 'wt', encoding='utf-8').write(p.sub('', t)); print('뺀 감차 노선 차', n)
