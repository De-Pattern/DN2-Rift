"""The Stability Auditor (report 90): a trace of the runner's lsoak step (LSOAK_TRACE, with data/r90_harness.diff's peak and
whole words), one line per change of state of the slots named: heard or not, left out or not, stolen, a kill, the ENTRY.

    audit_trace_changes.py TRACE.json SLOT FIRST_BLOCK [MORE_SLOTS ...]

Each line: the block, its ENTRY, where the walk ended, kills on it, the walk's DDR line fills (AUD_CSIM), and for each slot its
output peak, strikes (blocks left out in a row), WHOLE, cost word and stolen mark. Nothing here touches firmware.
"""
import json,sys
p=sys.argv[1]; t=int(sys.argv[2]); a=int(sys.argv[3]); slots=[t]+[int(x) for x in sys.argv[4:]]
D=json.load(open(p)); d=D["blocks"]; print(p,"line",D["line"],"gmode",D["gmode"],"blocks",len(d))
prev=None; pk=d[a-1]["kills"] if a>0 else 0
for b in range(a,len(d)):
    x=d[b]; kd=x["kills"]-pk; pk=x["kills"]
    desc=[]
    for s in slots:
        pe=x.get("peak",{}).get(str(s)); desc.append((s, None if pe is None else round(pe,4), x["strikes"][s], x["whole"][s], x["cost"][s], x["stolen"][s]))
    key=tuple((s, pe is None, (pe or 0)>1e-6, st==0, sto) for s,pe,st,w,c,sto in desc)+(kd, x["entry"])
    if key!=prev:
        fills=(x.get("clk") or [[0]*7])[-1][6]
        print(b,"E",x["entry"],"end",x["end"],"kills+",kd,"fill",fills," ".join(f"[t{s} pk {pe} s{st} W{w} C{c} st{sto}]" for s,pe,st,w,c,sto in desc))
    prev=key
print("worst end", max(x["end"] for x in d[a:]), "at", max(range(a,len(d)), key=lambda i:d[i]["end"]), "kills", d[-1]["kills"])
