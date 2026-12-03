import re, glob, os, sys

SB = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build'
STOPS = f'{SB}/bus_stops_pre_moct.add.xml'   # == Drive bus_stops.add.xml (same size)
NET = f'{SB}/osm_lean_v39.net.xml'           # == Drive net (same size)
DRIVE = '/tmp/finish_drive'
AFFECTED = ['005','006','009','033','035','036','037','038','039','040','042','043','054','067','071']

stops = {}
for m in re.finditer(r'<busStop id="([^"]+)" name="([^"]*)" lane="([^"]+)" startPos="([^"]+)" endPos="([^"]+)"[^>]*>\s*<param key="stopId" value="([^"]+)"',
                     open(STOPS, encoding='utf-8').read()):
    bid, name, lane, sp, ep, sid = m.groups()
    stops[bid] = (name, lane.rsplit('_', 1)[0], sp, ep, sid)

names = dict(re.findall(r'<busStop id="([^"]+)" name="([^"]*)"', open(f'{SB}/bus_stops.add.xml', encoding='utf-8').read()))
names.update({k: v[0] for k, v in stops.items()})

net_edges = set(re.findall(r'<edge id="([^":][^"]*)"', open(NET).read()))

def load(path):
    c = open(path, encoding='utf-8').read()
    edges = re.search(r'<route edges="([^"]+)"', c).group(1).split()
    bstops = re.findall(r'<stop busStop="([^"]+)"', c)
    return edges, bstops

def validate(edges, bstops):
    issues = []
    missing_edges = [e for e in edges if e not in net_edges]
    if missing_edges:
        issues.append(f"네트워크에 없는 엣지 {len(missing_edges)}개: {missing_edges[:5]}")
    ptr = 0
    for b in bstops:
        if b not in stops:
            issues.append(f"정류장 파일에 없는 busStop: {b}")
            continue
        e = stops[b][1]
        try:
            ptr = edges.index(e, ptr)
        except ValueError:
            issues.append(f"{b}({stops[b][0]}) 의 도로 {e} 가 경로에 없음")
    return issues

drive_titles = {l.split('\t')[0].split('_')[1]: l.split('\t')[0] for l in open(f'{DRIVE}/index.tsv', encoding='utf-8')}

def path_for(seq):
    # Drive finish copy: downloaded file if present, else the local file with identical name and size
    t = drive_titles.get(seq)
    if not t:
        return None
    return f'{DRIVE}/{t}' if os.path.exists(f'{DRIVE}/{t}') else f'{SB}/{t}'

print("=== 1) 001~071 완성본이 Drive 정류장/네트워크 기준으로 깨진 곳 ===")
bad = 0
for i in range(1, 72):
    seq = f'{i:03d}'
    p = path_for(seq)
    if not p:
        print(seq, '파일 없음'); bad += 1; continue
    iss = validate(*load(p))
    if iss:
        bad += 1
        print(seq, os.path.basename(p))
        for x in iss: print('   ', x)
print(f"문제 있는 노선: {bad}개")

print("\n=== 2) 32개 재빌드본 vs 이전 완성본 (001~071 해당 15개) ===")
for seq in AFFECTED:
    old_p = path_for(seq)
    new_p = glob.glob(f'{SB}/route_{seq}_*_withstops.rou.xml')[0]
    oe, ob = load(old_p)
    ne, nb = load(new_p)
    gone = [b for b in ob if b not in nb]
    new = [b for b in nb if b not in ob]
    name = lambda b: names.get(b, '?')
    print(f"{seq} {os.path.basename(new_p)}: 정류장 {len(ob)}->{len(nb)}, 엣지 {len(oe)}->{len(ne)}, 경로 {'동일' if oe == ne else '변경'}")
    for b in gone: print(f"    사라진 정류장: {b} ({name(b)})")
    for b in new: print(f"    새로 들어간 정류장: {b} ({name(b)})")
