"""Every stretch perc.asmopt rebuilt, run in the SHARC emulator beside the stretch it replaces, on random registers and memory:
the live registers, the pointers and every word written must come out the same. (asmopt's own check is symbolic and shares its
reading of the instructions; this one is the emulator's.)
    pypy scripts/asmopt_concrete.py --image ../Digitone_II_OS1.11.syx --pairs out/asmopt_pairs.json [--part K/N] [--runs 2]
"""
import argparse, json, pathlib, random, struct, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from dnfw.image import bootstream, sharc_object
from dnfw.waverider import dsp
from dnfw.perc import asmopt as A
ap = argparse.ArgumentParser(); ap.add_argument("--image", type=pathlib.Path, required=True)
ap.add_argument("--digikit", type=pathlib.Path, default=ROOT.parent / "digikit-wt-sharcemu"); ap.add_argument("--pairs", type=pathlib.Path, required=True)
ap.add_argument("--part", default="0/1"); ap.add_argument("--runs", type=int, default=2); a = ap.parse_args()
k, n = map(int, a.part.split("/"))
pairs = [p for p in json.loads(a.pairs.read_text()) if p[0] != p[1]][k::n]
import sharc_waverider_m3 as m3
from sharc_waverider_m3 import fx, m1, m2
import sharc_resolve_jumps as R
def text(which):
    o = [".SECTION/PM seg_pmco;", ".GLOBAL wr_t.;", "wr_t.:"]
    for j, p in enumerate(pairs):
        o += [f".GLOBAL wr_s{j}.;", f"wr_s{j}.:"] + ["      " + t for t in p[which]] + ["      NOP;", f".GLOBAL wr_e{j}.;", f"wr_e{j}.:", "      NOP;"]
    return "\n".join(o + [".wr_t..end:", "      .type wr_t.,STT_FUNC;", ""])
LOAD = [dsp.FSC_L2_LOAD, dsp.FSC_L2_LOAD]
code, at = [], []
for w in (0, 1):
    with tempfile.TemporaryDirectory() as tmp:
        src, be, offs = R.resolve(text(w), dsp.FSC_SW, pathlib.Path(tmp))
    at.append({nm: dsp.FSC_SW + offs[j] // 2 for nm, j in R.labels(src).items() if j < len(offs)}); code.append(be)
dk = m1.Digikit(a.digikit); fx.bind(str(a.digikit / "tools"))
import sharc_waverider_m5 as m5
base = m1.dn2_section7(a.image)
run = []
for be in code:
    mem = dk.ldr.LoadedMemory.from_stream(bootstream.insert_before_final(base, bootstream.block(dsp.FSC_L2_LOAD, sharc_object.load_bytes(be))))
    run.append(fx.sr.Runner(mem, dsp.FSC_SW, regs={"M5": 0, "M6": 1, "M7": 0xFFFFFFFF, "M13": 0, "M14": 1, "M15": 0xFFFFFFFF, "MODE1": 0}, explicit_memory_model=True, approx_recips=True, follow_loaded_calls=True, max_call_depth=64))
f2b = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
def val(rng, kind):
    if kind == "i": return rng.choice((rng.randrange(64), rng.getrandbits(32), rng.randrange(-40, 40) & 0xFFFFFFFF))
    return f2b(rng.choice((rng.uniform(-2, 2), rng.uniform(-200, 200), rng.uniform(-1e-3, 1e-3), 0.0)))
bad = both = flagged = 0; seen = set()
nan = lambda v: v is not None and (v & 0x7F800000) == 0x7F800000 and v & 0x7FFFFF
for j, (src, new, live, w5) in enumerate(pairs):
    live = int(live)
    for r_ in range(a.runs):
        rng = random.Random(j * 1000 + r_)
        # a register or word is an integer where the stretch uses it as one
        ints = set()
        import re
        for t in src:
            if not re.search(r"\bF\d", t): ints |= {int(x) for x in re.findall(r"\bR(\d+)\b", t.split("=", 1)[-1])}
        regs = [val(rng, "i" if q in ints and rng.random() < .8 else "f") for q in range(16)]
        bases = [0x2E5000 - 0x400 * i for i in range(5)] + [A.BASE5]
        ptr = [0x2E4000 + 4 * rng.randrange(300) for _ in range(8)]
        for q in {int(m.group(1)) for t in src for m in re.finditer(r"I[0-5] = R(\d+);", t)}:
            if q not in {x.d for t in src for x in [A.parse(t)] if x and x.d is not None}: regs[q] = ptr[q % 8]
        words = {}
        for t in src:
            for q in A.split(t):
                x = A.parse(q.strip() + ";")
                if x and x.k in ("ld", "st") and x.x[0] == "a": words[x.x[1]] = val(rng, "f")
        res = []
        for w in (0, 1):
            s = run[w].state; rr = random.Random(j * 77 + r_)
            touched = list(words)
            for b in bases[:5]:
                touched += [b + 4 * q for q in range(-40, 104)]
            touched += [A.BASE5 + 4 * q for q in range(-64, 700)] if j % 1 == 0 else []
            touched += [0x2E4000 + 4 * q for q in range(-40, 380)]
            for q in touched: m2.poke(s, q, words[q] if q in words else val(rr, rr.choice("fffi")))
            for q in range(16): s.uregs[fx.UREG_CODES[f"R{q}"]] = fx.Const(regs[q])
            for q in range(6): s.uregs[fx.UREG_CODES[f"I{q}"]] = fx.Const(bases[q])
            s.uregs[fx.UREG_CODES["ASTATX"]] = fx.Const(0)
            s.pc_sw = at[w][f"wr_s{j}"]
            try: o = fx.run(run[w], 4000, fx.Fixups(), stop_at=(at[w][f"wr_e{j}"],))
            except Exception as e: o = ("raise", repr(e)[:100])
            if o[0] != "stop":
                res.append(("stopped", str(o[0]), str(getattr(o[1], "reason", o[1]))[:100])); continue
            g = lambda nm: m2.word_reg(run[w], nm)
            fv = s.uregs[fx.UREG_CODES['ASTATX']]; fl_ = (fv.value & 0xF if isinstance(fv, fx.Const) else 'unknown') if live >> 16 & 1 else None
            res.append(({q: g(f"R{q}") for q in range(16) if live >> q & 1}, [g(f"I{q}") for q in range(6)], {q: m2.word(s, q) for q in touched}, fl_))
        x, y = res
        why = None
        if x[0] == "stopped" or y[0] == "stopped":
            both += x[0] == y[0]; first = x if x[0] == y[0] and both == 1 else None
            if first: print("  not run in either:", first, src[:6], flush=True)
            if x[0] != y[0]: why = f"{x if x[0] == 'stopped' else y}"
        else:
            eq = lambda p, q: p == q or (nan(p) and nan(q))
            d = [f"R{q}: {x[0][q]:#x} {y[0][q]:#x}" for q in x[0] if not eq(x[0][q], y[0][q])]
            d += [f"I{q}" for q in range(6) if x[1][q] != y[1][q]]
            if x[3] != y[3] and 'unknown' not in (x[3], y[3]): d.append(f"flags {x[3]} {y[3]}")
            flagged += x[3] not in (None, 'unknown') and y[3] != 'unknown'; seen.add(x[3])
            for q in x[2]:
                if not eq(x[2][q], y[2][q]):
                    kk = A.awin(q)
                    if w5 and kk is not None and not live >> (A.WORDS_AT + kk - A.WLO) & 1: continue
                    d.append(f"[{q:#x} k {(q - A.BASE5) // 4}]: {x[2][q]} {y[2][q]}")
            if d: why = "; ".join(d[:4])
        if why:
            bad += 1
            if bad <= 6: print(f"--- segment {j} run {r_}: {why}\n  WAS " + " ".join(src[:60]) + "\n  NOW " + " ".join(new[:60]), flush=True)
            break
print(f"part {a.part}: {len(pairs)} rebuilt stretches, {bad} differ, {both} runs stopped in both; flags compared in {flagged}, values {sorted(map(str, seen))}", flush=True)
raise SystemExit(bad > 0)
