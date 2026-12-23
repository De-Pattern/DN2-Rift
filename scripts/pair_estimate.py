"""How many lone loads and stores of the generated DSP text could ride in a compute instruction (SHARC type 4a)? Static count, per label range.
Only memory transfers move, within a straight run; computes, constants, jumps keep their order. NEAR: which offsets count as reachable."""
import collections, re, sys
SRC = sys.argv[1] if len(sys.argv) > 1 else "csrc/waverider/sharc/fascia.asm"
LD = re.compile(r"^[RF](\d+) = DM\((-?\w+), I(\d+)\);$"); ST = re.compile(r"^DM\((-?\w+), I(\d+)\) = [RF](\d+);$")
regs = lambda s: {int(x) for x in re.findall(r"\b[RF](\d+)\b", s)}
def parse(l):
    m = LD.match(l)
    if m: return dict(k="ld", d=int(m[1]), o=int(m[2], 0), i=int(m[3]), r=set(), w={int(m[1])})
    m = ST.match(l)
    if m: return dict(k="st", s=int(m[3]), o=int(m[1], 0), i=int(m[2]), r={int(m[3])}, w=set())
    if re.match(r"^(COMP|IF|JUMP|I\d+ =|CALL|RTS|M\d+|L\d+|DO|\.|\w[\w.]*:)", l) or "EMUCLK" in l or "PM(" in l:
        if l.startswith("COMP"): return dict(k="c", r=regs(l), w=set())
        if re.match(r"^I(\d+) = R", l): return dict(k="i", r=regs(l), w=set(), i=int(re.match(r"^I(\d+)", l)[1]))
        return dict(k="bar")
    if "DM(" in l: return dict(k="mem", r=set(range(16)), w=set(range(16)))
    m = re.match(r"^[RF](\d+) = (.+);$", l)
    if m and "," not in l:
        if re.match(r"^-?[\d.]", m[2]) or re.match(r"^-?0x", m[2]): return dict(k="k", r=set(), w={int(m[1])})
        if re.search(r"BY -?\d", m[2]): return dict(k="s", r=regs(m[2]), w={int(m[1])})
        return dict(k="c", r=regs(m[2]), w={int(m[1])})
    if m: 
        ds = {int(x) for x in re.findall(r"[RF](\d+) =", l)}; return dict(k="c", r=regs(l), w=ds)
    return dict(k="bar")
def ok_move(run, i, j):
    """may transfer i ride in compute j (both in RUN)?"""
    t, c = run[i], run[j]
    lo, hi = (j + 1, i) if j < i else (i + 1, j)
    for x in run[lo:hi]:
        if x["k"] == "mem": return False
        if x["k"] == "i" and x["i"] == t["i"]: return False
        if x["k"] in ("ld", "st") and not x.get("gone") and (x["k"] == "st" or t["k"] == "st"):
            if x["i"] != t["i"] or x["o"] == t["o"]: return False
        if t["k"] == "ld" and (t["d"] in x["r"] or t["d"] in x["w"]): return False
        if t["k"] == "st" and t["s"] in x["w"]: return False
    if t["k"] == "ld":
        if t["d"] in c["w"]: return False
        if j > i and t["d"] in c["r"]: return False
    elif j < i and t["s"] in c["w"]: return False
    return True
def pairs(run, near):
    n = 0
    for i, t in enumerate(run):
        if t["k"] not in ("ld", "st") or not near(t): continue
        for d in range(1, len(run)):
            hit = next((j for j in (i - d, i + d) if 0 <= j < len(run) and run[j]["k"] == "c" and not run[j].get("full") and ok_move(run, i, j)), None)
            if hit is not None: run[hit]["full"] = True; n += 1; break
            if d > 24: break
    return n
def main():
    for name, near in (("offsets as they are", lambda t: -32 <= t["o"] <= 31), ("every scratch word near", lambda t: t["i"] == 5 or -32 <= t["o"] <= 31)):
        tot = collections.Counter(); saved = 0; run = []
        for raw in open(SRC):
            l = raw.split("//")[0].strip()
            if not l: continue
            x = parse(l)
            if x["k"] == "bar":
                saved += pairs(run, near); run = []; tot["bar"] += 1; continue
            run.append(x); tot[x["k"]] += 1
        print(name, "saves", saved, "of", sum(tot.values()), dict(tot))
main()
