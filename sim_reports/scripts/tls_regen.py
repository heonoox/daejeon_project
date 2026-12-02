# 네트워크에서 바뀐 신호만 방향별 감응 신호(주기 140초)로 다시 만들어 tls_inc 교체, 다른 신호 보정 파일에서는 뺌
import re, sys, subprocess, os
B = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build/'
BASE, NET, OUTD = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(B + OUTD, exist_ok=True)
tmp = B + OUTD + '/tlsinc_tmp.net.xml'
subprocess.run(['netconvert', '-s', B + NET, '--tls.rebuild', '--tls.layout', 'incoming', '--tls.cycle.time', '140', '--tls.default-type', 'actuated', '-o', tmp], check=True, capture_output=True)
def con(f): return set(re.findall(r'<connection from="[^":][^"]*" to="[^"]+" fromLane="\d+" toLane="\d+"[^>]*?(?:tl="[^"]+" linkIndex="\d+")?', open(f).read()))
assert con(B + NET) == con(tmp), '신호를 다시 만들 때 연결이 바뀜'
def tl(f): return {m.group(1): re.findall(r'state="([^"]+)"', m.group(2)) for m in re.finditer(r'<tlLogic id="([^"]+)"[^>]*>(.*?)</tlLogic>', open(f).read(), re.S)}
a, b = tl(B + BASE), tl(B + NET); CH = {t for t in b if a.get(t) != b[t]}
new = {}
for m in re.finditer(r'<tlLogic id="([^"]+)" type="actuated" programID="0" offset="([^"]+)">(.*?)</tlLogic>', open(tmp).read(), re.S):
    if m.group(1) not in CH: continue
    out = []
    for p in re.finditer(r'<phase duration="(\d+)"\s+state="([^"]+)"', m.group(3)):
        d, st = int(p.group(1)), p.group(2)
        if any(c in 'Gg' for c in st): g = max(d - 2, 5); out.append(f'        <phase duration="{g}" minDur="{min(10, g)}" maxDur="{int(g * 1.5)}" state="{st}"/>')
        elif 'y' in st: out.append(f'        <phase duration="{d}" state="{st}"/>'); out.append(f'        <phase duration="2" state="{"r" * len(st)}"/>')
        else: out.append(f'        <phase duration="{d}" state="{st}"/>')
    new[m.group(1)] = f'    <tlLogic id="{m.group(1)}" type="actuated" programID="inc" offset="{m.group(2)}">\n' + '\n'.join(out) + '\n    </tlLogic>'
os.remove(tmp)
assert set(new) == CH
s = open(B + 'sim/tls_inc.add.xml').read(); rep = [0]
def r(m):
    if m.group(1) in new: rep[0] += 1; return new.pop(m.group(1))
    return m.group(0)
s = re.sub(r'(?:    <!--[^\n]*-->\n)?    <tlLogic id="([^"]+)" type="actuated" programID="inc".*?</tlLogic>', r, s, flags=re.S)
s = s.replace('</additional>', ''.join(v + '\n' for v in new.values()) + '</additional>')
open(B + OUTD + '/tls_inc.add.xml', 'w').write(f'<!-- {NET}: 차로 수정으로 바뀐 신호 {len(CH)}개를 방향별 감응 신호(주기 140초)로 다시 만듦 -->\n' + s)
print('바뀐 신호', len(CH), '교체', rep[0], '추가', len(new))
for f in ('tls_fix', 'tls_joined', 'tls_back'):
    t = open(B + f'sim/{f}.add.xml').read(); drop = []
    def d(m):
        if m.group(1) in CH: drop.append(m.group(1)); return ''
        return m.group(0)
    t = re.sub(r'(?:\s*<!--[^\n]*-->)?\s*<tlLogic id="([^"]+)".*?</tlLogic>', d, t, flags=re.S)
    open(B + OUTD + f'/{f}.add.xml', 'w').write(t); print(f, '에서 뺀 신호', len(drop))
