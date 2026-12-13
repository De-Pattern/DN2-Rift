import json,re,collections,sys
spec=json.load(open('csrc/waverider/sharc/fascia.json'))
raw=open('csrc/waverider/sharc/fascia.asm').read().splitlines()
offs=spec['instruction_offsets']
k=0; labels=[]; ins=[]; cm=[]
for ln in raw:
    c=ln.split('//',1)[0].strip()
    if not c or c.startswith('.'): continue
    if c.endswith(':'):
        labels.append((c[:-1].rstrip('.'),k)); continue
    ins.append(c); cm.append(ln.split('//',1)[1].strip() if '//' in ln else ''); k+=1
ends=offs+[159610]
uses=collections.Counter(m.group(1) for c in cm for m in [re.search(r'-> (wr_fs_sub_\w+)',c)] if m)
subs=sorted((i,n) for n,i in labels if '_sub_' in n)
print('subs',len(subs),'first at byte',ends[subs[0][0]],'of 159610: subs total',159610-ends[subs[0][0]])
rows=[]
for j,(i,n) in enumerate(subs):
    nxt=subs[j+1][0] if j+1<len(subs) else len(ins)
    rows.append((ends[nxt]-ends[i],n.replace('wr_fs_sub_',''),uses[n]))
for r in sorted(rows,reverse=True): print(r)
# gskip / gskipped copies
gs=[(n,i) for n,i in labels if re.search(r'gskip',n)]
print(gs)
json.dump({'ins':ins,'ends':ends,'labels':labels},open('../out/fascia_ins.json','w'))
