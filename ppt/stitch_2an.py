# ② 합본: 00~08시 = 40번, 09~17시 = 43번(② 수정), 18시~ = 40번. ①은 day.md 왼쪽 값.
# 시간대 이어 붙이기 규칙: 17시 차량 합계(버스·트램·지하철 탄 사람)는 ② 값(수정판 기록이 17:56에서 끝나 덜 셈), 만차는 하루 모두 ② 값
import re, json
def parse(path, start=None, stop=None):
    L=open(path,encoding='utf-8').read().split('\n'); out={}; sec=None; on=start is None
    for l in L:
        if start and l.startswith(start): on=True; continue
        if stop and l.startswith(stop): on=False
        if not on: continue
        if l.startswith('### '): sec=l[4:].split(' (')[0].strip(); out.setdefault(sec,{}); hdr=None; continue
        if sec and l.startswith('| 시 '): hdr=[c.strip() for c in l.strip('|').split('|')]; out[sec]['_h']=hdr; continue
        m=re.match(r'\| (\d\d) \|',l)
        if sec and m:
            cells=[c.strip() for c in l.strip('|').split('|')][1:]
            out[sec][int(m.group(1))]=[tuple(x.strip() for x in c.split('→')) if '→' in c else (c,c) for c in cells]
    return out
import sys
# 사용: python3 ppt/stitch_2an.py <SUMO_2_결과_비교_하루.md> <SUMO_2_43번_변경과_결과.md>  (optimistic-euler 브랜치 sim_reports/)
D=parse(sys.argv[1]); A=parse(sys.argv[2],'## 부록 A','## 부록 B')
num=lambda x: float(x.replace(',','')) if x not in ('','—','-') else None
def col(sec,name,src,side,h):
    T=src.get(sec,{}); hdr=T.get('_h')
    if not hdr or h not in T: return None
    return num(T[h][hdr.index(name)-1][side])
def stitched(sec,name,h):   # (①, ②=40, 합본)
    one=col(sec,name,D,0,h); s40=col(sec,name,D,1,h)
    mix=col(sec,name,A,1,h) if 9<=h<=17 else s40
    if sec.startswith('차량별') and (h==17 or name.startswith('만차')): mix=s40   # 수정판 기록이 덜 끝난 값
    return one,s40,mix
if __name__=='__main__':
    # 같은 40번 값이 두 문서에서 같은지
    bad=0
    for sec in A:
        for h in range(9,18):
            for name in A[sec].get('_h',[])[1:]:
                a=col(sec,name,A,0,h); d=col(sec,name,D,1,h)
                if a is not None and d is not None and abs(a-d)>0.51: bad+=1; print('다름',sec,name,h,a,d) if bad<8 else None
    print('40번 값 불일치', bad)
    def tot(sec,name,hrs=range(4,25)):
        r=[stitched(sec,name,h) for h in hrs]; return [sum(x[i] or 0 for x in r) for i in range(3)]
    for sec in ['석교 가는 방향','석교 오는 방향','산성 가는 방향','산성 오는 방향']:
        print(sec, '탄 사람', tot(sec,'탄 사람'), '만차', tot(sec,'만차(57명) 운행'), '최대재차', max(stitched(sec,'최대 재차',h)[2] or 0 for h in range(4,25)))
    for sec in ['201번','106번','605번','706번']:
        print(sec,'탄',tot(sec,'탄 사람'),'포기',tot(sec,'이 노선 정류장에서 포기'),'포기16-19',tot(sec,'이 노선 정류장에서 포기',range(16,20)))
    for n in ['보문산공원 탐','버드내네거리 탐','유천 탐']: print(n, tot('④ 트램역 3곳',n))
    for n in ['버스 운행(지선 포함)','버스 탄 사람','트램 탄 사람','지하철 탄 사람','만차(57명) 버스 운행']: print(n, tot('차량별 탄 사람·만차',n))
