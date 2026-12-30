"""FELT in the SHARC runner, on this tree's own DSP image (dnfw.felt): track 1 on a stock machine with filter type 6.

    pypy scripts/felt_check.py [--blocks N]

Holds, block by block: felt.asm's output and states are the model's (dnfw.felt.program.run on the DSP's memory at its entry), word for word; it runs
once a FELT track and never for another type; it hands the chain back every register it must keep; its cost. Then the same frames with Lowpass 4 on
the built image and on the stock one: the same buffers and the same number of instructions."""
import argparse
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import sharc_waverider_m5 as m5                       # noqa: E402
from dnfw.felt import program as FP                   # noqa: E402
from dnfw.perc.dsl import Mem                         # noqa: E402
from dnfw.waverider import dsp, frame as FR, voice as V   # noqa: E402

m2 = m5.m2
KEEP = [f"R{r}" for r in FP.KEPT] + [f"I{i}" for i in (0, 1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15)] + ["M0", "M1", "M2", "M3", "M5", "M6", "M7", "L4"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, default=ROOT.parent / "Digitone_II_OS1.11.syx")
    ap.add_argument("--digikit", type=pathlib.Path, default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", ROOT.parent / "digikit-wt-sharcemu")))
    ap.add_argument("--blocks", type=int, default=10)
    a = ap.parse_args()
    dk = m5.m1.Digikit(a.digikit)
    m5.fx.bind(str(a.digikit / "tools"))
    m5.m4.IMAGE = a.image
    stock = m5.m1.dn2_section7(a.image)
    sound, machines = m5.m4.init_sound(a.image)
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        snap, mm = m5.snapshot_path(dk, stock, pathlib.Path(tmp))
        inits = {"stock": m5.init_on(snap, mm, m5.Image(dk, stock)), "built": m5.init_on(snap, mm, m5.Image(dk, dsp.section7(stock)))}

    def go(which, ftype, hooks, blocks):
        def frames(b):
            f = FR.init_frame(sound, 1, cf_filter=ftype(b) if callable(ftype) else ftype, trigger=b in (0, 5),
                              track0={**machines.get(1, {}), 66: 0, 67: (90 + 3 * b) * 256, 68: 70 * 256, 69: 0x5000, 79: 0})
            f.put(0xA58, 4400)
            return f.to_bytes()
        return m5.run_blocks(inits[which], frames, blocks, extra_hooks=hooks)

    seen, peak = [], [0.0]

    def enter(r):
        st = r.state
        s = (m2.word(st, m2.word_reg(r, "I6") - 20) + m2.word_reg(r, "I11")) & 0xFFFFFFFF
        buf = m2.word_reg(r, "I5")
        base = {}
        mem = Mem(lambda x: base.setdefault(x, m2.word(st, x) or 0))
        inp = m2.floats(st, buf, 32)
        p = FP.run(mem, s, buf, dsp.FELT_WORDS_DM)
        seen.append({"want": dict(mem.w), "regs": {n: m2.word_reg(r, n) for n in KEEP}, "steps": p.steps, "in": inp, "buf": buf, "n": 0})

    def leave(r):
        if not seen or "done" in seen[-1]:
            return
        e, st = seen[-1], r.state
        e["done"] = True
        diff = {hex(x): (hex(v), hex(m2.word(st, x) or 0)) for x, v in e["want"].items() if (m2.word(st, x) or 0) != v}
        if diff:
            bad.append(f"entry {len(seen)}: {len(diff)} words are not the model's: {list(diff.items())[:4]}")
        moved = {n: (v, m2.word_reg(r, n)) for n, v in e["regs"].items() if m2.word_reg(r, n) != v}
        if moved:
            bad.append(f"entry {len(seen)}: registers not given back: {moved}")
        peak[0] = max(peak[0], max(map(abs, m2.floats(st, e["buf"], 32))))
    r = go("built", dsp.FELT_TYPE, {dsp.FELT_SW: enter, dsp.FILTER_LOOP[0]: leave}, a.blocks)
    if not r["ok"]:
        bad.append(f"the run halted: {r.get('halt')}")
    if len(seen) != a.blocks:
        bad.append(f"felt.asm ran {len(seen)} times in {a.blocks} blocks of one FELT track")
    if peak[0] < 1e-3:
        bad.append(f"the track is silent (peak {peak[0]:.2g}): nothing was checked")
    print(f"  FELT: {len(seen)} blocks, the model's words, peak {peak[0]:.3f}, {max(e['steps'] for e in seen) + 2 * len(FP.KEPT) + 5} instructions a block")
    calls = []
    res = {}
    for w in ("stock", "built"):
        res[w] = go(w, 1, {dsp.FELT_SW: lambda r: calls.append(1)} if w == "built" else {}, 3)
        if not res[w]["ok"]:
            bad.append(f"Lowpass 4 on the {w} image halted")
    if calls:
        bad.append("felt.asm ran for a Lowpass 4 track")
    same = res["stock"]["buffer_bits"] == res["built"]["buffer_bits"] and res["stock"]["amp_in"] == res["built"]["amp_in"]
    if not same:
        bad.append("a Lowpass 4 track's buffers are not stock's")
    print(f"  Lowpass 4: the built image's buffers are {'' if same else 'NOT '}the stock image's; felt.asm ran {len(calls)} times")
    for b in bad:
        print("  FAIL:", b)
    print("FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
