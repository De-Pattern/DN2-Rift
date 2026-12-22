"""Audit (2026-12-21, report 59): FASCIA 2 in the walk with a panel that the host model (fascia2.live) says passes the
sanitizer's 64: what leaves the voice, what the sanitizer does, and what is heard afterwards.

    (a scratch tree with fascia.machines.FASCIA_V1 False, regenerated and assembled)
    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_f2_walk_loud.py --repo . --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu [--nb 44] [--json OUT]

One track (0), struck on block 1, held (no note-off), the frame free (no ENTRY or TAIL poked). **GUARD: the runner's
default words, SAFE; nothing to refuse (KILLS and SKIPS printed).** Per block: the voice's own output peak (the runner's
tap at the voice's end), the slot's buffer at the end of the dispatch (after the sanitizer), BLOWN_COUNT. Nothing in the
runner or the DSP code is changed.
"""
import json, sys, pathlib, math
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
NB, OUT = int(opt("--nb", "44")), opt("--json", "")
QUIET = "--quiet" in args and not args.remove("--quiet")
ONLY = [x for x in opt("--cells", "").split(",") if x]
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.perc import guard as G  # noqa: E402
m2 = M.m2
CELLS = {
    "tube96": (dict(EXCT="MALLET", BODY="TUBE", FDBK=127, DEC=127, DAMP=127, CHAR=0, LEV=100), 96, 127),
    "string96": (dict(EXCT="MALLET", BODY="STRING", FDBK=127, DEC=127, DAMP=127, CHAR=0, LEV=100, COUP=127, BUZZ=127), 96, 127),
    "bar60_fdbk16": (dict(EXCT="MALLET", BODY="BAR", FDBK=16, CHAR=0), 60, 100),     # one knob (CHAR) and a little FDBK from the default
    "default": (dict(), 60, 100),
}
# --set long (report 59): the driven bodies past the bow's ramp (the gate's fascia2 step stops at 16 blocks, where a bowed
# BAR peaks at 0.004), and a line struck long, short, then long again (the first note's words are still in DDR: F112).
# A cell here: (panel, {block: (note, vel)}, the note-off's block or None)
LONG = {
    **{f"bow_{b}": (dict(EXCT="BOW", BODY=b, VARY=60, CHAR=40), {1: (57, 110), 96: (64, 90)}, 106) for b in
       ("BAR", "TINE", "STRING", "TUBE", "MODAL", "COUPLED")},
    "string_long_short_long": (dict(EXCT="PLUCK", BODY="STRING", COUP=80, FDBK=20), {1: (36, 120), 40: (84, 120), 60: (36, 90)}, None),
    "tube_blow_long_short_long": (dict(EXCT="BLOW", BODY="TUBE"), {1: (36, 120), 40: (84, 120), 60: (36, 90)}, None),
    "string_bow_long_short_long": (dict(EXCT="BOW", BODY="STRING", COUP=80), {1: (36, 120), 40: (84, 120), 60: (36, 90)}, None),
}
if opt("--set", "") == "long":
    CELLS = LONG


def step(init, sound, machines):
    import numpy as np
    from dnfw.fascia import bench as FB
    from dnfw.fascia import machines as FSM
    from dnfw.fascia import program as FSP
    from dnfw.fascia2 import bench as B2, machines as F2M
    FR = M.FR
    assert not FSM.FASCIA_V1, "this tree's FASCIA is FASCIA 1"
    res = {}
    for name, cell in CELLS.items():
        kw, trigs, offb = cell if isinstance(cell[1], dict) else (cell[0], {1: (cell[1], cell[2])}, None)

        def nv(b):
            return trigs[max(x for x in trigs if x <= b)] if b >= min(trigs) else trigs[min(trigs)]
        note, vel = trigs[min(trigs)]
        if ONLY and name not in ONLY:
            continue
        k = B2.panel(**kw)
        w = B2.words(k)
        blown = []

        def fb(b):
            f = M.base_frame(sound, machines, t0=FSM.TYPE, trigger=False)
            f.header(FR.MACHINE, 0, FSM.TYPE)
            for c, x in w.items():
                f.param(0, F2M.SLOTS[c][1], x)
            f.header(FR.NOTE, 0, FB.note_word(nv(b)[0]))
            f.header(FSP.VEL_OFFSET, 0, nv(b)[1] << 8)
            if b in trigs:
                f.trigger(0)
            if b == offb:
                f.trigger(0, masks=(36,))
            return f.to_bytes()

        def hook(r, b):
            blown.append(m2.word(r.state, G.BLOWN_COUNT))
        rr = M.run_blocks(init, fb, NB)
        if not rr["ok"]:
            res[name] = dict(ok=False, halt=str(rr.get("halt")))
            print(f"    f2loud {name}: NOT OK ({rr.get('halt')})", flush=True)
            continue
        st = rr["state"]
        ref = B2.SlotRef(0)
        rows = []
        for b in range(NB):
            want = ref.block(dict(w), b in trigs, b == offb, nv(b)[0], nv(b)[1])
            bits = M.fsc_bits(rr, 0)[b]
            v = np.array(bits, np.uint32).view(np.float32) if bits is not None else None
            buf = np.array(rr["buffers"][b][0], np.float64)
            rows.append(dict(b=b, voice_peak=None if v is None else float(np.max(np.abs(v))),
                             voice_finite=None if v is None else bool(np.all(np.isfinite(v))),
                             live_peak=float(np.max(np.abs(want))),
                             equal_live=None if v is None else bool(np.array_equal(v.view(np.uint32), want.view(np.uint32))),
                             buffer_peak=float(np.max(np.abs(buf))), buffer_finite=bool(np.all(np.isfinite(buf)))))
        neq = [x["b"] for x in rows if x["equal_live"] is False]
        row = dict(ok=True, panel=kw, trigs=trigs, off=offb, blocks=rows, differing=neq, peak=max(x["live_peak"] for x in rows), blown_end=m2.word(st.state, G.BLOWN_COUNT),
                   kills=m2.word(st.state, G.KILLS), skips=m2.word(st.state, G.SKIPS))
        res[name] = row
        print(f"    f2loud {name} {kw} trigs {trigs} off {offb}: blocks differing from live {len(neq)} of {NB} (first {neq[:1]}), peak {row['peak']:.4g}, BLOWN_COUNT at the end {row['blown_end']}, KILLS {row['kills']} SKIPS {row['skips']}", flush=True)
        for x in rows if not QUIET else []:
            vp = "-" if x["voice_peak"] is None else f"{x['voice_peak']:.4g}"
            print(f"      b {x['b']:3d} voice {vp:>9s} (live {x['live_peak']:.4g}, equal {x['equal_live']}) after the sanitizer {x['buffer_peak']:.4g}", flush=True)
        if OUT:
            pathlib.Path(OUT).write_text(json.dumps(res, indent=1, default=str))
    return {"ok": True, "checks": {"probe": True}, "numbers": {}}


setattr(M, "step_guardmark", step)
sys.exit(M.main(args + ["--steps", "guardmark", "--no-selmap", "--tag", "audF2L"]))
