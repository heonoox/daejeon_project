# v39 -> v40: 안전속도 5030. netconvert 재생성 없이 lane speed 값만 바꿈(형상·연결·신호·정류장 그대로)
#  netconvert OSM 기본값으로 들어간 속도만 대상: primary/secondary 100, tertiary 80 -> 50 / residential·unclassified 50 -> 30
#  *_link도 기본값(80·100)이면 50. OSM에 명시된 값(60·70 등)은 그대로. motorway·trunk 그대로.
#  교차로 내부 차선은 들어오는 도로의 새 속도를 넘지 않게 맞춤
import re, sys, hashlib
SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
src = open(SB + '/osm_lean_v39.net.xml', encoding='utf-8').read()
V50, V30 = '13.89', '8.33'
RULE = {'primary': {'27.78': V50}, 'secondary': {'27.78': V50}, 'tertiary': {'22.22': V50},
        'primary_link': {'27.78': V50, '22.22': V50}, 'secondary_link': {'27.78': V50, '22.22': V50},
        'tertiary_link': {'27.78': V50, '22.22': V50},
        'residential': {'13.89': V30}, 'unclassified': {'13.89': V30}}
newspeed = {}  # edge -> 새 속도(float)
def fix_edge(m):
    head, body = m.group(1), m.group(2)
    t = re.search(r'type="highway\.([^"]*)"', head)
    eid = re.search(r'id="([^"]*)"', head).group(1)
    if not t or t.group(1) not in RULE: return m.group(0)
    rule = RULE[t.group(1)]
    def lane(lm):
        s = lm.group(1)
        if s in rule:
            newspeed[eid] = float(rule[s]); return f'speed="{rule[s]}"'
        return lm.group(0)
    return head + re.sub(r'speed="([\d.]+)"', lane, body)
out = re.sub(r'(<edge id="[^":][^"]*"[^>]*>)(.*?)(?=</edge>)', fix_edge, src, flags=re.S)
# 내부 차선: connection via -> from edge
via_from = {}
for c in re.finditer(r'<connection from="([^"]+)" to="[^"]+" fromLane="\d+" toLane="\d+" via="([^"]+)"', out):
    via_from[c.group(2)] = c.group(1)
nint = 0
def fix_int(m):
    global nint
    lid, s = m.group(1), float(m.group(2))
    f = via_from.get(lid)
    if f in newspeed and s > newspeed[f]:
        nint += 1; return m.group(0).replace(f'speed="{m.group(2)}"', f'speed="{newspeed[f]:.2f}"')
    return m.group(0)
out = re.sub(r'<lane id="(:[^"]+)"[^>]*?speed="([\d.]+)"', fix_int, out)
open(SB + '/osm_lean_v40.net.xml', 'w', encoding='utf-8').write(out)
# 검증: speed 값만 지운 두 파일이 완전히 같아야 함 = 속도 말고 바뀐 것 없음
strip = lambda s: hashlib.md5(re.sub(r' speed="[\d.]+"', '', s).encode()).hexdigest()
same = strip(src) == strip(out)
print('바뀐 도로', len(newspeed), '| 바뀐 내부차선', nint, '| 속도 외 변경 없음:', same)
assert same and len(newspeed) > 1000
