"""Fresh Eyes 2 (2026-12-23): where a block with nothing sounding goes. The per-block routine (sw 0x1c2712, what the runner
runs: the unpack, the machines, RIFT's walk and stages, the voice chains, the mix) on this tree's image, a few blocks with
no note, the last one profiled: instructions and L2 / DDR accesses by the PC making them, summed by code object and by
64-instruction bin. Cycles on the fitted clock (instructions + 3.6 L2 + 3.76 DDR, DN2 mk2's audit) and the gate's
(instructions + 0.9 x (4 L2 + 10 DDR)).

    pypy scripts/fe2_floor_profile.py --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu [--scene midi|fm|rift8]

Scenes: midi = sixteen MIDI voices (no engine renders: the floor); fm = sixteen idle FM TONE voices, park not run;
fmpark = the same with park.asm run (after PARK_BLOCKS they are parked); rift8 = eight idle RIFT walk tracks (FASCIA) and
eight MIDI.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sharc_waverider_m5 as R                                   # noqa: E402
from sharc_waverider_m5 import dsp, fx, m1, m2, m4               # noqa: E402


def spans():
    """(name, lo sw, hi sw) of every code object of ours, then stock's two code regions."""
    out = []
    spec = json.loads(dsp.CODE.read_text(encoding="utf-8"))
    for name, v in spec.items():
        if isinstance(v, dict) and v.get("load_sw"):
            lo = int(v["load_sw"], 16)
            out.append((name, lo, lo + len(v["object_parcels_be"]) // 4 + 1))
    out.append(("stock L1 code", 0x1C0000, 0x1CE000))
    out.append(("stock L2 code", 0xB80000, 0xB8F440))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--scene", default="midi")
    ap.add_argument("--blocks", type=int, default=4)
    ap.add_argument("--top", type=int, default=45)
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    dk = m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    m4.IMAGE = a.image
    stock = m1.dn2_section7(a.image)
    sound, machines = m4.init_sound(a.image)
    img = R.Image(dk, dsp.section7(stock))
    R.OUT.mkdir(parents=True, exist_ok=True)
    counts, _undo = R._count_memory()
    blocks = a.blocks
    if a.scene == "midi":
        fb = lambda b: R.FR.init_frame(sound, 4, trigger=False, track0={}).to_bytes()          # noqa: E731
        m4.PARK = False
    elif a.scene in ("fm", "fmpark"):
        def fb(b):
            f = R.base_frame(sound, machines, t0=0, others={t: 0 for t in range(1, 16)}, trigger=False)
            f.sound(0, machines.get(0, {}))
            return f.to_bytes()
        m4.PARK = a.scene == "fmpark"
        if m4.PARK:
            blocks = max(blocks, dsp.PARK_BLOCKS + 4)
    elif a.scene == "rift8":
        FSM = R.FSM
        def fb(b):
            f = R.FR.init_frame(sound, FSM.TYPE, trigger=False, track0={})
            for t in range(1, 8):
                f.header(R.FR.MACHINE, t, FSM.TYPE)
            return f.to_bytes()
        m4.PARK = False
    else:
        raise SystemExit("scene?")
    with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
        snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp))
        state = R.init_on(snap, mach, img, warm=True)
        i7 = m2.word_reg(state, "I7")
        for b in range(blocks):
            last = b == blocks - 1
            for k in ("L1", "L2", "DDR"):
                counts[k] = 0
            counts["on"] = True
            if last:
                fx.PCHIST, counts["mhist"] = {}, {}
            r = m4.unpack_call(state, fb(b), i7=i7)
            if last:                                     # park.asm's own run is not this block's routine: start clean
                fx.PCHIST, counts["mhist"] = {}, {}
                for k in ("L1", "L2", "DDR"):
                    counts[k] = 0
            res = fx.run(r, 8_000_000, m4.fixups())
            counts["on"] = False
            if not (res[0] == "halt" and res[1].pc_sw == m4.UNPACK_RETURN):
                raise SystemExit(f"block {b}: the run stopped: {res[0]} {getattr(res[1], 'pc_sw', None)}")
            print(f"block {b}: {res[2]} instructions, L2 {counts['L2']}, DDR {counts['DDR']}", flush=True)
            state = r
        hist, mh = fx.PCHIST, counts["mhist"]
        fx.PCHIST, counts["mhist"] = None, None
    sp = spans()

    def owner(pc):
        for name, lo, hi in sp:
            if lo <= pc < hi:
                return name
        return f"other {pc >> 12:#x}xxx"
    fit = lambda i, l2, d: i + 3.6 * l2 + 3.76 * d                    # noqa: E731
    gate = lambda i, l2, d: i + 0.9 * (4 * l2 + 10 * d)               # noqa: E731
    by, bins = {}, {}
    for pc, n in hist.items():
        o = by.setdefault(owner(pc), [0, 0, 0])
        o[0] += n
        q = bins.setdefault(pc >> 6, [0, 0, 0])
        q[0] += n
    for (pc, reg), n in mh.items():
        k = 1 if reg == "L2" else 2
        by.setdefault(owner(pc), [0, 0, 0])[k] += n
        bins.setdefault(pc >> 6, [0, 0, 0])[k] += n
    ti, tl, td = (sum(v[k] for v in by.values()) for k in range(3))
    print(f"\nscene {a.scene}: the profiled block: {ti} instructions, {tl} L2, {td} DDR -> fitted {fit(ti, tl, td):,.0f}, gate clock {gate(ti, tl, td):,.0f}")
    print(f"{'object':28s} {'instr':>8s} {'L2':>7s} {'DDR':>7s} {'fitted':>9s} {'gate':>9s}  share(fitted)")
    for name, (i, l2, d) in sorted(by.items(), key=lambda kv: -fit(*kv[1])):
        print(f"{name:28s} {i:8d} {l2:7d} {d:7d} {fit(i, l2, d):9,.0f} {gate(i, l2, d):9,.0f}  {100 * fit(i, l2, d) / fit(ti, tl, td):5.1f} %")
    print(f"\nthe {a.top} dearest 64-instruction bins (fitted clock):")
    for q, (i, l2, d) in sorted(bins.items(), key=lambda kv: -fit(*kv[1]))[:a.top]:
        print(f"  sw {q << 6:#08x}..  {owner(q << 6):16s} instr {i:6d}  L2 {l2:5d}  DDR {d:6d}  fitted {fit(i, l2, d):8,.0f}")
    if a.json:
        a.json.write_text(json.dumps({"scene": a.scene, "total": [ti, tl, td],
                                      "by": by, "bins": {hex(q << 6): v for q, v in bins.items()},
                                      "pcs": {hex(pc): n for pc, n in hist.items()},
                                      "mem": {f"{pc:#x}:{reg}": n for (pc, reg), n in mh.items()}}))


if __name__ == "__main__":
    main()
