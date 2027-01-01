"""PARK's sum (gen_park_asm.py): does any pair of the 43 settings a parked FM TONE voice hears stand when both change?
MASTER TUNE, the track's NOTE word and frame slots 25..65; exchanged, and moved by as much up as down; even and odd tracks.
    python3 scripts/park_pairs.py           (numpy; exit 1 if a pair stands more than by chance)
The runner's `park` scene holds the assembled code to sums() on all sixteen tracks."""
import itertools
import sys

M=0xFFFFFFFF
rot=lambda x:((x<<1)|(x>>31))&M
def sums(t,vals):
    s,tune,note=vals[:41],vals[41],vals[42]
    seed=(tune|(note<<16))&M
    if t%2==0:
        r=(rot(seed)+s[0])&M; p=(seed+s[0])&M; w=[(s[i]|(s[i+1]<<16))&M for i in range(1,41,2)]; last=0
    else:
        r=p=seed; w=[(s[i]|(s[i+1]<<16))&M for i in range(0,40,2)]; last=(s[40]<<16)&M
    for x in w: r=(rot(r)+x)&M; p=(p+x)&M
    return ((((p+last)<<8)&M)+p+last+rot(r))&M
if __name__=="__main__":
    import numpy as np
    bad = 0
    rng=np.random.default_rng(3); n=300
    for t in (0,1):
        worst={}; tot=0
        for a,b in itertools.combinations(range(43),2):
            v=[rng.integers(0,65536,n,dtype=np.uint64) for _ in range(43)]; h=sums(t,v)
            u=list(v); u[a],u[b]=v[b],v[a]; k=int(((sums(t,u)==h)&(v[a]!=v[b])).sum())
            d=rng.integers(1,2000,n,dtype=np.uint64); u=list(v); u[a]=(v[a]+d)&0xFFFF; u[b]=(v[b]-d)&0xFFFF
            k2=int((sums(t,u)==h).sum()); tot+=k+k2
            if k or k2: worst[(a,b)]=(k,k2)
        one=0
        for a in range(43):
            v=[rng.integers(0,65536,n,dtype=np.uint64) for _ in range(43)]; u=list(v); u[a]=(v[a]+1)&0xFFFF; one+=int((sums(t,u)==sums(t,v)).sum())
        print("parity",t,"missed",tot,"of",903*n*2,worst,"single",one)
        bad += sum(x > 3 for v_ in worst.values() for x in v_) + one
    sys.exit(1 if bad else 0)
