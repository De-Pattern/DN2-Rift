"""REVIEW-v0.62-t18, third pass: every immediate shift (type 6, plain and beside a memory move) in the DSP objects of a commit, by form, shift code, sign and
the four bits above the count; the ones whose upper bits are not the sign. No emulator, no stock file. Usage (from the repository): python3 docs/qa/data/t18_shift_census.py REV"""
import json,sys,subprocess,collections
sys.path.insert(0,'scripts')
rev=sys.argv[1]
names=subprocess.run(['git','ls-tree','-r','--name-only',rev,'csrc/waverider/sharc'],capture_output=True,text=True).stdout.split()
tot=collections.Counter(); bad=[]
def objs():
    for n in names:
        if n.endswith('.json'):
            o=json.loads(subprocess.run(['git','show',f'{rev}:{n}'],capture_output=True,text=True).stdout)
            if 'object_parcels_be' in o and 'instruction_offsets' in o: yield n.split('/')[-1],o
    sc=json.loads(subprocess.run(['git','show',f'{rev}:src/dnfw/waverider/sharc_code.json'],capture_output=True,text=True).stdout)
    for k,o in sc.items():
        if isinstance(o,dict) and 'object_parcels_be' in o: yield 'sharc_code:'+k,o
for name,o in objs():
    b=bytes.fromhex(o['object_parcels_be']); offs=o.get('instruction_offsets')
    if not offs: tot[(name,'NO OFFSETS')]+=1; continue
    for at,end in zip(offs,offs[1:]+[len(b)]):
        if end-at!=6: continue
        w=int.from_bytes(b[at:end],'big')
        a=w>>44==0b1000; p=(w>>40==2 and (w>>32)&1==0)
        if not(a or p): continue
        op=(w>>16)&0x7f; neg=(w>>15)&1; ex=(w>>27)&15; cond=(w>>33)&31
        key=(name,'6a' if a else 'plain',f'op{op:02x}','neg' if neg else 'pos',f'ex{ex:x}','condTRUE' if cond==31 else f'cond{cond}')
        tot[key]+=1
        if op in(0,1,8,9) and ex!=(15 if neg else 0): bad.append((name,hex(at),b[at:end].hex()))
agg=collections.Counter()
for k,v in tot.items(): agg[k[1:]]+=v
for k,v in sorted(agg.items()): print(v,*k)
print('per object with type6:',sorted({k[0] for k in tot}))
print('OFFENDERS',len(bad)); [print(' ',x) for x in bad[:40]]
