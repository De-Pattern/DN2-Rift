import re,sys
# per block: number of slots run ('o' after 'b'), how many cost > 10000 (clearing), end
cur=None
for l in open(sys.argv[1]):
    m=re.match(r"\s+post (\S+) .*GUARD (\S+) ENTRY (\d+).*worst end (\d+)",l)
    if m: print("==",m.group(0).strip()[:160]); continue
    m=re.match(r"\s+b\s*(\d+) (.)(.)(.)\s+end\s+(\d+)",l)
    if not m: continue
    b=int(m.group(1)); end=int(m.group(5))
    ev=eval(l[l.index(" ev ")+4:])
    run=clr=0; costs=[]
    for i,e in enumerate(ev):
        if e[0]=='o':
            c=e[2]-ev[i-1][2]; run+=1; costs.append(c)
            if c>10000: clr+=1
    key=(run,clr)
    if key!=cur or m.group(2)=='S':
        print(f"  b{b:3d} {m.group(2)} run {run:2d} clearing(>10k) {clr:2d} end {end} costs {costs}"); cur=key
