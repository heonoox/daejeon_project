import re, math, sys
SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
net = open(f'{SB}/osm_lean_v39.net.xml').read()
shapes = {m.group(1): [tuple(map(float, q.split(','))) for q in m.group(2).split()]
          for m in re.finditer(r'<edge id="([^":][^"]*)"[^>]*>\s*<lane[^>]*shape="([^"]+)"', net)}
def head(p, q): return math.degrees(math.atan2(q[1]-p[1], q[0]-p[0]))
for f in sys.argv[1:]:
    e = re.search(r'<route edges="([^"]+)"', open(f, encoding='utf-8').read()).group(1).split()
    hits = []
    for k in range(len(e)-1):
        a, b = shapes.get(e[k]), shapes.get(e[k+1])
        if not a or not b or len(a) < 2 or len(b) < 2: continue
        turn = (head(b[0], b[1]) - head(a[-2], a[-1]) + 540) % 360 - 180
        if abs(turn) >= 150: hits.append((k, e[k], e[k+1], round(turn)))
    print(f.split('/')[-1], f'U턴(150도 이상 회전) {len(hits)}곳', hits)
