"""Static half of the memory map: every absolute data address each generated SHARC source names
(DM(0x...) operands and 32-bit immediates that fall in a data range), by object, against
docs/memmap-footprint.json (what the traces saw) and docs/memmap.json (the reviewed shares).
Read-only; prints a report. Usage: python static_addrs.py REPO"""
import json, pathlib, re, sys, collections
root = pathlib.Path(sys.argv[1])
asm = root / "csrc/waverider/sharc"
code = json.loads((root / "src/dnfw/waverider/sharc_code.json").read_text())
objs = {k: pathlib.Path(v["source"]).name for k, v in code.items() if isinstance(v, dict) and str(v.get("source", "")).endswith(".asm")}
RANGES = (("L1", 0x240000, 0x2E8000), ("L2", 0x20000000, 0x20100000), ("DDR", 0x80000000, 0x9D000000))
def rng(a):
    for n, lo, hi in RANGES:
        if lo <= a < hi: return n
HEX = re.compile(r"0x[0-9a-fA-F]{5,8}\b")
found = {}
for o, f in objs.items():
    s = collections.Counter()
    for line in (asm / f).read_text().splitlines():
        line = line.split("//")[0]
        if "JUMP" in line or "CALL" in line: continue
        for m in HEX.findall(line):
            a = int(m, 16)
            if rng(a): s[a] += 1
    found[o] = s
fp = json.loads((root / "docs/memmap-footprint.json").read_text())["spans"]
fp = {o: [(int(a, 16), int(b, 16)) for a, b in v] for o, v in fp.items()}
shares = [(int(e["lo"], 16), int(e["hi"], 16), set(e["owners"]), e["name"]) for e in json.loads((root / "docs/memmap.json").read_text())["shared"]]
def in_spans(o, a): return any(lo <= a < hi for lo, hi in fp.get(o, ()))
print("== addresses an object names that no trace of that object ever touched ==")
for o, s in found.items():
    miss = sorted(a for a in s if not in_spans(o, a))
    print(f"{o}: names {len(s)} addresses, {len(miss)} outside its traced footprint")
    # coalesce for print
    run = []
    for a in miss:
        if run and a - run[-1][1] <= 0x40: run[-1][1] = a
        else: run.append([a, a])
    for lo, hi in run[:60]: print(f"    {lo:#x}..{hi+4:#x} {rng(lo)}")
print("== RIFT-range addresses named by more than one object, outside the reviewed shares ==")
by = collections.defaultdict(set)
for o, s in found.items():
    for a in s: by[a].add(o)
STOCK_END = 0x2DD52C
multi = sorted(a for a, os_ in by.items() if len(os_) > 1 and (a >= 0x2DD600 or a >= 0x20000000))
run = []
for a in multi:
    owners = by[a]
    ok = any(lo <= a < hi and owners <= sh for lo, hi, sh, _ in shares)
    if ok: continue
    key = tuple(sorted(owners))
    if run and run[-1][2] == key and a - run[-1][1] <= 0x40: run[-1][1] = a
    else: run.append([a, a, key])
for lo, hi, key in run: print(f"    {lo:#x}..{hi+4:#x} {','.join(key)}")
