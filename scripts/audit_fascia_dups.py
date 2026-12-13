import json,collections,re
d=json.load(open('../out/fascia_ins.json')); ins=d['ins']; ends=d['ends']; labels=d['labels']
n=len(ins)
lab_at=collections.defaultdict(list)
for nm,i in labels: lab_at[i].append(nm)
size=lambda a,b: ends[b]-ends[a]
# the leaf subs' bodies compared
subs=sorted((i,nm) for nm,i in labels if '_sub_' in nm)
body={}
for j,(i,nm) in enumerate(subs):
    nxt=subs[j+1][0] if j+1<len(subs) else n
    body[nm.replace('wr_fs_sub_','')]=tuple(ins[i:nxt])
grp=collections.defaultdict(list)
for k,v in body.items(): grp[v].append(k)
print('identical leaf bodies:',[v for v in grp.values() if len(v)>1])
def norm(c): return re.sub(r'0x[0-9a-f]+','A',c)
grp=collections.defaultdict(list)
for k,v in body.items(): grp[tuple(map(norm,v))].append(k)
print('identical but for constants/addresses:',[v for v in grp.values() if len(v)>1])
# maximal repeated runs (exact text), greedy longest first, no jumps/labels inside
isbr=[bool(re.search(r'JUMP|CALL|RTS|DO |LCNTR',c)) for c in ins]
W=8
idx=collections.defaultdict(list)
for i in range(n-W+1):
    if any(isbr[i:i+W]) or any((i+k) in lab_at for k in range(1,W)): continue
    idx[tuple(ins[i:i+W])].append(i)
cov=[False]*n; out=[]
cands=sorted(((len(v),k,v) for k,v in idx.items() if len(v)>1), key=lambda x:-x[0])
seen=set()
for cnt,k,v in cands:
    v=[i for i in v if not any(cov[i:i+W])]
    if len(v)<2: continue
    # extend forward while all equal
    L=W
    while True:
        if any(i+L>=n or cov[i+L] or isbr[i+L] or (i+L) in lab_at for i in v): break
        if len({ins[i+L] for i in v})!=1: break
        # non-overlap
        if any(b-a<=L for a,b in zip(v,v[1:])): break
        L+=1
    # drop overlapping occurrences
    keep=[]; last=-10**9
    for i in v:
        if i>=last+L: keep.append(i); last=i
    if len(keep)<2: continue
    for i in keep:
        for q in range(i,i+L): cov[q]=True
    b=size(keep[0],keep[0]+L)
    save=(len(keep)-1)*b - len(keep)*12 - 6
    out.append((save,b,L,len(keep),keep[0],ins[keep[0]][:40]))
out.sort(reverse=True)
tot=sum(s for s,*_ in out if s>0)
print('repeated straight-line runs of >=8 instructions (exact text): groups',len(out),'; bytes if each became a leaf (12 a call, 6 a return):',tot)
for r in out[:25]: print(r)
print('instructions inside such runs:',sum(cov),'of',n)
by=collections.Counter()
for s,b,L,c,i0,t in out:
    if s>0: by[min(L//8*8,64)]+=s
print('saving by run length bucket',sorted(by.items()))
