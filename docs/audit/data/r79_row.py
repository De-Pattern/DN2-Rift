import json,sys
for f in sys.argv[2:]:
    d=json.load(open(f)); B=d['blocks']; t=int(sys.argv[1]); row=''
    for i in range(0,len(B)):
        b=B[i]; pk=b.get('peak',{})
        ran = b['strikes'][t]==0 and b['cost'][t]>0
        row += ('X' if ran and pk.get(str(t),0)>1e-3 else 'x' if ran and pk.get(str(t),0)>1e-4 else 'o' if ran else ('S' if b['stolen'][t] else '.'))
    print(f.split('/')[-1], 'gmode', d['gmode'], 'blocks', len(B), 'worst end', max(b['end'] for b in B), 'kills', B[-1]['kills'])
    print('  '+row)
    first=[i for i,b in enumerate(B) if b.get('peak',{}).get(str(t),0)>1e-3]
    print('  first heard (peak > 0.001):', first[:1], 'struck', [i for i,b in enumerate(B) if b['struck']][:3])
    for i in [0,1,2,10,39,40,41,42,43,44,45,46,50,60,64,65,66,67,68,70,80,100,129]:
        if i<len(B):
            b=B[i]; print('   ',i,'entry',b['entry'],'end',b['end'],'limit',b['limit'],'cnt',b['strikes'][t],'stl',b['stolen'][t],'cost',b['cost'][t],'whole',b['whole'][t],'pk',round(b.get('peak',{}).get(str(t),-1),5))
