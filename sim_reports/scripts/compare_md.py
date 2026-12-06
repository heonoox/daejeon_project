# analyze_run.py 결과 md 두 개(① · ②)를 같은 표·같은 시간끼리 나란히: 각 칸을 "①→②"로
# 사용: python3 compare_md.py <① md> <② md> [첫 시 끝 시]   (예: 5 13 → 05~13시만)
import sys, re
def tables(p):
    T, title, cols = {}, None, None
    for l in open(p, encoding='utf-8'):
        l = l.rstrip('\n')
        if l.startswith('#'): title = l.lstrip('# ').strip(); cols = None
        elif l.startswith('| 시 |'): cols = [c.strip() for c in l.strip('|').split('|')]; T[title] = (cols, {})
        elif cols and l.startswith('| ') and not l.startswith('|---'):
            r = [c.strip() for c in l.strip('|').split('|')]; T[title][1][r[0]] = r[1:]
    return T
A, B = tables(sys.argv[1]), tables(sys.argv[2])
h0, h1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 99)
out = []
for t in B:   # ②에만 있는 표(지선)는 ② 값만
    cb, rb = B[t]; ca, ra = A.get(t, (cb, {}))
    hs = [h for h in rb if h.isdigit() and h0 <= int(h) <= h1]
    if not hs: continue
    out += ['', '### ' + t, '', '| ' + ' | '.join(cb) + ' |', '|' + '---|' * len(cb)]
    for h in hs:
        a = ra.get(h, [''] * (len(cb) - 1))
        out.append('| %s | ' % h + ' | '.join(('%s→%s' % (x, y) if x != '' and t in A else y) for x, y in zip(a, rb[h])) + ' |')
    if hs and '합' not in hs:   # 고른 시간만 다시 합(수만 있는 칸)
        s = []
        for i, c in enumerate(cb[1:]):
            try:
                xa = sum(float(ra[h][i]) for h in hs if h in ra and ra[h][i] != ''); xb = sum(float(rb[h][i]) for h in hs if rb[h][i] != '')
            except ValueError: s.append(''); continue
            s.append(('%d→%d' % (xa, xb)) if t in A else '%d' % xb)
        s = ['' if ('중앙' in c or '최대' in c or '%' in c or '÷' in c or '(분)' in c or c.endswith('도로')) else x for x, c in zip(s, cb[1:])]   # 시간·속도·최대는 더하지 않음
        out.append('| 합(%02d~%02d) | ' % (h0, h1) + ' | '.join(s) + ' |')
print('\n'.join(out))
