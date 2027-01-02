import re,sys
# per entry: on blocks 30..35, per-slot costs ('b'->next event), the end, checks
for f in sys.argv[1:]:
    for l in open(f):
        m=re.match(r"\s+post (\S+) .*GUARD (\S+) ENTRY (\d+).*killed blocks (\d+), worst end (\d+) = P - TAIL (\S+)",l)
        if m: print("==",m.group(1),m.group(2),m.group(3),"kills",m.group(4),"worst",m.group(5),m.group(6)); continue
        m=re.match(r"\s+b\s*(\d+) (.)(.)(.)\s+end\s+(\d+) \(\s*(\S+)\) checks\s+(\d+)",l)
        if not m or not (30<=int(m.group(1))<=33): continue
        ev=eval(l[l.index(" ev ")+4:])
        bs=[e for e in ev if e[0] in 'boa']
        costs=[]
        for i,e in enumerate(ev):
            if e[0]=='b':
                nx=[x for x in ev[i+1:] if x[0] in ('b','o','a','e')]
                costs.append((e[2], (nx[0][2]-e[2]) if nx else None, nx[0][0] if nx else None))
        print(f"   b{m.group(1)} end {m.group(5)} ({m.group(6)}) checks {m.group(7)} slots(begin,cost,next) {costs}")
