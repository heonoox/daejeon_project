# 신호 순서는 그대로 두고, 초록 시간을 그 단계에서 '보호(G)로 움직이는 진입 차로 수'에 비례해 다시 나눔
#  주기(노랑·전체빨강 포함)는 그대로, 초록 최소 8초. 감응 신호의 minDur/maxDur도 같은 비율로 맞춤
# 사용: tls_lane_split.py 네트워크 입력.add.xml 출력.add.xml
import re, sys
NET, IN, OUT = sys.argv[1:4]
s = open(NET).read()
LANE = {}
for m in re.finditer(r'<connection from="([^":][^"]*)" to="[^"]+" fromLane="(\d+)"[^>]*?tl="([^"]+)" linkIndex="(\d+)"', s):
    LANE[(m.group(3), int(m.group(4)))] = f'{m.group(1)}_{m.group(2)}'
del s
t = open(IN).read(); changed = [0]
def fix(m):
    tid, head, body = m.group(1), m.group(0)[:m.group(0).index('>') + 1], m.group(2)
    ph = list(re.finditer(r'<phase duration="(\d+)"([^>]*?)state="([^"]+)"([^>]*)/>', body))
    green = [i for i, p in enumerate(ph) if any(c in 'Gg' for c in p.group(3))]
    if len(green) < 2: return m.group(0)
    total = sum(int(ph[i].group(1)) for i in green)
    w = [max(1, len({LANE.get((tid, k)) for k, c in enumerate(ph[i].group(3)) if c == 'G' and (tid, k) in LANE})) for i in green]
    dur = [max(8, round(total * x / sum(w))) for x in w]
    over = sum(dur) - total  # 최소 8초 때문에 넘친 만큼 가장 긴 단계에서 뺌
    while over > 0:
        j = dur.index(max(dur)); dur[j] -= 1; over -= 1
    out = body
    for i, d in zip(green, dur):
        p = ph[i]; attrs = re.sub(r'\s*(minDur|maxDur)="\d+"', '', p.group(2) + p.group(4))
        new = f'<phase duration="{d}" minDur="{max(5, d // 2)}" maxDur="{round(d * 1.5)}"{attrs.rstrip()} state="{p.group(3)}"/>'
        out = out.replace(p.group(0), new, 1)
    changed[0] += 1
    return head + out + '</tlLogic>'
t2 = re.sub(r'<tlLogic id="([^"]+)"[^>]*>(.*?)</tlLogic>', fix, t, flags=re.S)
open(OUT, 'w').write(t2.replace('<additional>', '<additional>\n    <!-- 초록 시간을 차로 수 비례로 다시 나눔(tls_lane_split.py), 주기 그대로, 초록 최소 8초 -->', 1))
print('다시 나눈 신호', changed[0])
