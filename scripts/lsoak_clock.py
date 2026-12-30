"""LSOAK_CLOCK=A-B in a log, each reading by its place in our code: python scripts/lsoak_clock.py LOG BLOCK (2026-12-29). A label ending in dlw is a deadline check inside a voice"""
import json,re,bisect,sys
labs=[]
for o in ("perc","smp","smear","fascia"):
    d=json.load(open(f"csrc/waverider/sharc/{o}.json")); base=int(d["load_sw"],16); off=d["instruction_offsets"]; n=-1; lab=""
    for l in open(f"csrc/waverider/sharc/{o}.asm"):
        t=l.split("//")[0].strip()
        if t.endswith(".:"): lab=t
        elif t.endswith(";") and not t.startswith("."):
            n+=1; labs.append((base+off[n]//2,o,lab))
labs.sort(); keys=[x[0] for x in labs]; prev=None; B=sys.argv[2]
for l in open(sys.argv[1]):
    m=re.search(r"clock b"+B+r" (\d+) at (0x[0-9a-f]+) limit (\d+) cost (.*)",l)
    if m:
        t=int(m[1]); a=int(m[2],16); k=bisect.bisect_right(keys,a)-1
        print(f"{t:7} +{t-(prev or 25000):6} {labs[k][1]:6} {labs[k][2]:24} {hex(a)} {m[4][:40]}"); prev=t
