"""Stock's DSP code as instruction fields: python scripts/dis_sw.py SECTION7 LO HI"""
import sys,os,struct
sys.path.insert(0,os.path.expanduser("~/dn2/digikit-wt-sharcemu/tools"))
import sharc_disasm as d
s=open(sys.argv[1],"rb").read(); lo,hi=int(sys.argv[2],0),int(sys.argv[3],0); base=0x5ff5a-0x1c2af7*2
def h(f,*n):
    v=0
    for a,w in n: v=v<<w|f[a]
    return v
pc=lo
while pc<hi:
    for i in d.disassemble(s,base+2*pc,1):
        f=i.fields or {}; x=[]
        for k in list(f):
            if k.endswith("[31:16]") and k[:-7]+"[15:0]" in f: x.append(f"{k[:-7]}={f[k]<<16|f[k[:-7]+'[15:0]']:#x}")
            elif k.endswith("[15:0]") and k[:-6]+"[31:16]" in f: pass
            elif k.startswith("cond") and f[k]==31: pass
            else: x.append(f"{k.split('[')[0]}={f[k]:#x}")
        print(f"{pc:#x} {i.type_name} "+" ".join(x)); pc+=max(1,i.length_bytes//2)
        if i.kind=="unknown": pc=hi
