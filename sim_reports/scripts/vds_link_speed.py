# VDS 링크 전체 속도 비교: 링크 묶음(도로들 + 교차로 안 구간)을 지나는 데 걸린 시간 합으로 SUMO 링크 속도 = 묶음 길이 / 시간 합
# 사용: python3 vds_link_speed.py <vds_link_chain.json> <edgedata_vdslink.xml[,이어 돌린 파일...]> [시작시 끝시]
import re, sys, json, statistics, collections
C = json.load(open(sys.argv[1])); ed = sys.argv[2]
h0, h1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 24)
V = {f['properties']['sectionId']: f['properties'] for f in json.load(open('/home/user/daejeon_project/public/data/traffic/vds_hourly_volume.geojson'))['features']}
ok = {s: c for s, c in C.items() if 0.6 <= c['chain_len'] / max(c['section_len'], 1) <= 1.6}   # 길이가 VDS 링크와 비슷한 묶음만
TT = collections.defaultdict(dict); LEN = {}; cur = None
for line in (l for f in ed.split(',') for l in open(f)):
    m = re.search(r'<interval begin="([\d.]+)"', line)
    if m: cur = int(float(m.group(1))); continue
    m = re.search(r'<edge id="([^"]+)"[^>]*?traveltime="([\d.]+)"', line)
    if m and cur is not None: TT[cur][m.group(1)] = float(m.group(2))
    m2 = re.search(r'<edge id="([^"]+)"[^>]*?speed="([\d.]+)"[^>]*?traveltime="([\d.]+)"', line)
    if m2 and cur is not None: LEN[m2.group(1)] = float(m2.group(2)) * float(m2.group(3))
rows = collections.defaultdict(list)
for b, tt in sorted(TT.items()):
    h = b // 3600
    if not h0 <= h < h1: continue
    for s, c in ok.items():
        es = c['edges'] + c['internal']
        if not all(e in tt for e in c['edges']): continue
        t = sum(tt.get(e, 0) for e in es); d = sum(LEN.get(e, 0) for e in es) or c['chain_len']
        real = V.get(s, {}).get('weekday', {}).get(f'{h:02d}', {}).get('spd')
        if t > 0 and real: rows[(h, b % 3600 // 900)].append((d / t * 3.6, real))
print(f'링크 {len(ok)}개(길이가 VDS와 비슷한 묶음) 기준')
for (h, q), r in sorted(rows.items()):
    s = statistics.mean(x for x, _ in r); v = statistics.mean(y for _, y in r)
    print(f'{h:02d}:{q * 15:02d} | 실측 {v:.1f} km/h | SUMO 링크 {s:.1f} km/h | 실측 대비 {s / v:.2f} (링크 {len(r)})')
