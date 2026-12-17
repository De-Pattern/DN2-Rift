import sys,re,collections
sys.path.insert(0,'src')
from dnfw.fascia import program as P
L=P.layout()
asm=open('csrc/waverider/sharc/fascia.asm').read()
lines=[l.split('//')[0] for l in asm.splitlines()]
txt='\n'.join(lines)
use=collections.Counter()
inv={a:n for n,a in L.C.items()}
for m in re.finditer(r'DM\((-?\d+), I5\)', txt):
    a=L.base5+4*int(m.group(1))
    if a in inv: use[inv[a]]+=1
for m in re.finditer(r'DM\(0x([0-9a-f]+)\)', txt):
    a=int(m.group(1),16)
    if a in inv: use['LONG:'+inv[a]]+=1
consts=collections.Counter()
for m in re.finditer(r'\bR\d+ = (-?0x[0-9a-f]+);', txt):
    v=int(m.group(1),16)&0xFFFFFFFF
    consts[v]+=1
pool={v for v in L.pool.values()}
inwin=[n for n in P._sc_order()[:2*P.WIN]]
print('window words', len(inwin))
long_total=sum(v for k,v in use.items() if k.startswith('LONG:'))
print('long accesses', long_total)
print('top long:', [(k,v) for k,v in use.most_common() if k.startswith('LONG:')][:25])
print('top consts:', [(hex(k),v) for k,v in consts.most_common(40)])
# window words with low use
print('low-use window words:', sorted([(use.get(n,0),n) for n in inwin])[:30])

# choose
words=collections.Counter()
for n in P.SC_WORDS:
    words[n]=use.get(n,0)+use.get('LONG:'+n,0)
items=[('w',n,c) for n,c in words.items()]
cur_pool={L.pool[L.C[f"k{i}"]]:k for i,k in enumerate(P.POOL)}
for v,cnt in consts.items():
    if cnt>=6: items.append(('c',v,cnt))
# keep symbolic pool entries
items.append(('c','JBASE',10**6)); items.append(('c','TBASE',10**6))
items.sort(key=lambda x:-x[2])
chosen=items[:128]
hot=[n for t,n,c in chosen if t=='w']
pool=[n for t,n,c in chosen if t=='c']
gain=sum(c for t,n,c in chosen if t=='c' and n not in ('JBASE','TBASE'))
lost=sum(c for t,n,c in items[128:] if t=='w')
print('hot',len(hot),'pool',len(pool),'const uses moved to pool',gain,'word uses now long',lost)
open('/home/claude/lean/window_choice.py','w').write('HOT_WORDS = '+repr(tuple(hot))+'\nPOOL = '+repr(tuple(pool))+'\n')
