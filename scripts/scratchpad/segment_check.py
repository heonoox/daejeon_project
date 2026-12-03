import re, json, math, sys, os, pickle

SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
rid, route_file, kakao_file = sys.argv[1], sys.argv[2], sys.argv[3]

LEN_CACHE = '/tmp/edge_len_v39.pkl'
if os.path.exists(LEN_CACHE):
    edge_len = pickle.load(open(LEN_CACHE, 'rb'))
else:
    net = open(f'{SB}/osm_lean_v39.net.xml').read()
    edge_len = {m.group(1): float(m.group(2)) for m in re.finditer(
        r'<edge id="([^":][^"]*)"[^>]*>\s*<lane id="[^"]+_0"[^>]*length="([\d.]+)"', net)}
    pickle.dump(edge_len, open(LEN_CACHE, 'wb'))

st = {}
for m in re.finditer(r'<busStop id="([^"]+)" name="([^"]*)" lane="([^"]+)" startPos="([^"]+)" endPos="([^"]+)"',
                     open(f'{SB}/bus_stops.add.xml', encoding='utf-8').read()):
    b, n, l, sp, ep = m.groups()
    st[b] = (n, l.rsplit('_', 1)[0], (float(sp) + float(ep)) / 2)

c = open(route_file, encoding='utf-8').read()
edges = re.search(r'<route edges="([^"]+)"', c).group(1).split()
bstops = re.findall(r'<stop busStop="([^"]+)"', c)
cum = [0.0]
for e in edges:
    cum.append(cum[-1] + edge_len.get(e, 0.0))

pos, ptr = [], 0
for b in bstops:
    ptr = edges.index(st[b][1], ptr)
    pos.append(cum[ptr] + st[b][2])

rstops = json.load(open('/home/user/daejeon_project/public/data/bus/bus_route_stops.json'))[rid]
kak = json.load(open(kakao_file, encoding='utf-8'))
assert len(bstops) == len(rstops) == len(kak) + 1, (len(bstops), len(rstops), len(kak))

def hav(a, b):
    R = 6371000
    p1, p2 = math.radians(a['lat']), math.radians(b['lat'])
    dp, dl = p2 - p1, math.radians(b['lng'] - a['lng'])
    return 2 * R * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))

flag = []
tot_sim = tot_kak = 0
for i, k in enumerate(kak):
    sim = pos[i + 1] - pos[i]
    kd = k['distance']
    tot_sim += sim
    tot_kak += kd or 0
    straight = hav(rstops[i], rstops[i + 1])
    r = sim / kd if kd else None
    if not kd or r > 1.8 or r < 0.4 or abs(sim - kd) > 700:
        flag.append((i, k['from_seq'], k['from_name'], k['to_name'], round(sim), kd, round(straight), round(r, 2) if r else None))
print(f"전체: 시뮬 {tot_sim/1000:.2f}km / 카카오 {tot_kak/1000:.2f}km (비율 {tot_sim/tot_kak:.2f})")
print(f"의심 구간 {len(flag)}개 (비율>1.8 또는 <0.4, 또는 차이 700m 초과)")
for f in flag:
    print(f"  [{f[0]}] seq{f[1]} {f[2]} -> {f[3]}: 시뮬 {f[4]}m / 카카오 {f[5]}m / 직선 {f[6]}m / 비율 {f[7]}")
