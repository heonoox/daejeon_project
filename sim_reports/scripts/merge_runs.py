# 이어 돌린 실행 조각들을 하나로 합침: 조각마다 맡은 시간 구간 [시작, 끝)만 남겨 겹침(재시작 때 다시 돈 구간)을 없앰
#  stops: stopinfo의 started 기준 / edgedata: interval begin 기준 / csv(replan·removed·bus_rescue): 첫 칸(time) 기준
#  tripinfo: arrival 기준(마지막 조각은 끝나지 않은 것도 포함)
# 사용: python3 merge_runs.py 출력폴더 조각폴더:시작:끝 [조각폴더:시작:끝 ...]   (파일은 .xml 또는 .xml.gz 아무거나)
import sys, os, re, gzip
OUT = sys.argv[1]; parts = [(p.split(':')[0], float(p.split(':')[1]), float(p.split(':')[2])) for p in sys.argv[2:]]
os.makedirs(OUT, exist_ok=True)
def op(d, n):
    for f in (f'{d}/{n}', f'{d}/{n}.gz'):
        if os.path.exists(f): return gzip.open(f, 'rt', encoding='utf-8', errors='replace') if f.endswith('.gz') else open(f, encoding='utf-8', errors='replace')
    return None
def lines(fh):  # 강제 종료로 gz 끝이 잘린 경우도 읽은 데까지
    try:
        for l in fh: yield l
    except (EOFError, OSError): return
cnt = {}
o = open(f'{OUT}/stops.xml', 'w', encoding='utf-8'); o.write('<stops>\n')
for d, a, b in parts:
    fh = op(d, 'stops.xml'); n = 0
    for l in lines(fh) if fh else []:
        m = re.search(r'<stopinfo [^>]*started="([\d.]+)"', l)
        if m and a <= float(m.group(1)) < b: o.write(l); n += 1
    cnt[f'stops {d}'] = n
o.write('</stops>\n'); o.close()
for name in ('edgedata.xml', 'edgedata_vdslink.xml'):
    o = open(f'{OUT}/{name}', 'w', encoding='utf-8'); o.write('<meandata>\n')
    for d, a, b in parts:
        fh = op(d, name); keep = False; n = 0
        for l in lines(fh) if fh else []:
            m = re.search(r'<interval [^>]*begin="([\d.]+)"', l)
            if m: keep = a <= float(m.group(1)) < b; n += keep
            if keep and ('<interval' in l or '<edge' in l or '</interval>' in l): o.write(l)
        cnt[f'{name} {d}'] = n
    o.write('</meandata>\n'); o.close()
for name in ('replan.csv', 'removed.csv', 'bus_rescue.csv'):
    o = open(f'{OUT}/{name}', 'w', encoding='utf-8'); head = None
    for d, a, b in parts:
        fh = op(d, name); n = 0
        for l in lines(fh) if fh else []:
            if l.startswith('time,'):
                if head is None: head = l; o.write(l)
                continue
            try: t = float(l.split(',', 1)[0])
            except ValueError: continue
            if a <= t < b: o.write(l); n += 1
        cnt[f'{name} {d}'] = n
    o.close()
NOTRIP = os.environ.get('NOTRIP')  # 1이면 tripinfo는 건너뜀(크고 오래 걸림)
o = open(os.devnull if NOTRIP else f'{OUT}/tripinfo.xml', 'w', encoding='utf-8'); o.write('<tripinfos>\n')
for i, (d, a, b) in enumerate([] if NOTRIP else parts):
    fh = op(d, 'tripinfo.xml'); buf = None; n = 0; last = i == len(parts) - 1
    for l in lines(fh) if fh else []:
        if buf is None:
            if re.match(r'\s*<(tripinfo|personinfo) ', l):
                if l.rstrip().endswith('/>'):
                    m = re.search(r'arrival="([-\d.]+)"', l); t = float(m.group(1)) if m else -1
                    if (a <= t < b) or (last and t < 0): o.write(l); n += 1
                else: buf = [l]
        else:
            buf.append(l)
            if re.match(r'\s*</(tripinfo|personinfo)>', l):
                h = buf[0]; m = re.search(r'duration="([-\d.]+)"', h); dpt = re.search(r'depart="([\d.]+)"', h)
                t = (float(dpt.group(1)) + float(m.group(1))) if m and dpt and float(m.group(1)) >= 0 else -1
                if (a <= t < b) or (last and t < 0): o.writelines(buf); n += 1
                buf = None
    cnt[f'tripinfo {d}'] = n
o.write('</tripinfos>\n'); o.close()
for k, v in cnt.items(): print(k, v)
assert any(v for k, v in cnt.items() if k.startswith('stops')), '정류장 기록이 하나도 없음'
