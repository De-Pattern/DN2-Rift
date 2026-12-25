"""fe2_floor_profile's --json by label of our generated files: where the block's fixed cost sits, on the gate's clock.
    PYTHONPATH=src python scripts/fe3_floor_lines.py out/fe3/floor.json [FILE] [TOP]"""
import bisect, collections, json, pathlib, re, sys
sys.path[:0] = ["src", "scripts"]
from dnfw.waverider import dsp
import sharc_resolve_jumps as R, tempfile
d = json.loads(pathlib.Path(sys.argv[1]).read_text()); top = int(sys.argv[3]) if len(sys.argv) > 3 else 25
SW = {"fascia": dsp.FSC_SW, "smp": dsp.SMP_SW, "perc": dsp.PERC_SW, "mverb": dsp.MVERB_SW, "smear": dsp.SMEAR_SW, "route": dsp.ROUTE_SW}
pcs = {int(k, 16): v for k, v in d["pcs"].items()}; mem = collections.defaultdict(lambda: [0, 0])
for k, n in d["mem"].items():
    pc, reg = k.split(":"); mem[int(pc, 16)][0 if reg == "L2" else 1] += n
for f in (sys.argv[2].split(",") if len(sys.argv) > 2 else SW):
    t = pathlib.Path(f"csrc/waverider/sharc/{f}.asm").read_text()
    with tempfile.TemporaryDirectory() as tmp: t, be, offs = R.resolve(t, SW[f], pathlib.Path(tmp))
    lab = sorted((SW[f] + offs[j] // 2, n) for n, j in R.labels(t).items() if j < len(offs)); xs = [a for a, _ in lab]
    c = collections.defaultdict(lambda: [0, 0, 0])
    for q in set(pcs) | set(mem):
        if SW[f] <= q < SW[f] + len(be) // 2:
            e = c[lab[bisect.bisect_right(xs, q) - 1][1]]; e[0] += pcs.get(q, 0); e[1] += mem[q][0]; e[2] += mem[q][1]
    g = lambda e: e[0] + 0.9 * (4 * e[1] + 10 * e[2])
    print(f"{f}: {sum(map(g, c.values())):,.0f}")
    for n, e in sorted(c.items(), key=lambda x: -g(x[1]))[:top]: print(f"   {n:34s} {g(e):7,.0f}  instr {e[0]:5d} L2 {e[1]:4d} DDR {e[2]:4d}")
