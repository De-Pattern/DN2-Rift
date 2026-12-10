import re,sys,glob,collections
alu=re.compile(r"^\s+R(\d+) = (R\d+ (\+|-) (R\d+|1));")
jr=re.compile(r"^\s+IF (LT|LE|GE|GT|EQ|NE) JUMP")
tot=collections.Counter()
for f in sorted(glob.glob("csrc/waverider/sharc/*.asm")):
    L=open(f).read().split("\n")
    for n in range(len(L)-1):
        m=alu.match(L[n]); j=jr.match(L[n+1])
        if m and j:
            sgn=j.group(1) in("LT","LE","GE","GT")
            tot[(f.split("/")[-1], "signed" if sgn else "eqne", "dec" if m.group(4)=="1" and m.group(3)=="-" else "other")]+=1
            if sgn and "-v" in sys.argv:
                print(f.split("/")[-1],n+1,"|"," / ".join(x.strip()[:60] for x in L[max(0,n-4):n+2]))
for k,v in sorted(tot.items()): print(k,v)
