"""The auditor's: the shapes of our DSP instructions that stock's code never has (2026-12-27, after 0.62-t17's STRATA stop).

A shape is an instruction's form with every field but its immediates, addresses and register numbers (a universal register keeps its group, a
compute its unit and operation, an immediate shift its operation and its count's sign). Stock DN2 1.11 has 1,479. A shape of ours that stock
lacks has never been shown to run on the chip by stock's code: it is either proven by our own releases or it is new, and a new one is where
0.62-t17's shift was (the one shape that build added). Proposed as a ledger in the gate's hwrules step: docs/audit/STABILITY-AUDIT.md, report 86.

    python3 scripts/audit_shapes.py STOCK.sqlite DIGIKIT OBJECTS_DIR [OBJECTS_DIR ...] [--json OUT]

STOCK.sqlite as for audit_encoding_bits.py. Each OBJECTS_DIR holds a tree's csrc/waverider/sharc/*.json; given several, in order, each is
compared with the one before. reader.json is left out (no build places it)."""
import json,sqlite3,collections,glob,sys
D = None
IMM=("addr","data","imm","disp","offset","value","reladdr")
REG=("dreg","ureg","i[","m[","pmi","pmm","dmi","dmm","pmdreg","dmdreg","is[","idis","sureg","dureg","rn","rx","ry","src","dst","srcureg","dstureg")
def shape(form, f, w=None):
    out=[form]
    comp=None; sh=None
    for k,v in sorted(f.items()):
        if k.startswith("compute"):
            comp=(comp or 0)|(v<<(16 if "22:16" in k else 0)); continue
        if k.startswith("shiftimm"):
            sh=(sh or 0)|(v<<(16 if "22:16" in k else 0)); continue
        if k.startswith(IMM): continue
        if k.startswith("ureg") or k.startswith(("sureg","dureg","srcureg","dstureg")):
            out.append((k,v>>4)); continue        # the register group
        if k.startswith(REG): continue
        out.append((k,v))
    if comp is not None: out.append(("compute", comp>>16 if comp>>22&1 else comp>>12))
    if sh is not None: out.append(("shift", sh>>16, sh>>15&1))
    return tuple(out)
def stock_shapes():
    c=sqlite3.connect(STOCK); s=collections.Counter()
    for form,fields in c.execute("select form,fields from insn where aligned=1 and function_sw is not null and confidence='confident'"):
        s[shape(form,json.loads(fields) if fields else {})]+=1
    return s
def our_shapes(d):
    s=collections.defaultdict(list)
    for p in sorted(glob.glob(d+'/*.json')):
        o=json.load(open(p))
        if 'instruction_offsets' not in o or p.endswith('/reader.json'): continue
        b=bytes.fromhex(o['object_parcels_be']); offs=o['instruction_offsets']
        mem=b"".join(b[i:i+2][::-1] for i in range(0,len(b),2))
        for at,end in zip(offs,offs[1:]+[len(b)]):
            g=D.decode_confident(mem,at); s[shape(g.type_name,g.fields)].append((p.split('/')[-1][:-5],at,b[at:end].hex()))
    return s
if __name__=="__main__":
    out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    args = [a for a in sys.argv[1:] if a != "--json" and a != out]
    STOCK, dk, dirs = args[0], args[1], args[2:]
    sys.path.insert(0, dk + "/tools"); sys.path.insert(0, dk)
    import sharc_disasm as D
    st=stock_shapes(); print("stock shapes",len(st))
    prev=None
    for d in dirs:
        o=our_shapes(d); new=[k for k in o if k not in st]
        print(d.split('/')[-1], "shapes",len(o),"not in stock",len(new),"instructions of those",sum(len(o[k]) for k in new))
        if prev is not None:
            for k in o:
                if k not in prev: print("   new since the one before:",k, len(o[k]), o[k][0], "IN STOCK" if k in st else "not in stock")
        prev=o
    if out:
        json.dump({repr(k):[len(v),v[0]] for k,v in sorted(o.items(), key=lambda kv: -len(kv[1])) if k not in st}, open(out,'w'), indent=0)
