"""Audit (2026-12-19, report 43): the step in a track's own output when a sounding note is struck again (VOICES 1).

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_retrig_step.py --repo . --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu [--kinds strata,organ,contour,spall,silt,ligature,junction,fascia]
        [--first 4] [--again 28] [--nb 44] [--note 48] [--json OUT]

One track (track 0) of each walk machine in turn on the long soak's default knobs (step_lsoak's), struck on block
--first and again on block --again while it sounds; the frame free (the runner's own clock, no ENTRY, no TAIL: the
guard leaves nothing out, KILLS and SKIPS printed to show it). **GUARD: the runner's default words (nothing poked);
the guard takes no part in these rows.**
Read from the machine's own buffer as the walk leaves it (before the track's filter and AMP): the largest
sample-to-sample step inside the first note's blocks (its own slew), the step across the boundary into the block the
second trig lands on, the largest step inside that block and the next, and those blocks' peaks. A boundary step several
times the note's own slew is a click the machine makes by itself on a retrigger. Nothing in the runner or the DSP code
is changed.
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
KINDS = opt("--kinds", "strata,organ,contour,spall,silt,ligature,junction,fascia").split(",")
FIRST, AGAIN, NB, NOTE, OUT = int(opt("--first", "4")), int(opt("--again", "28")), int(opt("--nb", "44")), float(opt("--note", "48")), opt("--json", "")
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.perc import guard as G  # noqa: E402
m2 = M.m2


def knobs(kind):
    from dnfw.organ import bench as OB
    from dnfw.silt import bench as SIB
    from dnfw.ligature import bench as LB
    from dnfw.junction import bench as DB
    from dnfw.contour import bench as CB
    from dnfw.spall import bench as SPB
    from dnfw.strata import bench as STB
    if kind == "fascia":
        return M.fsc_audition()["03_vibraphone"][0]
    return {"organ": lambda: dict(OB.DEFAULTS), "silt": SIB.panel_knobs, "ligature": LB.panel_knobs,
            "junction": lambda: DB.panel_knobs("KICK"), "contour": CB.panel_knobs, "spall": SPB.panel_knobs,
            "strata": lambda: STB.panel_knobs(DETH=127)}[kind]()


def step(init, sound, machines):
    res = {}
    for kind in KINDS:
        kn = knobs(kind)

        def fb(b, kind=kind, kn=kn):
            return M.lsoak_frame(sound, machines, {0: (kind, kn, NOTE)}, trig=(0,) if b in (FIRST, AGAIN) else ())
        rr = M.run_blocks(init, fb, NB)
        if not rr["ok"]:
            print(f"    retrig {kind}: not ok ({rr.get('halt')})", flush=True)
            continue
        st = rr["state"]
        blocks = [[float(x) for x in blk[0]["out"]] if 0 in blk else [0.0] * 32 for blk in rr["fsc"]]
        flat = [x for b in blocks for x in b]
        d = [abs(flat[i] - flat[i - 1]) for i in range(1, len(flat))]
        dd = lambda i0, i1: max(d[i0 - 1:i1 - 1]) if i1 > i0 else 0.0     # the largest step into samples i0..i1-1
        pk = lambda b: max(abs(x) for x in blocks[b])
        own = dd(32 * (FIRST + 8), 32 * AGAIN)                         # the first note's own slew, after its attack
        bound = d[32 * AGAIN - 1]                                      # into the second trig's block
        nxt = d[32 * (AGAIN + 1) - 1]                                  # into the block after it
        row = dict(own_slew=own, boundary=bound, next_boundary=nxt, inside_again=dd(32 * AGAIN + 1, 32 * (AGAIN + 1)),
                   inside_next=dd(32 * (AGAIN + 1) + 1, 32 * (AGAIN + 2)), last_before=flat[32 * AGAIN - 1], first_after=flat[32 * AGAIN],
                   peaks={b: round(pk(b), 5) for b in range(AGAIN - 2, min(AGAIN + 5, NB))}, first_note_peak=max(pk(b) for b in range(FIRST, AGAIN)),
                   kills=m2.word(st.state, G.KILLS), skips=m2.word(st.state, G.SKIPS),
                   model=[sum(blk[0]["out_mismatches"] for blk in rr["fsc"] if 0 in blk), sum(blk[0]["state_mismatches"] for blk in rr["fsc"] if 0 in blk)])
        res[kind] = row
        worst = max(bound, nxt)
        print(f"    retrig {kind:9s}: own slew {own:.5f}; into the trig's block {bound:.5f} ({flat[32 * AGAIN - 1]:+.5f} -> {flat[32 * AGAIN]:+.5f}); "
              f"into the next {nxt:.5f}; x own {worst / own if own else float('inf'):.1f}; peaks {row['peaks']}; first note's peak {row['first_note_peak']:.5f}; "
              f"KILLS {row['kills']} SKIPS {row['skips']}; model mismatches (out, state) {row['model']}", flush=True)
    if OUT:
        pathlib.Path(OUT).write_text(json.dumps(res, indent=1, default=str))
    return {"ok": True, "checks": {"probe": True}, "numbers": {}}


setattr(M, "step_guardmark", step)
sys.exit(M.main(args + ["--steps", "guardmark", "--no-selmap", "--tag", "audRS"]))
