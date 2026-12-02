# 좌표 근처 신호의 실제 적용 프로그램(나중에 불러온 파일이 우선)과 비보호(g) 연결 확인
import re, sys, math
from pyproj import Transformer
fw = Transformer.from_crs("EPSG:4326", "+proj=utm +zone=52 +ellps=WGS84 +datum=WGS84 +units=m +no_defs", always_xy=True)
NET = 'osm_lean_v43.net.xml'; FILES = ['sim/v43/tls_inc.add.xml', 'sim/v43/tls_fix.add.xml', 'sim/v43/tls_joined.add.xml', 'sim/v43/tls_back.add.xml']
s = open(NET).read()
JX = {m.group(1): (float(m.group(2)), float(m.group(3))) for m in re.finditer(r'<junction id="([^"]+)" type="traffic_light" x="([\d.\-]+)" y="([\d.\-]+)"', s)}
LINK = {}
for m in re.finditer(r'<connection from="([^":][^"]*)" to="([^"]+)" fromLane="(\d+)" toLane="(\d+)"[^>]*?tl="([^"]+)" linkIndex="(\d+)"[^>]*?dir="(\w)"', s):
    LINK[(m.group(5), int(m.group(6)))] = f'{m.group(1)}_{m.group(3)}->{m.group(2)} {m.group(7)}'
TLOF = {}
for m in re.finditer(r'<junction id="([^"]+)" type="traffic_light"[^>]*>', s): TLOF[m.group(1)] = m.group(1)
del s
prog = {}
for f in FILES:
    for m in re.finditer(r'<tlLogic id="([^"]+)" type="([^"]+)" programID="([^"]+)"[^>]*>(.*?)</tlLogic>', open(f).read(), re.S): prog[m.group(1)] = (f.split('/')[-1], m.group(3), re.findall(r'state="([^"]+)"', m.group(4)), re.findall(r'duration="(\d+)"', m.group(4)))
for arg in sys.argv[1:]:
    la, lo = map(float, arg.split(',')); x, y = fw.transform(lo, la); x -= 336545.23; y -= 3996649.38
    tls = {t for (t, i) in LINK if any(k in t for k, (a, b) in JX.items() if math.hypot(a - x, b - y) < 60)}
    print(f'=== {arg}')
    for t in tls:
        f, pid, sts, durs = prog.get(t, ('net 기본', '0', [], []))
        g = sorted({i for st in sts for i, c in enumerate(st) if c == 'g'})
        print(f'  신호 {t[:60]} | 적용 {f}/{pid} | 단계 {len(sts)} 주기 {sum(map(int, durs))}초 | 비보호 g 연결 {len(g)}개')
        for i in g[:8]: print('     g', i, LINK.get((t, i)))
