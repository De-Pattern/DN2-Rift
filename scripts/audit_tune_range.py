"""Audit (2026-12-21, report 58): stock's TUNE word on the five STOCK_TUNE machines, DSP against model, outside the
old knob's reach (the runner's scenes keep the old knob's pitches: -24 .. +23.6 semitones, fine byte a multiple of 96).

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_tune_range.py --repo . --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu [--kinds contour,spall,strata,junction,fascia] [--nb 12] [--json OUT]

One track (track 0), the long soak's default knobs, struck on block 2; the frame free (no ENTRY, no TAIL poked: the
guard leaves nothing out; KILLS and SKIPS printed to show it). **GUARD: the runner's default words, SAFE; it takes no
part.** Per cell (note, TUNE word): the DSP's output and state against the model's, sample for sample (the runner's own
comparison), every output sample finite, the peak. Nothing in the runner or the DSP code is changed; the TUNE word is
put in by wrapping the bench's word_of.
"""
import json, sys, pathlib, math
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
KINDS = opt("--kinds", "contour,spall,strata,junction,fascia").split(",")
NB, OUT = int(opt("--nb", "12")), opt("--json", "")
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.perc import guard as G  # noqa: E402
from dnfw.fascia import machines as FM  # noqa: E402
m2 = M.m2
LO, HI, Z = FM.TUNE_LO, FM.TUNE_HI, FM.TUNE_ZERO
CELLS = [(0, LO), (24, LO), (60, LO), (60, Z + 0x55), (60, Z - 0x1), (60, Z + 36 * 256 + 0x80), (60, HI), (108, HI), (127, HI),
         (60, 0x0000), (60, 0x7FFF)]          # the last two: outside stock's range, the DSP's own clamp
FORCE = {}


def wrap(DM):
    old = DM.word_of
    def word_of(c, k, old=old):
        if c == "TUNE" and "w" in FORCE:
            return FORCE["w"]
        return old(c, k)
    DM.word_of = word_of


def knobs(kind):
    from dnfw.junction import bench as DB
    from dnfw.contour import bench as CB
    from dnfw.spall import bench as SPB
    from dnfw.strata import bench as STB
    if kind == "fascia":
        return dict(M.fsc_audition()["03_vibraphone"][0])
    if kind.startswith("junction"):
        return DB.panel_knobs(kind.split(":")[1] if ":" in kind else "KICK")
    return {"contour": CB.panel_knobs, "spall": SPB.panel_knobs, "strata": lambda: STB.panel_knobs(DETH=127)}[kind]()


def step(init, sound, machines):
    from dnfw.junction import bench as DB
    from dnfw.contour import bench as CB
    from dnfw.spall import bench as SPB
    from dnfw.strata import bench as STB
    for B in (DB, CB, SPB, STB):
        wrap(B.DM)
    res = {}
    for kind in KINDS:
        base = kind.split(":")[0]
        for note, w in CELLS:
            kn = knobs(kind)
            FORCE["w"] = w
            if base == "fascia":
                kn["TUNE_W"] = w

            def fb(b, base=base, kn=kn, note=note):
                return M.lsoak_frame(sound, machines, {0: (base, kn, float(note))}, trig=(0,) if b == 2 else ())
            rr = M.run_blocks(init, fb, NB)
            key = f"{kind} note {note} word {w:#06x}"
            if not rr["ok"]:
                res[key] = dict(ok=False, halt=str(rr.get("halt")))
                print(f"    tune {key}: NOT OK ({rr.get('halt')})", flush=True)
                continue
            st = rr["state"]
            blocks = [[float(x) for x in blk[0]["out"]] if 0 in blk else [] for blk in rr["fsc"]]
            flat = [x for b in blocks for x in b]
            fin = all(math.isfinite(x) for x in flat)
            om = sum(blk[0]["out_mismatches"] for blk in rr["fsc"] if 0 in blk)
            sm = sum(blk[0]["state_mismatches"] for blk in rr["fsc"] if 0 in blk)
            row = dict(ok=True, model_blocks=sum(1 for blk in rr["fsc"] if 0 in blk), out_mismatches=om, state_mismatches=sm,
                       finite=fin, peak=max((abs(x) for x in flat if math.isfinite(x)), default=0.0),
                       kills=m2.word(st.state, G.KILLS), skips=m2.word(st.state, G.SKIPS))
            res[key] = row
            print(f"    tune {key} ({(min(max(w, LO), HI) - Z) / 256:+.3f} st): blocks {row['model_blocks']}, mismatches out {om} state {sm}, "
                  f"finite {fin}, peak {row['peak']:.5f}, KILLS {row['kills']} SKIPS {row['skips']}", flush=True)
            if OUT:
                pathlib.Path(OUT).write_text(json.dumps(res, indent=1, default=str))
    return {"ok": True, "checks": {"probe": True}, "numbers": {}}


setattr(M, "step_guardmark", step)
sys.exit(M.main(args + ["--steps", "guardmark", "--no-selmap", "--tag", "audTR"]))
