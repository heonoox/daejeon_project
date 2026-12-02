# 막힘 많은 신호를 '진입 도로마다 자기 차례에 전부 초록(G)' 프로그램(programID pa)으로 다시 짬
#  같은 도착 차로로 합류하는 연결은 하나만 G, 나머지 g. 초록 시간은 차로 수에 비례, 주기 약 140초, 노랑 3초+전적색 2초
# 사용: tls_perapproach.py 네트워크 출력.add.xml 신호ID...
import re, sys, collections
NET, OUT, IDS = sys.argv[1], sys.argv[2], sys.argv[3:]
s = open(NET).read()
out = ['<additional>']
for T in IDS:
    L = {}
    for m in re.finditer(r'<connection from="([^":][^"]*)" to="([^"]+)" fromLane="(\d+)" toLane="(\d+)"[^>]*?tl="%s" linkIndex="(\d+)"' % re.escape(T), s):
        L[int(m.group(5))] = (m.group(1), int(m.group(3)), f'{m.group(2)}_{m.group(4)}')
    assert L, T
    N = max(L) + 1
    EI = collections.OrderedDict()
    for i in sorted(L): EI.setdefault(L[i][0], []).append(i)
    lanes = {f: len({L[i][1] for i in v}) for f, v in EI.items()}
    tot = sum(lanes.values()); avail = 140 - 5 * len(EI)
    out.append(f'    <!-- 진입 도로 {len(EI)}개, 방향마다 단독 초록 -->')
    out.append(f'    <tlLogic id="{T}" type="actuated" programID="pa" offset="0">')
    for f, idx in EI.items():
        g = max(10, round(avail * lanes[f] / tot)); st = ['r'] * N; seen = set()
        for i in idx:
            st[i] = 'g' if L[i][2] in seen else 'G'; seen.add(L[i][2])
        st = ''.join(st)
        out.append(f'        <phase duration="{g}" minDur="{min(10, g)}" maxDur="{int(g * 1.5)}" state="{st}"/>')
        out.append(f'        <phase duration="3" state="{st.replace("G", "y").replace("g", "y")}"/>')
        out.append(f'        <phase duration="2" state="{"r" * N}"/>')
    out.append('    </tlLogic>')
out.append('</additional>')
open(OUT, 'w').write('\n'.join(out) + '\n')
print('신호', len(IDS), '->', OUT)
