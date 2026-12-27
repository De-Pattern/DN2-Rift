import json,sys
t=int(sys.argv[1])
for f in sys.argv[2:]:
    d=json.load(open(f)); B=d['blocks']; row=''
    for i,b in enumerate(B):
        pk=b.get('peak',{}).get(str(t),0); ran = b['strikes'][t]==0 and b['cost'][t]>0
        row += ('X' if ran and pk>1e-3 else 'x' if ran and pk>1e-4 else 'o' if ran else ('S' if b['stolen'][t] else '.'))
    ends=[b['end'] for b in B if b['end']<0x80000000]
    print(f.split('/')[-1],'gmode',d['gmode'],'blocks',len(B),'line',d.get('line'),'worst end',max(ends),'at',ends.index(max(ends)),'kills',B[-1]['kills'])
    for k in range(0,len(row),40): print('  %3d %s'%(k,row[k:k+40]))
    print('  struck',[i for i,b in enumerate(B) if b['struck']],'first >1e-3',[i for i,b in enumerate(B) if b.get('peak',{}).get(str(t),0)>1e-3][:1])
    big=[(i,b['cost'][t]) for i,b in enumerate(B) if b['cost'][t]>12000]
    print('  blocks costing over 12,000:',big[:8])
    if len(sys.argv)>2 and '-v' in sys.argv: pass
