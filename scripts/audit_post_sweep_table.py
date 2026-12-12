import json,glob,os
rows=[]
for f in sorted(glob.glob('sweep/*.json')):
    d=json.load(open(f)); t=d['results']['ENTRY 60000']['table']; by={r['b']:r for r in t}
    def m(r):
        if not r['before'] or not r['after']: return None
        st=r['before'][0]; cost=r['after'][0]-st
        pre=(r['first_check']-st) if r['first_check'] else None
        post=(r['end']-r['last_check']) if r['last_check'] else None
        gap=max((b-a for a,b in zip(r['dead_times'],r['dead_times'][1:])),default=None)
        return dict(cost=cost,checks=r['checks'],pre=pre,post=post,gap=gap,tail=r['end']-r['after'][0])
    s=m(by[2]); su=[m(by[b]) for b in (3,4,5) if b in by]; su=[x for x in su if x]
    rows.append((os.path.basename(f)[:-5],s,su))
print("| patch | strike: cost | checks | to the first check | from the last check to OURS_END | widest gap between checks | block after: cost | to the first check | held: cost | to the first check | last check to OURS_END |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
mx=dict(pre=0,post=0,unc=0,cost=0)
out={}
for n,s,su in rows:
    a=su[0] if su else None; h=su[-1] if su else None
    f=lambda x,k: '-' if (x is None or x.get(k) is None) else f"{x[k]:,}"
    print(f"| {n} | {f(s,'cost')} | {f(s,'checks')} | {f(s,'pre')} | {f(s,'post')} | {f(s,'gap')} | {f(a,'cost')} | {f(a,'pre')} | {f(h,'cost')} | {f(h,'pre')} | {f(h,'post')} |")
    out[n]=dict(strike=s,after=a,held=h)
    for x in (s,a,h):
        if x and x['pre'] is not None:
            mx['pre']=max(mx['pre'],x['pre']); mx['post']=max(mx['post'],x['post']); mx['unc']=max(mx['unc'],x['pre']+x['post'])
        if x: mx['cost']=max(mx['cost'],x['cost'])
print(mx)
json.dump(dict(rows=out,max=mx),open('fascia_uncuttable_k1.json','w'),indent=1)
