import sys,re
pat=re.compile(sys.argv[1]); lim=int(sys.argv[2]) if len(sys.argv)>2 else 40
hdr=''; n=0
for i,l in enumerate(open('대화기록/대화_전문.md',encoding='utf-8')):
    if l.startswith('### '): hdr=l.strip()[4:]; continue
    if pat.search(l):
        print(i+1,'|',hdr[:22],'|',l.strip()[:230]); n+=1
        if n>=lim: break
