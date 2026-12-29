import sys, numpy as np
sys.path.insert(0,'src')
from dnfw.junction import live as L
L.EVEN_PUSH = float(sys.argv[1])
from dnfw.junction import bench as B
C=L.CHOICES
def at(c,n):
    ks=[k for k in range(128) if L.option(c,k)==C[c].index(n)]; return ks[len(ks)//2]
for ty,pick in (("SNARE","EDGE"),("KICK","AUTO"),("HAT","CURR")):
    kn=[int(x) for x in L.knobs(ty,INJ=at("INJ","SCATTER"),PICK=at("PICK",pick),BEHV=at("BEHV","COLL"))]
    dsp=B.Dsp(); st=[]
    for k in range(4):
        f=B.Frame(); f.dd(0,B.knobs_words(kn),60.0,k==1,127); dsp.block(f,[0]); st.append(dsp.steps)
    print(sys.argv[1],ty,pick,st)
